from attr import attrs
from django.db import transaction
from django.contrib.auth import get_user_model
from rest_framework.response import Response
from rest_framework import serializers, status
from twisted.test import obj
from .models import *
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from .utils.get_property_badge import get_property_badge
from .utils.choice_labels import get_choice_labels
from django.contrib.auth.password_validation import validate_password

from django.utils.http import urlsafe_base64_decode

from django.views.decorators.csrf import csrf_exempt
from rest_framework.throttling import AnonRateThrottle

from .services.email_service import send_verification_email
from .utils.email_tokens import (
    email_verification_token,
    build_verification_url,
)


User = get_user_model()

    
class GoogleAuthSerializer(serializers.Serializer):
    id_token = serializers.CharField(required=True)


class RegisterSerializer(serializers.Serializer):
    # User fields
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    # Client fields
    first_name = serializers.CharField(max_length=50)
    last_name = serializers.CharField(max_length=50)
    cell_phone = serializers.CharField(max_length=20)
    post_office_box = serializers.CharField(
        max_length=55,
        required=False,
        allow_blank=True
    )
    address = serializers.CharField(max_length=255)
    city = serializers.ChoiceField(
        choices=Client._meta.get_field("city").choices
    )
    postal_code = serializers.CharField(max_length=10)
    client_type = serializers.ChoiceField(
        choices=Client._meta.get_field("client_type").choices
    )

    # Agency fields
    agency_title = serializers.CharField(
        max_length=255,
        required=False
    )
    broker_registration_number = serializers.IntegerField(
        required=False
    )
    business_phone = serializers.CharField(
        max_length=20,
        required=False
    )
    agency_postal_code = serializers.CharField(
        max_length=10,
        required=False
    )

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email već postoji.")
        return value

    def validate(self, attrs):
        if attrs["client_type"] == "agencija":
            required_agency_fields = [
                "agency_title",
                "broker_registration_number",
                "business_phone",
                "agency_postal_code",
            ]

            errors = {}

            for field in required_agency_fields:
                if not attrs.get(field):
                    errors[field] = "Ovo polje je obavezno."

            if errors:
                raise serializers.ValidationError(errors)

        return attrs

    
    @transaction.atomic
    def create(self, validated_data):
        email = validated_data.pop("email")
        password = validated_data.pop("password")

        agency_title = validated_data.pop("agency_title", None)
        broker_registration_number = validated_data.pop(
            "broker_registration_number", None
        )
        business_phone = validated_data.pop("business_phone", None)
        agency_postal_code = validated_data.pop(
            "agency_postal_code", None
        )

        user = User.objects.create_user(
            email=email,
            password=password,
            email_verified=False,
        )

        client = Client.objects.create(
            user=user,
            **validated_data
        )

        if client.client_type == "agencija":
            Agency.objects.create(
                client=client,
                title=agency_title,
                broker_registration_number=broker_registration_number,
                business_phone=business_phone,
                postal_code=agency_postal_code,
            )

        return user


class ResetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        write_only=True,
        required=True,
    )

    new_password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
    )

    def validate_current_password(self, value):
        user = self.context["request"].user

        if not user.check_password(value):
            raise serializers.ValidationError(
                "Trenutna lozinka nije ispravna."
            )

        return value

    def validate(self, attrs):
        user = self.context["request"].user

        validate_password(attrs["new_password"], user=user)

        return attrs

class AgencyContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Agency
        fields = [
            "id",
            "title",
            "city",
            "logo",
            "approved",
            "created_at",
        ]  
 
class ClientSerializer(serializers.ModelSerializer):
    agency = AgencyContactSerializer(read_only=True)

    class Meta:
        model = Client
        fields = [
            "id",
            "first_name",
            "last_name",
            "city",
            "address",
            "client_type",
            "agency",
        ]
        
class AgencyMeSerializer(serializers.ModelSerializer):
    approved = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Agency
        fields = [
            "id",
            "title",
            "city",
            "country",
            "postal_code",
            "summary",
            "description",
            "broker_registration_number",
            "business_phone",
            "cell_phone",
            "website",
            "logo",
            "approved",
            "created_at",
        ]
    
class AgencyListSerializer(serializers.ModelSerializer):

    properties_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Agency
        fields = [
            "id",
            "title",
            "city",
            "country",
            "summary",
            "broker_registration_number",
            "business_phone",
            "cell_phone",
            "website",
            "logo",
            "created_at",
            "properties_count",
            "slug",
        ]
    
  
class MeSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)
    cell_phone = serializers.CharField(required=False)
    address = serializers.CharField(required=False)
    city = serializers.CharField(required=False)
    postal_code = serializers.CharField(required=False)
    client_type = serializers.CharField(required=False)

    created_at = serializers.DateTimeField(read_only=True)
    agency = AgencyMeSerializer(required=False)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "cell_phone",
            "address",
            "city",
            "postal_code",
            "client_type",
            "created_at",
            "agency",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)

        client = getattr(instance, "client_profile", None)

        if client:
            data.update({
                "first_name": client.first_name,
                "last_name": client.last_name,
                "cell_phone": client.cell_phone,
                "address": client.address,
                "city": client.city,
                "postal_code": client.postal_code,
                "client_type": client.client_type,
                "created_at": client.created_at,
            })

            agency = getattr(client, "agency", None)

            if agency:
                data["agency"] = AgencyMeSerializer(agency).data

        return data

    def update(self, instance, validated_data):
        client = getattr(instance, "client_profile", None)

        agency_data = validated_data.pop("agency", None)

        instance.email = validated_data.get(
            "email",
            instance.email
        )
        instance.save()

        if client:
            for field in [
                "first_name",
                "last_name",
                "cell_phone",
                "address",
                "city",
                "postal_code",
                "client_type",
            ]:
                if field in validated_data:
                    setattr(client, field, validated_data[field])

            client.save()

            if agency_data is not None:
                agency = getattr(client, "agency", None)

                if agency:
                    for field, value in agency_data.items():
                        setattr(agency, field, value)

                    agency.save()

        return instance
        
class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "children"]

    def get_children(self, obj):
        children = obj.children.all()
        return CategorySerializer(children, many=True).data
    
class PropertyImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = PropertyImage
        fields = [
            "id",
            "image",
            "thumbnail",
            "medium",
            "large",
            "is_main",
            "is_thumbnail",
        ]

        read_only_fields = [
            "thumbnail",
            "medium",
            "large",
        ]

    def create(self, validated_data):
        instance = super().create(validated_data)

        from .services.image_processing import generate_image_variants

        generate_image_variants(instance)

        return instance


