from django.contrib.auth import authenticate, get_user_model
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from ..serializers import *
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiResponse
from rest_framework.generics import DestroyAPIView, ListAPIView, RetrieveAPIView
from ..models import Category, Agency, PropertyStatus
from rest_framework.views import APIView
from decimal import Decimal, InvalidOperation
from ..choices_loader import get_all_choices
from django.db.models import Count, Q, F, DecimalField, ExpressionWrapper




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
    queryset = (
        PropertyBase.objects
        .select_related("category", "client")
        .prefetch_related("images")
    )

    def get_permissions(self):
        if self.request.method in ["PATCH", "PUT"]:
            return [IsAuthenticated()]
        return super().get_permissions()

    
    def patch(self, request, *args, **kwargs):
        instance = self.get_object()

        if instance.client != request.user.client_profile:
            return Response(
                {"detail": "Nemate dozvolu za izmenu ovog oglasa."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = PropertyUpdateSerializer(
            instance,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        # Vraćamo kompletan PropertySerializer response
        response_serializer = PropertySerializer(
            instance,
            context={"request": request}
        )

        return Response(response_serializer.data)

                                   
class MyPropertyDeleteView(DestroyAPIView):
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = "pk"

    def get_queryset(self):
        return PropertyBase.objects.filter(
            client=self.request.user.client_profile
        )


class PropertyListView(ListAPIView):
    serializer_class = PropertySerializer

    def get_queryset(self):
        qs = (
            PropertyBase.objects
            .filter(status=PropertyStatus.ACTIVE)
            .select_related("category", "client", "agency")
            .prefetch_related("images")
        )

        params = self.request.query_params

        # ============================
        # COMMON FILTERS
        # ============================

        category = params.get("category")
        city = params.get("city")
        listing_type = params.get("listing_type")
        
        quick_link = params.get("quick_link")

        if quick_link:
            qs = qs.filter(
                quick_links__slug=quick_link,
                quick_links__is_active=True,
            ).distinct()
        
        client_type = params.get("client_type")
        agency_slug = params.get("agency")

        if agency_slug:
            qs = qs.filter(
                agency__slug=agency_slug,
                agency__approved=True
            )

        min_price = params.get("min_price")
        max_price = params.get("max_price")

        min_area = params.get("min_area")
        max_area = params.get("max_area")

        registered = params.get("registered")
        owner = params.get("owner")
        featured = params.get("featured")

        property_condition = params.get("property_condition")
        located = params.get("located")
        terrain = params.get("terrain")

        heating_type = params.get("heating_type")
        hot_water = params.get("hot_water")
        sewage_system = params.get("sewage_system")

        floor = params.get("floor")
        bathroom_number = params.get("bathroom_number")
        rooms = params.get("rooms")
        total_number_of_rooms = params.get("total_number_of_rooms")

        technical_equipment = params.get("technical_equipment")
        public_transport = params.get("public_transport")
        additional_furnishing = params.get("additional_furnishing")
        additional_equipment = params.get("additional_equipment")

        ordering = params.get("ordering")

        # ============================
        # CATEGORY
        # ============================

        if category:
            cat = Category.objects.filter(slug=category).first()

            if cat:
                categories = Category.objects.filter(
                    parent=cat
                ) | Category.objects.filter(
                    id=cat.id
                )

                qs = qs.filter(category__in=categories)

        # ============================
        # CITY
        # ============================

        if city:
            qs = qs.filter(city=city)
            
        if client_type:
            qs = qs.filter(client__client_type=client_type)

        # ============================
        # LISTING TYPE
        # ============================

        if listing_type:
            qs = qs.filter(listing_type=listing_type)

        # ============================
        # PRICE
        # ============================

        try:
            if min_price:
                qs = qs.filter(
                    price__gte=Decimal(min_price)
                )

            if max_price:
                qs = qs.filter(
                    price__lte=Decimal(max_price)
                )

        except InvalidOperation:
            pass
        
        
        # ============================
        # PRICE PER SQUARE METER
        # ============================

        max_price_per_sqm = params.get("max_price_per_sqm")

        if max_price_per_sqm:
            try:
                max_price_per_sqm = Decimal(max_price_per_sqm)

                qs = qs.filter(area__gt=0).annotate(
                    price_per_sqm=ExpressionWrapper(
                        F("price") / F("area"),
                        output_field=DecimalField(
                            max_digits=12,
                            decimal_places=2
                        )
                    )
                ).filter(
                    price_per_sqm__lte=max_price_per_sqm
                )

            except InvalidOperation:
                pass

        # ============================
        # AREA
        # ============================

        try:
            if min_area:
                qs = qs.filter(
                    area__gte=Decimal(min_area)
                )

            if max_area:
                qs = qs.filter(
                    area__lte=Decimal(max_area)
                )

        except InvalidOperation:
            pass

        # ============================
        # BOOLEAN FILTERS
        # ============================

        if registered is not None:
            if registered.lower() == "true":
                qs = qs.filter(registered=True)

            elif registered.lower() == "false":
                qs = qs.filter(registered=False)

        if owner is not None:
            if owner.lower() == "true":
                qs = qs.filter(owner=True)

            elif owner.lower() == "false":
                qs = qs.filter(owner=False)

        if featured is not None:
            if featured.lower() == "true":
                qs = qs.filter(is_feautured=True)

            elif featured.lower() == "false":
                qs = qs.filter(is_feautured=False)

        # ============================
        # COMMON CHOICE FILTERS
        # ============================

        if property_condition:
            qs = qs.filter(
                property_condition=property_condition
            )

        if located:
            qs = qs.filter(
                located=located
            )

        if terrain:
            qs = qs.filter(
                terrain=terrain
            )

        if hot_water:
            qs = qs.filter(
                hot_water=hot_water
            )

        if sewage_system:
            qs = qs.filter(
                sewage_system=sewage_system
            )

        # ============================
        # INTEGER FILTERS
        # ============================

        try:
            if floor:
                qs = qs.filter(
                    floor=int(floor)
                )

            if bathroom_number:
                qs = qs.filter(
                    bathroom_number=int(bathroom_number)
                )

            if rooms:
                qs = qs.filter(
                    rooms=int(rooms)
                )

            if total_number_of_rooms:
                qs = qs.filter(
                    total_number_of_rooms=int(
                        total_number_of_rooms
                    )
                )

        except ValueError:
            pass

        # ============================
        # MULTISELECT FILTERS
        # ============================

        if technical_equipment:
            qs = qs.filter(
                technical_equipment__contains=technical_equipment
            )

        if heating_type:
            qs = qs.filter(
                heating_type__contains=heating_type
            )

        if public_transport:
            qs = qs.filter(
                public_transport__contains=public_transport
            )

        if additional_furnishing:
            qs = qs.filter(
                additional_furnishing__contains=additional_furnishing
            )

        if additional_equipment:
            qs = qs.filter(
                additional_equipment__contains=additional_equipment
            )

        # ============================
        # APARTMENT FILTERS
        # ============================

        structure = params.get("structure")
        apartment_type = params.get("apartment_type")
        apartment_floor_level = params.get("floor_level")
        orientation = params.get("orientation")
        furnished = params.get("furnished")

        if structure:
            qs = qs.filter(
                apartment__structure=structure
            )

        if apartment_type:
            qs = qs.filter(
                apartment__apartment_type=apartment_type
            )

        if apartment_floor_level:
            qs = qs.filter(
                apartment__floor_level=apartment_floor_level
            )

        if orientation:
            qs = qs.filter(
                apartment__orientation=orientation
            )

        if furnished:
            qs = qs.filter(
                apartment__furnished=furnished
            )

        # ============================
        # HOUSE FILTERS
        # ============================

        house_type = params.get("house_type")
        house_category = params.get("house_category")

        min_land_area = params.get("min_land_area")
        max_land_area = params.get("max_land_area")

        min_yard_area = params.get("min_yard_area")
        max_yard_area = params.get("max_yard_area")

        if house_type:
            qs = qs.filter(
                house__house_type=house_type
            )

        if house_category:
            qs = qs.filter(
                house__house_category=house_category
            )

        try:
            if min_land_area:
                qs = qs.filter(
                    house__land_area_in_ares__gte=Decimal(
                        min_land_area
                    )
                )

            if max_land_area:
                qs = qs.filter(
                    house__land_area_in_ares__lte=Decimal(
                        max_land_area
                    )
                )

            if min_yard_area:
                qs = qs.filter(
                    house__yard_area__gte=Decimal(
                        min_yard_area
                    )
                )

            if max_yard_area:
                qs = qs.filter(
                    house__yard_area__lte=Decimal(
                        max_yard_area
                    )
                )

        except InvalidOperation:
            pass

        # ============================
        # AGRICULTURAL LAND FILTERS
        # ============================

        water_availability = params.get(
            "water_availability"
        )

        electricity_availability = params.get(
            "electricity_availability"
        )

        if water_availability:
            qs = qs.filter(
                agriculturalland__water_availability__contains=
                water_availability
            )

        if electricity_availability:
            qs = qs.filter(
                agriculturalland__electricity_availability__contains=
                electricity_availability
            )

        # ============================
        # ROOM FILTERS
        # ============================

        room_floor_level = params.get(
            "room_floor_level"
        )

        if room_floor_level:
            qs = qs.filter(
                room__floor_level=room_floor_level
            )

        # ============================
        # ORDERING
        # ============================

        ALLOWED_ORDERING = [
            "price",
            "-price",
            "area",
            "-area",
            "created_at",
            "-created_at",
        ]

        if ordering in ALLOWED_ORDERING:
            qs = qs.order_by(ordering)
        else:
            qs = qs.order_by("-created_at")

        return qs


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