from django.db import models
from django.core.validators import RegexValidator
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.db.models.signals import post_save
from django.dispatch import receiver
from multiselectfield import MultiSelectField
from django.conf import settings
from .choices import  *
from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin,
    BaseUserManager
)
from django.utils import timezone
from django.utils.text import slugify
from django.utils.crypto import get_random_string
from polymorphic.models import PolymorphicModel
# ============================
# User Manager
# ============================

class UserManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email mora biti unet.")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser mora imati is_staff=True.")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser mora imati is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


# ============================
# Custom User Model
# ============================

class User(AbstractBaseUser, PermissionsMixin):

    email = models.EmailField(unique=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()
    email_verified = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email

class Client(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='client_profile'
    )

    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)

    cell_phone = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )
    


    post_office_box = models.CharField(
        max_length=55,
        blank=True,
        null=True
    )

    address = models.CharField(
        max_length=255,
        blank=True
    )

    city = models.CharField(
        max_length=32,
        choices=GRADOVI,
        blank=True
    )

    postal_code = models.CharField(
        max_length=10,
        validators=[RegexValidator(r'^\d+$', 'Only numeric characters are allowed.')],
        blank=True
    )

    client_type = models.CharField(
        max_length=32,
        choices=KLIJENT,
        blank=True
    )

    image = models.ImageField(
        upload_to='clients/profiles/',
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
    
class EmailVerificationCode(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_verification_code",
    )

    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Email verification: {self.user.email}"
    
    
    
class Conversation(models.Model):
    participants = models.ManyToManyField(
        User,
        related_name='conversations'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Conversation between {', '.join([u.email for u in self.participants.all()])}"


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"Message from {self.sender.email} at {self.timestamp.strftime('%Y-%m-%d %H:%M')}"


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="children"
    )
    


    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug

            while Category.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{get_random_string(4)}"

            self.slug = slug

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
    
class QuickLink(models.Model):
    title = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=50, blank=True)
    listing_types = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.title
    

class PropertyStatus(models.TextChoices):
    PENDING = "pending", "Na čekanju"
    ACTIVE = "active", "Aktivan"
    INACTIVE = "inactive", "Neaktivan"
    REJECTED = "rejected", "Odbijen"

class PropertyBase(PolymorphicModel):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, null=True, blank=True)
    technical_equipment = MultiSelectField(choices=TEHNICKA_OPREMLJENOST, blank=True, null=True)
    
    status = models.CharField(max_length=10, choices=PropertyStatus.choices, default=PropertyStatus.PENDING, db_index=True,)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,

    )
    construction_status = models.CharField(
        max_length=30,
        choices=NOVOGRADNJA_STATUS,
        blank=True,
        null=True
    )
    country = models.CharField(max_length=32, choices=DRZAVE, null=True, blank=True)
    title = models.CharField(max_length=255, blank=True,  null=True)
    last_updated = models.DateTimeField(auto_now=True)
    posted = models.DateTimeField(auto_now_add=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=255, blank=True,  null=True)
    city = models.CharField(max_length=32, choices=GRADOVI, blank=True)
    address = models.CharField(max_length=255, blank=True)
    listing_type = models.CharField(
        max_length=20, 
        choices=RENT_CHOICES
    )
    registered = models.BooleanField(default=False)
    owner = models.BooleanField(default=True)
    area = models.DecimalField(max_digits=7, decimal_places=2, blank=True, null=True)
    rooms = models.IntegerField(null=True, blank=True)
    agency = models.ForeignKey(
        "Agency",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="properties"
    )
    quick_links = models.ManyToManyField(
        QuickLink,
        blank=True,
        related_name="properties"
    )
    heating_type = MultiSelectField(choices=GREJANJE, blank=True)
    hot_water = models.CharField(max_length=25, choices=TOPLA_VODA, blank=True)
    sewage_system = models.CharField(max_length=32, choices=KANALIZACIJA, blank=True)
    floor = models.IntegerField(null=True, blank=True)
    located = models.CharField(max_length=25, choices=POZICIJA, blank=True)
    public_transport = MultiSelectField(choices=GRADSKI_PREVOZ, blank=True, null=True)
    bathroom_number = models.IntegerField(blank=True, null=True)
    total_number_of_rooms = models.IntegerField(blank=True, null=True)
    additional_furnishing = MultiSelectField(choices=SIGURNOSNA_OPREMA, blank=True, null=True)
    additional_equipment = MultiSelectField(choices=DODATNA_OPREMLJENOST, blank=True, null=True)
    is_feautured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    property_condition = models.CharField(max_length=25, choices=STANJE_NEKRETNINE, blank=True)
    images = GenericRelation('PropertyImage', related_query_name='properties')
    terrain = models.CharField(max_length=23, choices=TEREN, blank=True)
    
    def generate_title(self):
        parts = []

        # Kategorija
        if self.category:
            title = self.category.name

            # Tip oglasa
            if self.listing_type == "prodaja":
                title += " na prodaju"

            elif self.listing_type == "iznajmljivanje":
                title += " za izdavanje"

            parts.append(title)

        # Lokacija
        if self.located:
            parts.append(self.get_located_display())

        elif self.city:
            parts.append(
                self.city.replace("_", " ").title())

        return ", ".join(parts) or "Nekretnina"

        