class PropertySerializer(serializers.Serializer):

    CHOICE_FIELDS = [
        "technical_equipment",
        "heating_type",
        "public_transport",
        "additional_furnishing",
        "additional_equipment",
        "property_condition",
        "located",
        "terrain",
        "apartment_type",
        "structure",
        "floor_level",
        "hot_water",
        "sewage_system",
    ]
    

    def add_images(self, obj, data):
        queryset = obj.images.all()

        print("PROPERTY IMAGE IDS:", list(
            queryset.values_list("id", flat=True)
        ))

        serialized = PropertyImageSerializer(
            queryset,
            many=True
        ).data

        print("SERIALIZED IMAGES:", serialized)

        data["images"] = serialized
        return data

    
    def add_client(self, obj, data):
        if not obj.client:
            data["client"] = None
            return data

        client = obj.client
        agency = None

        # Vlasnik agencije
        try:
            agency = client.agency
        except Agency.DoesNotExist:
            # Zaposleni u agenciji
            membership = (
                client.agency_memberships
                .select_related("agency")
                .first()
            )

            if membership:
                agency = membership.agency

        data["client"] = {
            "id": client.id,
            "first_name": client.first_name,
            "last_name": client.last_name,
            "client_type": client.get_client_type_display(),
            "cell_phone": client.cell_phone,

            "agency": {
                "id": agency.id,
                "title": agency.title,
                "city": agency.city,
                "logo": (
                    agency.logo.url
                    if agency.logo
                    else None
                ),
                "approved": agency.approved,
                "created_at": agency.created_at,
            } if agency else None,
        }

        return data

    
    def add_owner(self, obj, data):
        if obj.client and obj.client.user:
            data["owner"] = obj.client.user.id
        else:
            data["owner"] = None

        return data

    def add_category(self, obj, data):
        if obj.category:
            data["category_name"] = obj.category.name
            data["category_slug"] = obj.category.slug
        else:
            data["category_name"] = None
            data["category_slug"] = None

        return data

    def add_badge(self, obj, data):
        data["badge_label"] = get_property_badge(obj)

        return data

    def add_favorite(self, obj, data):
        request = self.context.get("request")

        if request and request.user.is_authenticated:
            data["is_favorite"] = obj.favorite_users.filter(
                user=request.user
            ).exists()
        else:
            data["is_favorite"] = False

        return data

    def add_calculated_fields(self, obj, data):
        if obj.area and obj.area > 0:
            data["price_per_square"] = round(
                float(obj.price) / float(obj.area)
            )
        else:
            data["price_per_square"] = None

        data["images_count"] = obj.images.count()

        return data

    def add_choice_labels(self, obj, data):
        for field_name in self.CHOICE_FIELDS:

            if not hasattr(obj, field_name):
                continue

            try:
                data[field_name] = get_choice_labels(
                    obj,
                    field_name
                )
            except Exception:
                continue

        return data

    def to_representation(self, obj):
        real_obj = obj
        model_name = real_obj.__class__.__name__

        serializers_map = {
            "Apartment": (ApartmentSerializer, "apartment"),
            "House": (HouseSerializer, "house"),
            "AgriculturalLand": (
                AgriculturalLandSerializer,
                "agricultural_land"
            ),
            "Room": (RoomSerializer, "room"),
            "OtherSpace": (OtherSpaceSerializer, "other_space"),
            "ConstructionLand": (
                ConstructionLandSerializer,
                "construction_land"
            ),
            "Cottage": (CottageSerializer, "cottage"),
            "DailyRental": (DailyRentalSerializer, "daily_rental"),
            "BusinessSpace": (BusinessSpaceSerializer, "business_space"),
            "Hospitality": (HospitalitySerializer, "hospitality"),
            "SportFacility": (SportFacilitySerializer, "sport_facility"),
            "ProductionFacility": (
                ProductionFacilitySerializer,
                "production_facility"
            ),
        }

        serializer_class, type_name = serializers_map.get(
            model_name,
            (None, None)
        )

        if serializer_class:
            data = serializer_class(
                real_obj,
                context=self.context
            ).data

            data["type"] = type_name

            data = self.add_choice_labels(
                real_obj,
                data
            )

            data = self.add_badge(
                real_obj,
                data
            )
            
            data = self.add_owner(
                real_obj,
                data
            )

            data = self.add_client(
                real_obj,
                data
            )

            data = self.add_images(
                real_obj,
                data
            )

            data = self.add_category(
                real_obj,
                data
            )

            data = self.add_calculated_fields(
                real_obj,
                data
            )

            data = self.add_favorite(
                real_obj,
                data
            )

            
            data["status"] = obj.status

            return data

        return super().to_representation(obj)
        
class ApartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Apartment
        fields = "__all__"


class HouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = House
        fields = "__all__"
        
        
class AgriculturalLandSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgriculturalLand
        fields = "__all__"
        
class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = "__all__"
        
class OtherSpaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = OtherSpace
        fields = "__all__"
        
        
class ConstructionLandSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConstructionLand
        fields = "__all__"
        
        
class CottageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cottage
        fields = "__all__"
        
        
class DailyRentalSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyRental
        fields = "__all__"
        
        
class BusinessSpaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessSpace
        fields = "__all__"
        
class HospitalitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Hospitality
        fields = "__all__"
        
        
class SportFacilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = SportFacility
        fields = "__all__"
        
        
class ProductionFacilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductionFacility
        fields = "__all__"
        

TYPE_TO_MODEL = {
    "stanovi": Apartment,
    "kuce": House,
    "sobe": Room,
    "ostali_tipovi_prostora": OtherSpace,
    "gradjevinska_zemljista": ConstructionLand,
    "poljoprivredna_zemljista": AgriculturalLand,
    "vikendice_i_brvnare": Cottage,
    "stan_na_dan": DailyRental,
    "poslovni_prostori": BusinessSpace,
    "ugostiteljski_objekti": Hospitality,
    "sportski_objekti": SportFacility,
    "proizvodni_objekti": ProductionFacility,
}


from rest_framework import serializers

