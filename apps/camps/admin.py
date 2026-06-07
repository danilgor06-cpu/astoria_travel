from django.contrib import admin

from .models import (
    Amenity,
    Camp,
    CampAmenity,
    CampDayOverride,
    CampExtraService,
    CampImage,
    Review,
)


class CampImageInline(admin.TabularInline):
    model = CampImage
    extra = 1


class CampAmenityInline(admin.TabularInline):
    model = CampAmenity
    extra = 1


class CampExtraServiceInline(admin.TabularInline):
    model = CampExtraService
    extra = 0


@admin.register(Camp)
class CampAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'camp_type',
        'price_per_night',
        'rating',
        'owner',
        'created_at',
    )
    list_filter = ('camp_type', 'created_at')
    search_fields = ('name', 'address', 'description')
    inlines = (CampImageInline, CampAmenityInline, CampExtraServiceInline)


@admin.register(CampImage)
class CampImageAdmin(admin.ModelAdmin):
    list_display = ('camp', 'is_main', 'image')
    list_filter = ('is_main',)
    search_fields = ('camp__name',)


@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon')
    search_fields = ('name', 'icon')


@admin.register(CampAmenity)
class CampAmenityAdmin(admin.ModelAdmin):
    list_display = ('camp', 'amenity')
    list_filter = ('amenity',)
    search_fields = ('camp__name', 'amenity__name')


@admin.register(CampDayOverride)
class CampDayOverrideAdmin(admin.ModelAdmin):
    list_display = ('camp', 'date', 'is_blocked', 'special_price')
    list_filter = ('is_blocked',)
    date_hierarchy = 'date'


@admin.register(CampExtraService)
class CampExtraServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'camp', 'price', 'is_active', 'sort_order')
    list_filter = ('is_active',)
    search_fields = ('name', 'camp__name')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('camp', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('comment', 'camp__name', 'user__username')
