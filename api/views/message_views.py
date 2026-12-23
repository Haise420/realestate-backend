from django.contrib.auth import get_user_model
from django.db.models import Count
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from api.models import Conversation, Message
from api.serializers import (
    ConversationSerializer,
    MessageSerializer,
)

User = get_user_model()


class ConversationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        conversations = (
            Conversation.objects
            .filter(participants=request.user)
            .prefetch_related("participants")
            .order_by("-created_at")
        )

        serializer = ConversationSerializer(
            conversations,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):
        participant_id = request.data.get("participant_id")

        if not participant_id:
            return Response(
                {"error": "participant_id je obavezan."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if str(participant_id) == str(request.user.pk):
            return Response(
                {"error": "Ne možete otvoriti razgovor sa samim sobom."},
                status=status.HTTP_400_BAD_REQUEST
            )

        participant = get_object_or_404(User, pk=participant_id)

        # Pronađi postojeći razgovor između ova dva korisnika.
        conversation = (
            Conversation.objects
            .filter(participants=request.user)
            .filter(participants=participant)
            .annotate(participant_count=Count("participants", distinct=True))
            .filter(participant_count=2)
            .first()
        )

        if conversation:
            return Response(
                ConversationSerializer(conversation).data,
                status=status.HTTP_200_OK
            )

        conversation = Conversation.objects.create()
        conversation.participants.add(request.user, participant)

        return Response(
            ConversationSerializer(conversation).data,
            status=status.HTTP_201_CREATED
        )


class ConversationMessagesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id):
        conversation = get_object_or_404(
            Conversation,
            pk=conversation_id,
            participants=request.user
        )

        messages = conversation.messages.select_related(
            "sender"
        ).order_by("timestamp")

        serializer = MessageSerializer(messages, many=True)

        return Response(serializer.data)