class PropertyCreateSerializer(serializers.Serializer):

    # ============================
    # CORE
    # ============================
    type = serializers.ChoiceField(choices=list(TYPE_TO_MODEL.keys()))

    category = serializers.SlugRelatedField(
        queryset=Category.objects.all(),
        slug_field="slug"
    )

    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    area = serializers.DecimalField(
        max_digits=7,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    # ============================
    # OPTIONAL
    # ============================

    total_number_of_rooms = serializers.IntegerField(
        required=False,
        allow_null=True
    )

    bathroom_number = serializers.IntegerField(
        required=False,
        allow_null=True
    )

    city = serializers.CharField(
        required=False,
        allow_blank=True
    )

    country = serializers.CharField(
        required=False,
        allow_blank=True
    )

    address = serializers.CharField(
        required=False,
        allow_blank=True
    )

    listing_type = serializers.CharField(
        required=False,
        allow_blank=True
    )

    property_condition = serializers.CharField(
        required=False,
        allow_blank=True
    )

    located = serializers.CharField(
        required=False,
        allow_blank=True
    )

    terrain = serializers.CharField(
        required=False,
        allow_blank=True
    )

    apartment_type = serializers.CharField(
        required=False,
        allow_blank=True
    )

    structure = serializers.CharField(
        required=False,
        allow_blank=True
    )

    floor_level = serializers.CharField(
        required=False,
        allow_null=True
    )

    hot_water = serializers.CharField(
        required=False,
        allow_blank=True
    )

    sewage_system = serializers.CharField(
        required=False,
        allow_blank=True
    )

    description = serializers.CharField(
        required=False,
        allow_blank=True
    )

    registered = serializers.BooleanField(
        required=False
    )

    # ============================
    # MULTI
    # ============================

    technical_equipment = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )

    heating_type = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )

    public_transport = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )

    additional_furnishing = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )

    additional_equipment = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )

    # ============================
    # VALIDATION
    # ============================

    def validate(self, data):
        property_type = data["type"]
        category = data["category"]

        model_class = TYPE_TO_MODEL.get(property_type)

        if not model_class:
            raise serializers.ValidationError(
                "Nepoznat type."
            )

        expected_slug = model_class.CATEGORY_NAME

        # CASE 1: ima parent
        if category.parent:
            if category.parent.slug != expected_slug:
                raise serializers.ValidationError(
                    f"Kategorija ne pripada tipu '{property_type}'."
                )

        # CASE 2: nema parent
        else:
            if category.slug != expected_slug:
                raise serializers.ValidationError(
                    f"Kategorija ne pripada tipu '{property_type}'."
                )

        return data

    # ============================
    # CREATE
    # ============================

    def create(self, validated_data):
        print("🔥 CREATE SERIALIZER POZVAN 🔥")

        request = self.context.get("request")

        property_type = validated_data.pop("type")
        model_class = TYPE_TO_MODEL[property_type]

        # ============================
        # KONVERZIJA INTEGER POLJA
        # ============================

        for field in [
            "bathroom_number",
            "total_number_of_rooms",
        ]:
            value = validated_data.get(field)

            if value in ["", None]:
                validated_data[field] = None
            else:
                try:
                    validated_data[field] = int(value)
                except (ValueError, TypeError):
                    validated_data[field] = None

        # ============================
        # FILTRIRANJE PO MODELU
        # ============================

        allowed_fields = {
            field.name
            for field in model_class._meta.fields
        }

        filtered_data = {
            k: v
            for k, v in validated_data.items()
            if k in allowed_fields
            and v not in ["", None]
        }

        # ============================
        # CLIENT
        # ============================

        if (
            not request
            or not hasattr(request.user, "client_profile")
        ):
            raise serializers.ValidationError(
                "Korisnik nema klijentski profil."
            )

        filtered_data["client"] = request.user.client_profile

        # ============================
        # CREATE PROPERTY
        # ============================

        instance = model_class.objects.create(
            **filtered_data
        )

        # ============================
        # GENERATE TITLE
        # ============================

        instance.title = instance.generate_title()

        instance.save(
            update_fields=["title"]
        )

        return instance
        
    def update(self, instance, validated_data):
        property_type = validated_data.pop("type", None)

        # Sprečavamo promenu tipa postojeće nekretnine.
        if property_type and property_type != instance.type:
            raise serializers.ValidationError({
                "type": "Tip postojeće nekretnine ne može se menjati."
            })

        for field in [
            "bathroom_number",
            "total_number_of_rooms",
        ]:
            if field in validated_data:
                value = validated_data[field]

                if value in ["", None]:
                    validated_data[field] = None
                else:
                    try:
                        validated_data[field] = int(value)
                    except (ValueError, TypeError):
                        validated_data[field] = None

        model_class = instance.__class__

        allowed_fields = {
            field.name
            for field in model_class._meta.fields
        }

        for field, value in validated_data.items():
            if field in allowed_fields:
                setattr(instance, field, value)

        instance.save()

        return instance


class QuickLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuickLink
        fields = [
            "id",
            "title",
            "slug",
            "icon",
            "listing_types",
            "order",
        ]


class PropertyUpdateSerializer(serializers.Serializer):
    # Osnovna polja
    category = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Category.objects.all(),
        required=False,
        allow_null=True
    )

    title = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False
    )

    description = serializers.CharField(
        required=False,
        allow_blank=True
    )

    listing_type = serializers.CharField(required=False)

    country = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    city = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    registered = serializers.BooleanField(required=False)
    owner = serializers.BooleanField(required=False)

    area = serializers.DecimalField(
        max_digits=7,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    rooms = serializers.IntegerField(
        required=False,
        allow_null=True
    )

    total_number_of_rooms = serializers.IntegerField(
        required=False,
        allow_null=True
    )

    bathroom_number = serializers.IntegerField(
        required=False,
        allow_null=True
    )

    floor = serializers.IntegerField(
        required=False,
        allow_null=True
    )

    # Polja sa višestrukim izborom
    technical_equipment = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True
    )

    heating_type = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True
    )

    public_transport = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True
    )

    additional_furnishing = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True
    )

    additional_equipment = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True
    )

    property_condition = serializers.CharField(
        required=False,
        allow_blank=True
    )

    located = serializers.CharField(
        required=False,
        allow_blank=True
    )

    terrain = serializers.CharField(
        required=False,
        allow_blank=True
    )

    hot_water = serializers.CharField(
        required=False,
        allow_blank=True
    )

    sewage_system = serializers.CharField(
        required=False,
        allow_blank=True
    )

    # Apartment polja
    structure = serializers.CharField(
        required=False,
        allow_blank=True
    )

    apartment_type = serializers.CharField(
        required=False,
        allow_blank=True
    )

    floor_level = serializers.CharField(
        required=False,
        allow_blank=True
    )

    # House polja
    house_type = serializers.CharField(
        required=False,
        allow_blank=True
    )

    land_area_in_ares = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    house_category = serializers.CharField(
        required=False,
        allow_blank=True
    )

    yard_area = serializers.DecimalField(
        max_digits=7,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    # AgriculturalLand polja
    water_availability = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True
    )

    electricity_availability = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True
    )

    def validate(self, attrs):
        instance = self.instance

        if instance is None:
            raise serializers.ValidationError(
                "Nekretnina nije pronađena."
            )

        new_category = attrs.get("category")

        if new_category:
            current_category = instance.category

            # Dozvoljavamo promenu podkategorije,
            # ali ne i promenu osnovnog tipa nekretnine.
            current_parent = current_category.parent if current_category else None
            new_parent = new_category.parent

            current_type = (
                current_parent.slug
                if current_parent
                else current_category.slug if current_category else None
            )

            new_type = (
                new_parent.slug
                if new_parent
                else new_category.slug
            )

            if current_type != new_type:
                raise serializers.ValidationError({
                    "category": (
                        "Ne možete promeniti tip nekretnine "
                        "prilikom izmene oglasa."
                    )
                })

        return attrs

    def update(self, instance, validated_data):
        for field, value in validated_data.items():

            # Sprečavamo upis polja koja ne postoje na konkretnom modelu.
            if hasattr(instance, field):
                setattr(instance, field, value)

        instance.save()

        return instance
    
    

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = [
            "id",
            "conversation",
            "sender",
            "content",
            "timestamp",
            "is_read",
        ]
        read_only_fields = fields


class ConversationSerializer(serializers.ModelSerializer):
    participants = serializers.PrimaryKeyRelatedField(
        many=True,
        read_only=True
    )
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "participants",
            "created_at",
            "last_message",
        ]

    def get_last_message(self, obj):
        message = obj.messages.order_by("-timestamp").first()
        if not message:
            return None

        return MessageSerializer(message).data
    
