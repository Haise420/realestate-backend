from django.contrib.auth import authenticate, get_user_model
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiResponse
from .serializers import *
from rest_framework.generics import ListAPIView, RetrieveAPIView
from .models import Category
from rest_framework.views import APIView
from decimal import Decimal, InvalidOperation
from .choices_loader import get_all_choices


User = get_user_model()

@extend_schema(
    request=RegisterSerializer,
    responses={201: dict},
)
@api_view(["POST"])
def register(request):
    serializer = RegisterSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = serializer.save()

    refresh = RefreshToken.for_user(user)

    return Response(
        {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": {
                "id": user.id,
                "email": user.email,
            },
        },
        status=status.HTTP_201_CREATED,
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
    
class PropertyListView(ListAPIView):
    serializer_class = PropertySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = PropertyBase.objects.select_related("category", "client") \
                         .prefetch_related("images") \

        params = self.request.query_params

        category = params.get("category")
        city = params.get("city")
        min_price = params.get("min_price")
        max_price = params.get("max_price")
        ordering = params.get("ordering")

        # ============================
        # CATEGORY FILTER (parent + children)
        # ============================
        if category:
            cat = Category.objects.filter(slug=category).first()

            if cat:
                qs = qs.filter(
                    category__in=Category.objects.filter(parent=cat) |
                    Category.objects.filter(id=cat.id)
                )

        # ============================
        # CITY FILTER
        # ============================
        if city:
            qs = qs.filter(city=city)

        # ============================
        # PRICE FILTER (safe Decimal)
        # ============================
        try:
            if min_price:
                qs = qs.filter(price__gte=Decimal(min_price))

            if max_price:
                qs = qs.filter(price__lte=Decimal(max_price))
        except InvalidOperation:
            pass

        # ============================
        # ORDERING (whitelist)
        # ============================
        ALLOWED_ORDERING = [
            "price", "-price",
            "created_at", "-created_at",
        ]

        if ordering in ALLOWED_ORDERING:
            qs = qs.order_by(ordering)
        else:
            qs = qs.order_by("-created_at")

        return qs
    
    
@extend_schema(
    request=PropertyCreateSerializer,
    responses={
        201: OpenApiResponse(
            response=dict,
            description="Property successfully created"
        ),
        400: OpenApiResponse(
            response=dict,
            description="Validation error"
        ),
    },
    description="Create a new property (apartment, house, etc.)",
    tags=["properties"],
)
class PropertyCreateView(APIView):

    def post(self, request):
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
    
    
class PropertyImageUploadView(APIView):

    def post(self, request):
        property_id = request.data.get("property_id")
        images = request.FILES.getlist("images")

        property_obj = PropertyBase.objects.get(id=property_id)

        created = []

        for i, img in enumerate(images):
            serializer = PropertyImageSerializer(data={
                "image": img,
                "is_main": i == 0,
                "is_thumbnail": i == 0,
            })

            serializer.is_valid(raise_exception=True)
            serializer.save(property=property_obj)

            created.append(serializer.data)

        return Response({
            "message": "Images uploaded",
            "count": len(created),
            "images": created
        })
        
        
class PropertyDetailView(RetrieveAPIView):
    serializer_class = PropertySerializer
    permission_classes = [IsAuthenticated]

    queryset = PropertyBase.objects.select_related("category", "client") \
                                   .prefetch_related("images")