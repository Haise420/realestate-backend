from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import IsAuthenticated

from ..models import Client
from ..serializers import ClientSerializer


class ClientDetailView(RetrieveAPIView):
    queryset = Client.objects.all()
    serializer_class = ClientSerializer
    permission_classes = [IsAuthenticated]