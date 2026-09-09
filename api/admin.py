from django.contrib import admin
from . models import *
from polymorphic.admin import PolymorphicParentModelAdmin, PolymorphicChildModelAdmin

admin.site.register(User)
admin.site.register(Client)
admin.site.register(PropertyImage)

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

    list_display = ("id", "title", "price", "city", "created_at")
    
class ApartmentAdmin(PolymorphicChildModelAdmin):
    base_model = Apartment


class HouseAdmin(PolymorphicChildModelAdmin):
    base_model = House


class RoomAdmin(PolymorphicChildModelAdmin):
    base_model = Room


class AgriculturalLandAdmin(PolymorphicChildModelAdmin):
    base_model = AgriculturalLand


class OtherSpaceAdmin(PolymorphicChildModelAdmin):
    base_model = OtherSpace


class ConstructionLandAdmin(PolymorphicChildModelAdmin):
    base_model = ConstructionLand


class CottageAdmin(PolymorphicChildModelAdmin):
    base_model = Cottage


class DailyRentalAdmin(PolymorphicChildModelAdmin):
    base_model = DailyRental


class BusinessSpaceAdmin(PolymorphicChildModelAdmin):
    base_model = BusinessSpace


class HospitalityAdmin(PolymorphicChildModelAdmin):
    base_model = Hospitality


class SportFacilityAdmin(PolymorphicChildModelAdmin):
    base_model = SportFacility


class ProductionFacilityAdmin(PolymorphicChildModelAdmin):
    base_model = ProductionFacility
    
    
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