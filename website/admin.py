from django.contrib import admin
from django import forms
from django.utils import timezone

# Register your models here.
# from django.contrib import admin
from .models import (
    VehicleType,
    Service,
    Booking,
    BlogPost,
    ContactMessage,
    CustomerFeedback,
    WarrantyClaim,
)


class BookingAdminForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ('status', 'payment_status', 'final_amount', 'payment_method')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    form = BookingAdminForm
    list_display = (
        'service',
        'user',
        'status',
        'payment_status',
        'final_amount',
        'payment_method',
    )
    list_filter = ('status', 'payment_status', 'payment_method')
    search_fields = ('user__email', 'vehicle_number', 'vehicle_model')
    readonly_fields = (
        'user',
        'service',
        'vehicle_number',
        'vehicle_model',
        'city',
        'service_date',
        'completed_at',
        'time_slot',
        'pickup_required',
        'pickup_address',
        'notes',
        'created_at',
        'payment_received_at',
    )
    fieldsets = (
        ('Booking details', {
            'fields': (
                'user',
                'service',
                'vehicle_number',
                'vehicle_model',
                'city',
                'service_date',
                'completed_at',
                'time_slot',
                'pickup_required',
                'pickup_address',
                'notes',
                'created_at',
            ),
        }),
        ('Service and payment', {
            'fields': (
                'status',
                'payment_status',
                'final_amount',
                'payment_method',
                'payment_received_at',
            ),
        }),
    )

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change and obj.pk:
            previous_status = Booking.objects.filter(pk=obj.pk).values_list('status', flat=True).first()
        if obj.status == Booking.Status.COMPLETED and previous_status != Booking.Status.COMPLETED:
            obj.completed_at = timezone.now()
        elif obj.status != Booking.Status.COMPLETED:
            obj.completed_at = None
        if obj.payment_status == Booking.PaymentStatus.PAID:
            obj.payment_received_at = obj.payment_received_at or timezone.now()
        else:
            obj.payment_received_at = None
        super().save_model(request, obj, form, change)


@admin.register(CustomerFeedback)
class CustomerFeedbackAdmin(admin.ModelAdmin):
    list_display = ('booking', 'customer', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('booking__user__email', 'booking__service__name', 'comment')
    readonly_fields = ('booking', 'rating', 'comment', 'created_at')

    @admin.display(description='Customer')
    def customer(self, obj):
        return obj.booking.user


@admin.register(WarrantyClaim)
class WarrantyClaimAdmin(admin.ModelAdmin):
    list_display = ('booking', 'customer', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at')
    search_fields = (
        'booking__user__email',
        'booking__vehicle_number',
        'booking__service__name',
        'description',
    )
    readonly_fields = ('booking', 'description', 'created_at', 'updated_at')
    fields = ('booking', 'description', 'status', 'staff_response', 'created_at', 'updated_at')

    @admin.display(description='Customer')
    def customer(self, obj):
        return obj.booking.user


for m in (VehicleType, Service, BlogPost, ContactMessage):
    admin.site.register(m)
