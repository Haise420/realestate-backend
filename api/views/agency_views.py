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




class AgencyListView(ListAPIView):

    serializer_class = AgencyListSerializer

    def get_queryset(self):

        qs = (
            Agency.objects
            .filter(approved=True)
            .annotate(
                properties_count=Count(
                    "properties",
                    filter=Q(
                        properties__status=PropertyStatus.ACTIVE
                    ),
                    distinct=True
                )
            )
        )

        search = self.request.query_params.get("search")
        city = self.request.query_params.get("city")

        if search:
            qs = qs.filter(title__icontains=search)

        if city:
            qs = qs.filter(city=city)

        ordering = self.request.query_params.get("ordering")

        allowed_ordering = [
            "title",
            "-title",
            "created_at",
            "-created_at",
        ]

        if ordering in allowed_ordering:
            qs = qs.order_by(ordering)
        else:
            qs = qs.order_by("title")

        return qs

