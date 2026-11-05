import json
import re

from django.http import JsonResponse
from django.urls import reverse
from django.shortcuts import render
# from django.shortcuts import render
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .models import VehicleType, Service
from .forms import (
    BookingForm,
    ContactMessageForm,
    CustomerFeedbackForm,
    RATING_CHOICES,
    WarrantyClaimForm,
)
from .models import Booking, ContactMessage, CustomerFeedback, WarrantyClaim
# from django.utils import timezone

# Create your views here.
def _service_statistics():
    completed_bookings = Booking.objects.filter(status=Booking.Status.COMPLETED)
    rating_summary = CustomerFeedback.objects.aggregate(
        average=Avg('rating'),
        count=Count('id'),
    )
    average_rating = rating_summary['average']
    return {
        'average_rating': round(average_rating, 1) if average_rating is not None else None,
        'rating_count': rating_summary['count'],
        'customers_served': completed_bookings.values('user_id').distinct().count(),
        'services_completed': completed_bookings.count(),
        'available_services': Service.objects.filter(is_active=True).count(),
    }


def home(request):
    "Render home page view"
    feedback = CustomerFeedback.objects.select_related(
        'booking__service',
    ).order_by('-created_at')
    context = _service_statistics()
    context.update({
        'recent_feedback': feedback[:3],
    })
    return render(request, 'website/home.html', context)

def services(request):
    "Render all services page view"
    active = Service.objects.filter(is_active=True).order_by('starting_price')
    types = (VehicleType.objects
             .prefetch_related(Prefetch('services', queryset=active))
             .order_by('id'))
    return render(request, 'website/services.html', {'vehicle_types': types})