class PropertyImage(models.Model):
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE
    )
    object_id = models.PositiveIntegerField()
    property = GenericForeignKey('content_type', 'object_id')

    # Originalna fotografija
    image = models.ImageField(
        upload_to='properties/%Y/%m/%d/'
    )

    # Optimizovane fotografije
    thumbnail = models.ImageField(
        upload_to='properties/optimized/thumbnails/',
        blank=True,
        null=True
    )
    medium = models.ImageField(
        upload_to='properties/optimized/medium/',
        blank=True,
        null=True
    )
    large = models.ImageField(
        upload_to='properties/optimized/large/',
        blank=True,
        null=True
    )

    is_main = models.BooleanField(default=False)
    is_thumbnail = models.BooleanField(default=False)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Property image #{self.pk}"
    
class PropertyFavorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites"
    )

    property = models.ForeignKey(
        PropertyBase,
        on_delete=models.CASCADE,
        related_name="favorite_users"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "property"],
                name="unique_property_favorite"
            )
        ]

class Apartment(PropertyBase):
    CATEGORY_NAME = "stanovi"
    
    structure = models.CharField(max_length=23, choices=STRUKTURA_CHOICES, blank=True)
    apartment_type = models.CharField(max_length=25, choices=VRSTA_STANA, blank=True)
    floor_level = models.CharField(max_length=25, choices=SPRATNOST, blank=True)
    orientation = models.CharField(
        max_length=20,
        choices=ORIJENTACIJA_CHOICES,
        blank=True,
        default="",
    )
    furnished = models.CharField(
    max_length=20,
    choices=FURNISHED_CHOICES,
    blank=True,
    default="",
)
    
    pass

class House(PropertyBase):
    CATEGORY_NAME = "kuce"
    
    house_type = models.CharField(max_length=23, choices=TIP_KUCE, blank=True)
    land_area_in_ares = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    house_category = models.CharField(max_length=23, choices=VRSTA_KUCE, blank=True)
    yard_area = models.DecimalField(max_digits=7, decimal_places=2, blank=True, null=True)
    
    pass

class AgriculturalLand(PropertyBase):
    CATEGORY_NAME = "poljoprivredna_zemljista"

    water_availability = MultiSelectField(choices=VODA_CHOICES, blank=True, null=True)
    electricity_availability = MultiSelectField(choices=STRUJA_CHOICES, blank=True, null=True)

    pass

class Room(PropertyBase):
    CATEGORY_NAME = "sobe"
    
    floor_level = models.CharField(max_length=25, choices=SPRATNOST, blank=True)
    pass


class OtherSpace(PropertyBase):
    CATEGORY_NAME = "ostali_tipovi_prostora"
    pass


