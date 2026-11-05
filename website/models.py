from datetime import timedelta

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.utils import timezone
from accounts.cities import City

# Create your models here.

class VehicleType(models.Model):          # Car, Bike, Truck, Auto Rickshaw
    name = models.CharField(max_length=50, unique=True)
    icon = models.ImageField(upload_to='vehicle_types/', blank=True)

    def __str__(self):
        return self.name

    @property
    def anchor(self):
        # "Car" -> car-services, "Auto Rickshaw" -> auto-services
        return slugify(self.name).split('-')[0] + '-services'
    
class Service(models.Model):              # Oil change, Brake repair, Full service...
    vehicle_type = models.ForeignKey(VehicleType, on_delete=models.CASCADE, related_name='services')
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    starting_price = models.DecimalField(max_digits=8, decimal_places=2)
    duration_hours = models.PositiveSmallIntegerField(default=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.vehicle_type} - {self.name}'


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONFIRMED = 'confirmed', 'Confirmed'
        IN_PROGRESS = 'in_progress', 'In progress'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    class PaymentStatus(models.TextChoices):
        UNPAID = 'unpaid', 'Unpaid'
        PAID = 'paid', 'Paid'

    class PaymentMethod(models.TextChoices):
        CASH = 'cash', 'Cash'
        UPI = 'upi', 'UPI'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    vehicle_number = models.CharField(max_length=20)
    vehicle_model = models.CharField(max_length=80)
    city = models.CharField(max_length=50, choices=City.choices, blank=True, default='')
    service_date = models.DateField()
    time_slot = models.CharField(max_length=20)
    pickup_required = models.BooleanField(default=False)
    pickup_address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_status = models.CharField(
        max_length=10,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID,
    )
    payment_method = models.CharField(
        max_length=10,
        choices=PaymentMethod.choices,
        blank=True,
    )
    final_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    payment_received_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(payment_status='unpaid')
                    | models.Q(
                        status='completed',
                        final_amount__gt=0,
                        payment_method__in=['cash', 'upi'],
                    )
                ),
                name='paid_booking_requires_completed_service',
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.payment_status == self.PaymentStatus.PAID:
            if self.status != self.Status.COMPLETED:
                errors['payment_status'] = 'Payment can only be recorded after service completion.'
            if not self.payment_method:
                errors['payment_method'] = 'Select cash or UPI for a received payment.'
            if self.final_amount is None or self.final_amount <= 0:
                errors['final_amount'] = 'Enter the final amount received.'
        elif self.payment_method:
            errors['payment_method'] = 'Choose a payment method only when payment is received.'

        if self.final_amount is not None and self.final_amount <= 0:
            errors['final_amount'] = 'The final amount must be greater than zero.'
        if errors:
            raise ValidationError(errors)

    @property
    def warranty_expires_at(self):
        if not self.completed_at:
            return None
        return self.completed_at + timedelta(days=30)

    @property
    def warranty_is_active(self):
        return (
            self.status == self.Status.COMPLETED
            and self.warranty_expires_at is not None
            and self.completed_at <= timezone.now() <= self.warranty_expires_at
        )


class WarrantyClaim(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending review'
        IN_REVIEW = 'in_review', 'In review'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Declined'
        RESOLVED = 'resolved', 'Resolved'

    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name='warranty_claim',
    )
    description = models.TextField(max_length=2000)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    staff_response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Warranty claim for booking #{self.booking_id}'


class CustomerFeedback(models.Model):
    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name='feedback',
    )
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True, max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1, rating__lte=5),
                name='customer_feedback_rating_1_to_5',
            ),
        ]

    def __str__(self):
        return f'{self.booking} - {self.rating}/5'


class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    image = models.ImageField(upload_to='blog/', blank=True)
    content = models.TextField()
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=150)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
