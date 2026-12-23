from django.contrib import admin
from . models import *
from polymorphic.admin import PolymorphicParentModelAdmin, PolymorphicChildModelAdmin
from django.contrib.contenttypes.admin import GenericTabularInline

admin.site.register(User)
admin.site.register(Client)
admin.site.register(PropertyImage)

from django.utils.html import format_html


class PropertyImageInline(GenericTabularInline):
    model = PropertyImage
    extra = 0

    fields = (
        "image_preview",
        "thumbnail_preview",
        "medium_preview",
        "large_preview",
        "is_main",
        "is_thumbnail",
    )

    readonly_fields = (
        "image_preview",
        "thumbnail_preview",
        "medium_preview",
        "large_preview",
    )

    @admin.display(description="Original")
    def image_preview(self, obj):
        if obj and obj.image:
            return format_html(
                '<a href="{}" target="_blank">'
                '<img src="{}" style="width:120px; height:90px; object-fit:cover;" />'
                '</a>',
                obj.image.url,
                obj.image.url,
            )
        return "-"

    @admin.display(description="Thumbnail")
    def thumbnail_preview(self, obj):
        if obj and obj.thumbnail:
            return format_html(
                '<img src="{}" style="width:100px; height:75px; object-fit:cover;" />',
                obj.thumbnail.url,
            )
        return "-"

    @admin.display(description="Medium")
    def medium_preview(self, obj):
        if obj and obj.medium:
            return format_html(
                '<img src="{}" style="width:120px; height:90px; object-fit:cover;" />',
                obj.medium.url,
            )
        return "-"

    @admin.display(description="Large")
    def large_preview(self, obj):
        if obj and obj.large:
            return format_html(
                '<img src="{}" style="width:120px; height:90px; object-fit:cover;" />',
                obj.large.url,
            )
        return "-"
    
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent")
    list_filter = ("parent",)
    search_fields = ("name",)
    ordering = ("parent", "name")
    
@admin.register(PropertyBase)
class PropertyBaseAdmin(PolymorphicParentModelAdmin):
    base_model = PropertyBase

    child_models = (
        Apartment,
        House,
        Room,
        AgriculturalLand,
        OtherSpace,
        ConstructionLand,
        Cottage,
        DailyRental,
        BusinessSpace,
        Hospitality,
        SportFacility,
        ProductionFacility,
    )

    inlines = [PropertyImageInline]

    list_display = (
        "id",
        "title",
        "city",
        "created_at",
        "status",
        "category",
        "client",
        "agency",
    )

    filter_horizontal = ("quick_links",)
    
class ApartmentAdmin(PolymorphicChildModelAdmin):
    base_model = Apartment
    inlines = [PropertyImageInline]


class HouseAdmin(PolymorphicChildModelAdmin):
    base_model = House
    inlines = [PropertyImageInline]


class RoomAdmin(PolymorphicChildModelAdmin):
    base_model = Room
    inlines = [PropertyImageInline]


class AgriculturalLandAdmin(PolymorphicChildModelAdmin):
    base_model = AgriculturalLand
    inlines = [PropertyImageInline]

class OtherSpaceAdmin(PolymorphicChildModelAdmin):
    base_model = OtherSpace
    inlines = [PropertyImageInline]

class ConstructionLandAdmin(PolymorphicChildModelAdmin):
    base_model = ConstructionLand
    inlines = [PropertyImageInline]

class CottageAdmin(PolymorphicChildModelAdmin):
    base_model = Cottage
    inlines = [PropertyImageInline]

class DailyRentalAdmin(PolymorphicChildModelAdmin):
    base_model = DailyRental


class BusinessSpaceAdmin(PolymorphicChildModelAdmin):
    base_model = BusinessSpace
    inlines = [PropertyImageInline]

class HospitalityAdmin(PolymorphicChildModelAdmin):
    base_model = Hospitality
    inlines = [PropertyImageInline]

class SportFacilityAdmin(PolymorphicChildModelAdmin):
    base_model = SportFacility
    inlines = [PropertyImageInline]

class ProductionFacilityAdmin(PolymorphicChildModelAdmin):
    base_model = ProductionFacility
    inlines = [PropertyImageInline]        
    
admin.site.register(Apartment, ApartmentAdmin)
admin.site.register(House, HouseAdmin)
admin.site.register(Room, RoomAdmin)
admin.site.register(AgriculturalLand, AgriculturalLandAdmin)
admin.site.register(OtherSpace, OtherSpaceAdmin)
admin.site.register(ConstructionLand, ConstructionLandAdmin)
admin.site.register(Cottage, CottageAdmin)
admin.site.register(DailyRental, DailyRentalAdmin)
admin.site.register(BusinessSpace, BusinessSpaceAdmin)
admin.site.register(Hospitality, HospitalityAdmin)
admin.site.register(SportFacility, SportFacilityAdmin)
admin.site.register(ProductionFacility, ProductionFacilityAdmin)

admin.site.register(Agency)
admin.site.register(AgencyMembership)
@admin.register(QuickLink)
class QuickLinkAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "slug",
        "listing_types",
        "is_active",
        "order",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "title",
        "slug",
    )

    list_editable = (
        "is_active",
        "order",
    )

    ordering = ("order",)