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




class PropertyFavoritesListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        favorites = (
            PropertyFavorite.objects
            .filter(user=request.user)
            .order_by("-created_at")
        )

        property_ids = list(
            favorites.values_list("property_id", flat=True)
        )

        properties = PropertyBase.objects.filter(
            pk__in=property_ids
        )

        properties_by_id = {
            property.pk: property
            for property in properties
        }

        ordered_properties = [
            properties_by_id[property_id]
            for property_id in property_ids
            if property_id in properties_by_id
        ]

        print("FAVORITE PROPERTY DEBUG:")

        for property in ordered_properties:
            print(
                property.pk,
                property.__class__.__name__
            )

        serializer = PropertySerializer(
            ordered_properties,
            many=True,
            context={"request": request}
        )

        return Response(serializer.data)


class PropertyFavoriteToggleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        property_obj = PropertyBase.objects.filter(
            pk=pk
        ).first()

        if not property_obj:
            return Response(
                {"detail": "Oglas nije pronađen."},
                status=status.HTTP_404_NOT_FOUND
            )

        favorite, created = PropertyFavorite.objects.get_or_create(
            user=request.user,
            property=property_obj
        )

        if not created:
            favorite.delete()
            is_favorite = False
        else:
            is_favorite = True

        return Response({
            "property_id": property_obj.id,
            "is_favorite": is_favorite,
            "message": (
                "Oglas je dodat u favorite."
                if is_favorite
                else "Oglas je uklonjen iz favorita."
            )
        }, status=status.HTTP_200_OK)

