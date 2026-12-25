from django.contrib.auth import authenticate, get_user_model
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from .serializers import *
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiResponse
from rest_framework.generics import ListAPIView, RetrieveAPIView
from .models import Category, Agency, PropertyStatus
from rest_framework.views import APIView
from decimal import Decimal, InvalidOperation
from .choices_loader import get_all_choices
from django.db.models import Count, Q, F, DecimalField, ExpressionWrapper


User = get_user_model()

@extend_schema(
    request=RegisterSerializer,
    responses={201: dict},
)
@api_view(["POST"])
def register(request):
    serializer = RegisterSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    user = serializer.save()

    verification_url = build_verification_url(user)

    send_verification_email(
        user,
        verification_url
    )

    return Response(
        {
            "detail": (
                "Registracija je uspešna. "
                "Proverite email kako biste aktivirali nalog."
            ),
            "email": user.email,
        },
        status=status.HTTP_201_CREATED
    )



@api_view(["POST"])
def login(request):
    email = request.data.get("email")
    password = request.data.get("password")
    

    if not email or not password:
        return Response(
            {"detail": "Email i lozinka su obavezni."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response(
            {"detail": "Neispravni kredencijali."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.check_password(password):
        return Response(
            {"detail": "Neispravni kredencijali."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    refresh = RefreshToken.for_user(user)
    
    print(Response)
    print(Response.__module__)

    return Response({
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "user": {
            "id": user.id,
            "email": user.email,
        },
    })

@extend_schema(responses={200: MeSerializer})
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me(request):
    user = request.user

    if request.method == "GET":
        serializer = MeSerializer(user)
        return Response(serializer.data)

    elif request.method == "PATCH":
        serializer = MeSerializer(user, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=400)


class CategoryListView(ListAPIView):
    serializer_class = CategorySerializer

    def get_queryset(self):
        # samo root kategorije (npr. Stanovi, Kuće)
        return Category.objects.filter(parent=None)
    
class ChoicesView(APIView):
    def get(self, request):
        choices = get_all_choices()
        return Response(choices, status=status.HTTP_200_OK)
    

class MyPropertiesView(ListAPIView):
    serializer_class = PropertySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            PropertyBase.objects
            .filter(client=self.request.user.client_profile)
            .select_related("category", "client")
            .prefetch_related("images")
            .order_by("-created_at")
        )
    

    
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

class PropertyCreateView(APIView):

    def post(self, request):
        print("USER:", request.user)
        print("AUTH:", request.user.is_authenticated)
        serializer = PropertyCreateSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            obj = serializer.save()

            return Response(
                {
                    "id": obj.id,
                    "type": obj.__class__.__name__,
                    "message": "Property created successfully"
                },
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    
class PropertyImageDeleteView(APIView):

    def delete(self, request, image_id):
        image = get_object_or_404(PropertyImage, id=image_id)

        # Provera vlasništva nad oglasom
        property_obj = image.property

        if property_obj.client.user != request.user:
            return Response(
                {"error": "Nemate dozvolu za brisanje ove slike."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Brisanje fizičkog fajla i zapisa
        image.image.delete(save=False)
        image.delete()

        return Response(
            {"message": "Slika je uspešno obrisana."},
            status=status.HTTP_200_OK
        )
        
        
class PropertyDetailView(RetrieveAPIView):
    serializer_class = PropertySerializer


    queryset = PropertyBase.objects.select_related("category", "client") \
                                   .prefetch_related("images")
                                   
                                   
class ClientDetailView(RetrieveAPIView):
    queryset = Client.objects.all()
    serializer_class = ClientSerializer
    permission_classes = [IsAuthenticated]
    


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
    
    