@require_POST
def service_assistant(request):
    """Answer common service questions using the active service catalogue."""
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'error': 'Please send a valid message.'}, status=400)

    if not isinstance(payload, dict) or not isinstance(payload.get('message'), str):
        return JsonResponse({'error': 'Please enter a message.'}, status=400)

    message = payload['message'].strip().lower()
    if not message or len(message) > 500:
        return JsonResponse(
            {'error': 'Enter a message between 1 and 500 characters.'},
            status=400,
        )

    words = set(re.findall(r'\w+', message))
    if words.intersection({'hi', 'hello', 'hey', 'good', 'namaste'}):
        return JsonResponse({
            'reply': 'Hello! I can help you find services, starting prices, and booking information. What do you need?',
        })

    mentions_pickup = re.search(
        r'\b(pick[\s-]*up|drop[\s-]*off|collection|collect|doorstep)\b',
        message,
    )
    asks_whether_free = re.search(
        r'\b(free|charge|charged|cost|payment|pay)\b',
        message,
    )
    if mentions_pickup and asks_whether_free:
        return JsonResponse({
            'reply': (
                'Yes. Pickup and drop are free for service bookings within our supported service area. '
                'Share your pickup address when booking so our team can confirm availability.'
            ),
            'link': {'label': 'Book a service', 'url': reverse('website:booking')},
        })

    if mentions_pickup:
        return JsonResponse({
            'reply': (
                'To arrange pickup, book a service, choose a date and time slot, and enter your pickup address. '
                'Our team will confirm the request. Pickup and drop are free within our supported service area.'
            ),
            'link': {'label': 'Book a service', 'url': reverse('website:booking')},
        })

    if words.intersection({'book', 'booking', 'appointment', 'schedule'}):
        return JsonResponse({
            'reply': 'You can choose a service and request a booking here:',
            'link': {'label': 'Book a service', 'url': reverse('website:booking')},
        })

    if words.intersection({'hour', 'hours', 'timing', 'timings', 'open', 'opening', 'close', 'closed'}):
        return JsonResponse({
            'reply': 'We are open every day, Monday to Sunday, from 9 AM to 6 PM.',
        })

    if words.intersection({'location', 'address', 'where', 'located'}):
        return JsonResponse({
            'reply': 'We are at 12 Service Road, Chennai, Tamil Nadu.',
            'link': {'label': 'Contact us', 'url': reverse('website:contact_us')},
        })

    vehicle_keywords = {
        'car': {'car', 'cars'},
        'bike': {'bike', 'bikes', 'motorcycle', 'motorcycles'},
        'truck': {'truck', 'trucks', 'lorry', 'lorries'},
        'auto': {'auto', 'rickshaw', 'rickshaws'},
    }
    vehicle_anchor = None
    for anchor, keywords in vehicle_keywords.items():
        if words.intersection(keywords):
            vehicle_anchor = f'{anchor}-services'
            break

    generic_words = {
        'a', 'an', 'and', 'are', 'available', 'can', 'car', 'cars', 'cost',
        'do', 'for', 'give', 'how', 'i', 'in', 'is', 'me', 'much', 'of',
        'offer', 'price', 'prices', 'service', 'services', 'show', 'starting',
        'the', 'to', 'vehicle', 'what', 'which', 'with',
    }
    service_words = words - generic_words
    services_query = Service.objects.filter(is_active=True).select_related('vehicle_type')
    if vehicle_anchor:
        vehicle_name = 'Auto Rickshaw' if vehicle_anchor == 'auto-services' else vehicle_anchor.split('-')[0].title()
        services_query = services_query.filter(vehicle_type__name__iexact=vehicle_name)

    matching_services = [
        service for service in services_query.order_by('starting_price')
        if service_words.intersection(re.findall(r'\w+', service.name.lower()))
    ]

    asks_price = bool(words.intersection({'price', 'prices', 'cost', 'much', 'starting', 'charge', 'charges'}))
    if matching_services:
        if asks_price:
            results = matching_services[:5]
            reply = 'Starting prices: ' + '; '.join(
                f'{service.name} ({service.vehicle_type.name}) from ₹{service.starting_price:,.0f}'
                for service in results
            ) + '.'
        else:
            service = matching_services[0]
            reply = (
                f'{service.name} for {service.vehicle_type.name} starts at '
                f'₹{service.starting_price:,.0f}.'
            )
        return JsonResponse({
            'reply': reply,
            'link': {
                'label': 'View service catalogue',
                'url': reverse('website:services'),
            },
        })

    if vehicle_anchor or words.intersection({'service', 'services', 'available', 'offer', 'show', 'list'}):
        results = list(services_query.order_by('starting_price')[:6])
        if results:
            heading = f'{results[0].vehicle_type.name} services' if vehicle_anchor else 'Popular services'
            reply = heading + ': ' + '; '.join(
                f'{service.name} from ₹{service.starting_price:,.0f}'
                for service in results
            ) + '.'
        else:
            reply = 'I could not find active services for that vehicle type. Please check the service catalogue.'
        return JsonResponse({
            'reply': reply,
            'link': {
                'label': 'Browse all services',
                'url': reverse('website:services') + (f'#{vehicle_anchor}' if vehicle_anchor else ''),
            },
        })

    return JsonResponse({
        'reply': 'I can help with available services, starting prices, opening hours, location, or booking. Try asking “What services are available for cars?”',
    })


# def services(request):
#     return render(request, 'website/services.html')

@login_required
def dashboard(request):
    "Render home page view"
    all_bookings = request.user.bookings.select_related(
        'service__vehicle_type',
        'feedback',
        'warranty_claim',
    )
    status = request.GET.get('status', '')
    bookings = all_bookings.filter(status=status) if status in Booking.Status.values else all_bookings
    S = Booking.Status
    return render(request, 'website/dashboard.html', {
        'bookings': bookings,
        'current': status,
        'statuses': Booking.Status.choices,
        'total': all_bookings.count(),
        'active': all_bookings.filter(status__in=[S.PENDING, S.CONFIRMED, S.IN_PROGRESS]).count(),
        'completed': all_bookings.filter(status=S.COMPLETED).count(),
        'rating_choices': RATING_CHOICES,
    })


