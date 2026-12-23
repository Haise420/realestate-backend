from django.contrib.auth import authenticate, get_user_model
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from ..serializers import *
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiResponse
from rest_framework.generics import ListAPIView, RetrieveAPIView
from ..models import Category, Agency, PropertyStatus
from rest_framework.views import APIView
from decimal import Decimal, InvalidOperation
from ..choices_loader import get_all_choices
from django.db.models import Count, Q




class ChoicesView(APIView):
    def get(self, request):
        choices = get_all_choices()
        return Response(choices, status=status.HTTP_200_OK)

