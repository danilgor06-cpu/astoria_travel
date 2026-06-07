from django.contrib import admin

from .models import Booking, BookingExtraLine


class BookingExtraLineInline(admin.TabularInline):
    model = BookingExtraLine
    extra = 0
    readonly_fields = ('line_total',)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'camp',
        'user',
        'check_in_date',
        'check_out_date',
        'accommodation_total',
        'extras_total',
        'total_price',
        'payment_status',
        'status',
        'full_name',
        'created_at',
    )
    list_filter = (
        'status',
        'payment_status',
        'payment_method',
        'check_in_date',
        'check_out_date',
        'created_at',
    )
    search_fields = (
        'full_name',
        'phone',
        'email',
        'comment',
        'camp__name',
        'user__username',
        'payment_external_id',
    )
    date_hierarchy = 'check_in_date'
    inlines = (BookingExtraLineInline,)
