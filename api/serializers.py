from django.db import transaction
from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import *


User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    # User fields
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)

    # Client fields
    first_name = serializers.CharField(max_length=50)
    last_name = serializers.CharField(max_length=50)
    cell_phone = serializers.CharField(max_length=20)
    post_office_box = serializers.CharField(max_length=55, required=False, allow_blank=True)
    address = serializers.CharField(max_length=255)
    city = serializers.ChoiceField(choices=Client._meta.get_field("city").choices)
    postal_code = serializers.CharField(max_length=10)
    client_type = serializers.ChoiceField(choices=Client._meta.get_field("client_type").choices)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email već postoji.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        # Extract user data
        email = validated_data.pop("email")
        password = validated_data.pop("password")

        # Create user
        user = User.objects.create_user(
            email=email,
            password=password,
        )

        # Create client profile
        Client.objects.create(
            user=user,
            **validated_data
        )

        return user
    
class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = [
            "first_name",
            "last_name",
            "city",
            "address",
            "client_type",
        ]
    
class MeSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)
    cell_phone = serializers.CharField(required=False)
    address = serializers.CharField(required=False)
    city = serializers.CharField(required=False)
    postal_code = serializers.CharField(required=False)
    client_type = serializers.CharField(required=False)

    class Meta:
        model = User
        fields = [
            "email",
            "first_name",
            "last_name",
            "cell_phone",
            "address",
            "city",
            "postal_code",
            "client_type",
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
            })

        return data

    def update(self, instance, validated_data):
        client = getattr(instance, "client_profile", None)

        instance.email = validated_data.get("email", instance.email)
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
        fields = ["image", "is_main", "is_thumbnail"]

class PropertySerializer(serializers.Serializer):

    def add_images(self, obj, data):
        data["images"] = PropertyImageSerializer(
            obj.images.all(), many=True
        ).data
        return data

    def to_representation(self, obj):
        real_obj = obj  
        model_name = real_obj.__class__.__name__

        serializers_map = {
            "Apartment": (ApartmentSerializer, "apartment"),
            "House": (HouseSerializer, "house"),
            "AgriculturalLand": (AgriculturalLandSerializer, "agricultural_land"),
            "Room": (RoomSerializer, "room"),
            "OtherSpace": (OtherSpaceSerializer, "other_space"),
            "ConstructionLand": (ConstructionLandSerializer, "construction_land"),
            "Cottage": (CottageSerializer, "cottage"),
            "DailyRental": (DailyRentalSerializer, "daily_rental"),
            "BusinessSpace": (BusinessSpaceSerializer, "business_space"),
            "Hospitality": (HospitalitySerializer, "hospitality"),
            "SportFacility": (SportFacilitySerializer, "sport_facility"),
            "ProductionFacility": (ProductionFacilitySerializer, "production_facility"),
        }

        serializer_class, type_name = serializers_map.get(
            model_name,
            (None, None)
        )

        if serializer_class:
            data = serializer_class(real_obj).data
            data["type"] = type_name
            return self.add_images(real_obj, data)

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


class PropertyCreateSerializer(serializers.Serializer):

    # ============================
    # CORE
    # ============================
    type = serializers.ChoiceField(choices=list(TYPE_TO_MODEL.keys()))

    category = serializers.SlugRelatedField(
        queryset=Category.objects.all(),
        slug_field="slug"
    )

    title = serializers.CharField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    area = serializers.DecimalField(max_digits=7, decimal_places=2, required=False, allow_null=True)

    # 🔥 UMESTO IntegerField → CharField
    bathroom_number = serializers.CharField(required=False, allow_blank=True)
    total_number_of_rooms = serializers.CharField(required=False, allow_blank=True)

    # ============================
    # OPTIONAL
    # ============================

    city = serializers.CharField(required=False, allow_blank=True)
    country = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)

    listing_type = serializers.CharField(required=False, allow_blank=True)
    property_condition = serializers.CharField(required=False, allow_blank=True)
    located = serializers.CharField(required=False, allow_blank=True)
    terrain = serializers.CharField(required=False, allow_blank=True)

    apartment_type = serializers.CharField(required=False, allow_blank=True)
    structure = serializers.CharField(required=False, allow_blank=True)
    floor_level = serializers.CharField(required=False, allow_blank=True)

    hot_water = serializers.CharField(required=False, allow_blank=True)
    sewage_system = serializers.CharField(required=False, allow_blank=True)

    description = serializers.CharField(required=False, allow_blank=True)

    registered = serializers.BooleanField(required=False)

    # ============================
    # MULTI
    # ============================

    technical_equipment = serializers.ListField(child=serializers.CharField(), required=False)
    heating_type = serializers.ListField(child=serializers.CharField(), required=False)
    public_transport = serializers.ListField(child=serializers.CharField(), required=False)
    additional_furnishing = serializers.ListField(child=serializers.CharField(), required=False)
    additional_equipment = serializers.ListField(child=serializers.CharField(), required=False)

    # ============================
    # VALIDATION
    # ============================
    def validate(self, data):
        property_type = data["type"]
        category = data["category"]

        model_class = TYPE_TO_MODEL.get(property_type)

        if not model_class:
            raise serializers.ValidationError("Nepoznat type.")

        expected_slug = model_class.CATEGORY_NAME

        # 🔥 CASE 1: ima parent (normalno)
        if category.parent:
            if category.parent.slug != expected_slug:
                raise serializers.ValidationError(
                    f"Kategorija ne pripada tipu '{property_type}'."
                )

        # 🔥 CASE 2: nema parent (root kategorija)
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
        request = self.context.get("request")

        property_type = validated_data.pop("type")
        model_class = TYPE_TO_MODEL[property_type]

        # 🔥 KONVERZIJA BROJEVA
        for field in ["bathroom_number", "total_number_of_rooms", "area"]:
            value = validated_data.get(field)

            if value in ["", None]:
                validated_data[field] = None
            else:
                try:
                    validated_data[field] = int(value)
                except:
                    validated_data[field] = None

        # 🔥 filtriraj po modelu
        allowed_fields = {
            field.name for field in model_class._meta.fields
        }

        filtered_data = {
            k: v for k, v in validated_data.items()
            if k in allowed_fields and v not in ["", None]
        }

        # 🔥 client
        if request and hasattr(request.user, "client"):
            filtered_data["client"] = request.user.client

        return model_class.objects.create(**filtered_data)