@login_required
@require_POST
def submit_feedback(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('service'),
        pk=pk,
        user=request.user,
    )
    if booking.status != Booking.Status.COMPLETED:
        messages.error(request, 'You can leave feedback after the service is completed.')
        return redirect('website:dashboard')
    if CustomerFeedback.objects.filter(booking=booking).exists():
        messages.info(request, 'You have already submitted feedback for this service.')
        return redirect('website:dashboard')

    form = CustomerFeedbackForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Please select a valid star rating.')
        return redirect('website:dashboard')

    try:
        with transaction.atomic():
            feedback = form.save(commit=False)
            feedback.booking = booking
            feedback.save()
    except IntegrityError:
        messages.info(request, 'You have already submitted feedback for this service.')
        return redirect('website:dashboard')

    messages.success(request, 'Thank you for sharing your feedback!')
    return redirect('website:dashboard')


@login_required
def warranty_claim(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('service', 'service__vehicle_type'),
        pk=pk,
        user=request.user,
    )
    claim = WarrantyClaim.objects.filter(booking=booking).first()
    if claim:
        return render(request, 'website/warranty_claim.html', {
            'booking': booking,
            'claim': claim,
        })

    if not booking.warranty_is_active:
        messages.error(request, 'Warranty claims are available only within 30 days after service completion.')
        return redirect('website:dashboard')

    form = WarrantyClaimForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                claim = form.save(commit=False)
                claim.booking = booking
                claim.save()
        except IntegrityError:
            messages.info(request, 'A warranty claim has already been submitted for this service.')
            return redirect('website:warranty_claim', pk=booking.pk)

        messages.success(request, 'Your warranty claim has been submitted for review.')
        return redirect('website:warranty_claim', pk=booking.pk)

    return render(request, 'website/warranty_claim.html', {
        'booking': booking,
        'form': form,
    })


@login_required
@require_POST
def cancel_booking(request, pk):
    "Cancel booking"
    booking = get_object_or_404(Booking, pk=pk, user=request.user)   # only your own bookings
    if booking.status in (Booking.Status.PENDING, Booking.Status.CONFIRMED):
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=['status'])
        messages.success(request, 'Booking cancelled.')
    else:
        messages.error(request, 'This booking can no longer be cancelled.')
    return redirect('website:dashboard')

def blog(request):
    "Render blog page view"
    return render(request, 'website/blog.html')

def about_us(request):
    "Render about page view"
    return render(request, 'website/about_us.html', _service_statistics())

def contact_us(request):
    if request.method == 'POST':
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Thanks for contacting us. Your message has been received.')
            return redirect('website:contact_us')
    else:
        form = ContactMessageForm()
    return render(request, 'website/contact_us.html', {'form': form})

@login_required
def booking(request):
    "Render booking page view"
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user        # the logged-in customer
            booking.save()
            messages.success(
                request,
                f'Booking received for {booking.service.name} on '
                f'{booking.service_date:%d %b %Y}. We will confirm it shortly.')
            return redirect('website:booking')
    else:
        initial = {'city': request.user.city}
        service_id = request.GET.get('service')      # /booking/?service=3
        if service_id and service_id.isdigit():
            initial['service'] = int(service_id)
        form = BookingForm(initial=initial)

    # data for the JavaScript that filters services by vehicle type
    service_map = {
        s.id: {
            'type': s.vehicle_type_id,
            'name': s.name,
            'price': str(s.starting_price),
            'hours': s.duration_hours,
        }
        for s in Service.objects.filter(is_active=True)
    }
    recent = request.user.bookings.select_related('service__vehicle_type')[:5]

    return render(request, 'website/booking.html', {
        'form': form,
        'service_map': service_map,
        'recent_bookings': recent,
    })