class ConstructionLand(PropertyBase):
    CATEGORY_NAME = "gradjevinska_zemljista"
    pass


class Cottage(PropertyBase):
    CATEGORY_NAME = "vikendice_i_brvnare"
    pass


class DailyRental(PropertyBase):
    CATEGORY_NAME = "stan_na_dan"
    pass


class BusinessSpace(PropertyBase):
    CATEGORY_NAME = "poslovni_prostori"
    pass


class Hospitality(PropertyBase):
    CATEGORY_NAME = "ugostiteljski_objekti"
    pass


class SportFacility(PropertyBase):
    CATEGORY_NAME = "sportski_objekti"
    pass


class ProductionFacility(PropertyBase):
    CATEGORY_NAME = "proizvodni_objekti"
    pass


class Agency(models.Model):
    client = models.OneToOneField(
        Client,
        on_delete=models.CASCADE,
        related_name="agency"
    )
    

    title = models.CharField(max_length=255)

    city = models.CharField(
        max_length=32,
        choices=GRADOVI,
        blank=True,
        null=True
    )

    country = models.CharField(
        max_length=32,
        choices=DRZAVE,
        blank=True,
        null=True
    )

    postal_code = models.CharField(
        max_length=10,
        validators=[
            RegexValidator(
                r'^\d+$',
                'Only numeric characters are allowed.'
            )
        ]
    )

    summary = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    description = models.CharField(
        max_length=755,
        blank=True,
        null=True
    )

    broker_registration_number = models.IntegerField()

    business_phone = models.CharField(max_length=20)

    cell_phone = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    slug = models.SlugField(
        max_length=255,
        unique=True,
        blank=True
    )
    
    website = models.URLField(
        max_length=200,
        blank=True,
        null=True
    )

    logo = models.ImageField(
        upload_to='agencies/logos/',
        blank=True,
        null=True
    )

    approved = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1

            while Agency.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

class AgencyMembership(models.Model):
    agency = models.ForeignKey(
        Agency,
        on_delete=models.CASCADE,
        related_name="members"
    )

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="agency_memberships"
    )

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["agency", "client"],
                name="unique_agency_member"
            )
        ]

class Investor(models.Model):
    title = models.CharField(max_length=255)
    city = models.CharField(max_length=32, choices=GRADOVI, blank=True)
    country = models.CharField(max_length=32, choices=DRZAVE)
    postal_code = models.CharField(max_length=10, blank=True, validators=[RegexValidator(r'^\d+$', 'Only numeric characters are allowed.')])

    summary = models.CharField(max_length=255, blank=True)
    description = models.CharField(max_length=755, blank=True)

    business_phone = models.CharField(max_length=20)
    cell_phone = models.CharField(max_length=20, blank=True)
    website = models.URLField(max_length=200, blank=True)
    logo = models.ImageField(upload_to='investors/logos/', blank=True)
    

class Bank(models.Model):
    title = models.CharField(max_length=255)
    city = models.CharField(max_length=32, choices=GRADOVI, blank=True)
    country = models.CharField(max_length=32, choices=DRZAVE, blank=True)
    postal_code = models.CharField(max_length=10, blank=True, validators=[RegexValidator(r'^\d+$', 'Only numeric characters are allowed.')])

    summary = models.CharField(max_length=255, blank=True)
    description = models.CharField(max_length=755, blank=True)

    business_phone = models.CharField(max_length=20, blank=True)
    cell_phone = models.CharField(max_length=20, blank=True)
    website = models.URLField(max_length=200, blank=True)
    logo = models.ImageField(upload_to='banks/logos/', blank=True)
    
class Advertisement(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="advertisements/images/", blank=True, null=True)
    video = models.FileField(upload_to="advertisements/videos/", blank=True, null=True)

    url = models.URLField(max_length=300, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title
    
    
class GoogleAccount(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="google_account",
    )

    google_sub = models.CharField(
        max_length=255,
        unique=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Google account: {self.user.email}"