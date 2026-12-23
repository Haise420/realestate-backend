
import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Conversation, Message


MAX_MESSAGE_LENGTH = 5000


class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.conversation_id = self.scope["url_route"]["kwargs"][
            "conversation_id"
        ]

        user = self.scope.get("user")

        # 1. Provera autentifikacije
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return

        self.user_id = user.pk

        # 2. Provera da li korisnik pripada razgovoru
        has_access = await self.check_conversation_access(
            self.conversation_id,
            self.user_id
        )

        if not has_access:
            await self.close(code=4403)
            return

        # 3. Priključivanje na Redis grupu
        self.room_group_name = f"chat_{self.conversation_id}"

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        await self.send(text_data=json.dumps({
            "type": "connection.established",
            "conversation_id": self.conversation_id,
        }))

    async def disconnect(self, close_code):
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

   
    async def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            return

        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            await self.send_error("Neispravan JSON format.")
            return

        # Obeležavanje poruka kao pročitanih
        if data.get("type") == "messages.read":
            message_ids = await self.mark_messages_read(
                self.conversation_id,
                self.user_id
            )

            if message_ids:
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        "type": "messages_read",
                        "reader_id": self.user_id,
                        "message_ids": message_ids,
                    }
                )

            return

        # Slanje obične poruke
        message_content = data.get("message")

        if not isinstance(message_content, str):
            await self.send_error("Poruka mora biti tekst.")
            return

        message_content = message_content.strip()

        if not message_content:
            await self.send_error("Poruka ne može biti prazna.")
            return

        if len(message_content) > MAX_MESSAGE_LENGTH:
            await self.send_error(
                f"Poruka ne može biti duža od {MAX_MESSAGE_LENGTH} karaktera."
            )
            return

        saved_message = await self.save_message(
            self.conversation_id,
            self.user_id,
            message_content
        )

        if not saved_message:
            await self.send_error("Nemate pristup ovom razgovoru.")
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": saved_message,
            }
        )


    async def chat_message(self, event):

        await self.send(text_data=json.dumps({
            "type": "chat.message",
            **event["message"],
        }))
        
    
    async def messages_read(self, event):
        await self.send(text_data=json.dumps({
            "type": "messages.read",
            "reader_id": event["reader_id"],
            "message_ids": event["message_ids"],
        }))

    async def send_error(self, message):

        await self.send(text_data=json.dumps({
            "type": "error",
            "message": message,
        }))

    @database_sync_to_async
    def check_conversation_access(self, conversation_id, user_id):

        return Conversation.objects.filter(
            pk=conversation_id,
            participants__pk=user_id
        ).exists()

    @database_sync_to_async
    def save_message(self, conversation_id, user_id, content):

        User = get_user_model()

        conversation = Conversation.objects.filter(
            pk=conversation_id,
            participants__pk=user_id
        ).first()

        if not conversation:
            return None

        sender = User.objects.get(pk=user_id)

        message = Message.objects.create(
            conversation=conversation,
            sender=sender,
            content=content
        )

        return {
            "id": message.pk,
            "message": message.content,
            "sender": sender.email,
            "sender_id": sender.pk,
            "timestamp": message.timestamp.isoformat(),
            "is_read": message.is_read,
        }
        

    @database_sync_to_async
    def mark_messages_read(self, conversation_id, user_id):
        conversation = Conversation.objects.filter(
            pk=conversation_id,
            participants__pk=user_id
        ).first()

        if not conversation:
            return []

        unread_messages = Message.objects.filter(
            conversation=conversation,
            is_read=False
        ).exclude(
            sender_id=user_id
        )

        message_ids = list(
            unread_messages.values_list("id", flat=True)
        )

        unread_messages.update(is_read=True)

        return message_ids

