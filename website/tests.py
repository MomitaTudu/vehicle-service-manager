import json
from datetime import date, timedelta

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.cities import City
from .admin import BookingAdmin, BookingAdminForm
from .forms import BookingForm
from .models import (
    Booking,
    ContactMessage,
    CustomerFeedback,
    Service,
    VehicleType,
    WarrantyClaim,
)


class BookingCatalogTests(TestCase):
    def test_public_home_does_not_link_to_admin_login(self):
        response = self.client.get(reverse('website:home'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse('admin:login'))
        self.assertNotContains(response, 'Staff login')

    def test_homepage_shows_empty_rating_state_when_no_feedback_exists(self):
        response = self.client.get(reverse('website:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'no customer ratings yet')
        self.assertContains(response, 'No customer ratings yet.')
        self.assertNotContains(response, '4.6')
        self.assertNotContains(response, 'Fair estimate, fair bill')

    def test_homepage_stats_use_real_completed_bookings_and_active_services(self):
        user = get_user_model().objects.create_user(
            email='homepage-stats@example.com',
            full_name='Homepage Stats',
            mobile='9000000011',
            password='TestPassword!482',
        )
        service = Service.objects.get(name='Periodic service', vehicle_type__name='Car')
        Booking.objects.create(
            user=user,
            service=service,
            vehicle_number='TN09AB1234',
            vehicle_model='Homepage Stats Vehicle',
            service_date=date.today(),
            time_slot='09:00 - 11:00',
            status=Booking.Status.COMPLETED,
        )
        Service.objects.create(
            vehicle_type=service.vehicle_type,
            name='Inactive homepage test service',
            starting_price='100.00',
            is_active=False,
        )

        response = self.client.get(reverse('website:home'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['customers_served'], 1)
        self.assertEqual(response.context['services_completed'], 1)
        self.assertEqual(response.context['available_services'], 30)
        self.assertContains(response, 'Customers served')
        self.assertContains(response, 'Services completed')
        self.assertContains(response, 'Available services')
        self.assertContains(response, 'about-cta-button')
        self.assertContains(response, 'about-booking-button')
        self.assertContains(response, '>View services</a>')
        self.assertContains(response, 'Book a service')
        self.assertNotContains(response, '20,000+')
        self.assertNotContains(response, '35,000+')
        self.assertNotContains(response, '40+')

    def test_about_page_uses_real_statistics_instead_of_sample_figures(self):
        response = self.client.get(reverse('website:about_us'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['customers_served'], 0)
        self.assertEqual(response.context['services_completed'], 0)
        self.assertEqual(response.context['available_services'], 30)
        self.assertContains(response, 'Customers served')
        self.assertContains(response, 'Services completed')
        self.assertContains(response, 'Available services')
        self.assertNotContains(response, '20,000+')
        self.assertNotContains(response, '35,000+')
        self.assertNotContains(response, '40+')

    def test_contact_page_shows_modern_support_details(self):
        response = self.client.get(reverse('website:contact_us'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-bs-toggle="offcanvas"')
        self.assertContains(response, 'id="siteNavigation"')
        self.assertContains(response, 'class="site-desktop-links"')
        self.assertContains(response, 'site-nav-actions')
        self.assertContains(response, 'Book a service')
        self.assertContains(response, 'Log in')
        self.assertContains(response, 'class="contact-form-card"')
        self.assertContains(response, 'class="contact-form"')
        self.assertContains(response, 'contact-submit')
        self.assertContains(response, 'contact-hero-actions')
        self.assertContains(response, 'href="tel:+919000000000"')
        self.assertContains(response, 'href="mailto:care@vehicleservicemanager.example"')
        self.assertContains(response, 'Call our team')
        self.assertContains(response, 'Email us')
        self.assertContains(response, 'class="social-icons"')
        self.assertContains(response, 'href="https://www.facebook.com/"')
        self.assertContains(response, 'href="https://www.instagram.com/"')
        self.assertContains(response, 'href="https://www.youtube.com/"')
        self.assertContains(response, 'href="https://x.com/"')
        self.assertNotContains(response, 'LinkedIn')
        self.assertContains(response, 'footer-social-links')
        self.assertContains(response, 'aria-label="Social media"')
        self.assertContains(response, 'aria-label="Facebook homepage"')
        self.assertContains(response, 'aria-label="Instagram homepage"')
        self.assertContains(response, 'aria-label="YouTube homepage"')
        self.assertContains(response, 'aria-label="X homepage"')
        self.assertNotContains(response, 'Available every day')

    def test_blog_page_renders_guide_cards_and_matching_articles(self):
        response = self.client.get(reverse('website:blog'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'blog-guide-card')
        self.assertContains(response, 'blog-article-card')
        self.assertContains(response, 'class="cta"')
        self.assertContains(response, 'blog-cta-heading')
        self.assertContains(response, 'View services')
        for guide_id in ('warning-signs', 'prepare-for-service', 'service-records'):
            self.assertContains(response, f'href="#{guide_id}"')
            self.assertContains(response, f'id="{guide_id}"')

    def test_contact_form_saves_message_and_shows_confirmation(self):
        response = self.client.post(reverse('website:contact_us'), {
            'name': 'Contact Test',
            'email': 'contact-test@example.com',
            'subject': 'Booking question',
            'message': 'I have a question about a service booking.',
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.redirect_chain), 1)
        self.assertEqual(ContactMessage.objects.count(), 1)
        contact = ContactMessage.objects.get()
        self.assertEqual(contact.subject, 'Booking question')
        self.assertContains(response, 'Your message has been received.')

    def test_contact_form_rejects_invalid_email_without_saving(self):
        response = self.client.post(reverse('website:contact_us'), {
            'name': 'Contact Test',
            'email': 'not-an-email',
            'subject': 'Booking question',
            'message': 'I have a question about a service booking.',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertContains(response, 'Enter a valid email address.')

    def test_homepage_rating_and_reviews_come_from_customer_feedback(self):
        user = get_user_model().objects.create_user(
            email='homepage-feedback@example.com',
            full_name='Homepage Feedback',
            mobile='9000000010',
            password='TestPassword!482',
        )
        service = Service.objects.get(name='Periodic service', vehicle_type__name='Car')
        booking = Booking.objects.create(
            user=user,
            service=service,
            vehicle_number='TN09AB1234',
            vehicle_model='Homepage Test Vehicle',
            service_date=date.today(),
            time_slot='09:00 - 11:00',
            status=Booking.Status.COMPLETED,
        )
        CustomerFeedback.objects.create(
            booking=booking,
            rating=4,
            comment='Clear estimate and friendly service.',
        )

        response = self.client.get(reverse('website:home'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['average_rating'], 4.0)
        self.assertEqual(response.context['rating_count'], 1)
        self.assertContains(response, 'Clear estimate and friendly service.')
        self.assertContains(response, '4 out of 5 stars')
        self.assertContains(response, 'customer rating <strong class="hero-proof-count">(1)</strong>')

    def test_booking_form_has_vehicle_types_and_services(self):
        form = BookingForm()

        self.assertEqual(
            set(form.fields['vehicle_type'].queryset.values_list('name', flat=True)),
            {'Car', 'Bike', 'Truck', 'Auto Rickshaw'},
        )
        self.assertEqual(form.fields['service'].queryset.count(), 30)
        self.assertTrue(form.fields['city'].required)
        self.assertIn(('Mumbai', 'Mumbai'), form.fields['city'].choices)
        self.assertEqual(VehicleType.objects.count(), 4)
        self.assertEqual(Service.objects.filter(is_active=True).count(), 30)

    def test_services_page_renders_vehicle_category_cards(self):
        response = self.client.get(reverse('website:services'))

        self.assertEqual(response.status_code, 200)
        for vehicle_name, anchor in (
            ('Car', 'car-services'),
            ('Bike', 'bike-services'),
            ('Truck', 'truck-services'),
            ('Auto Rickshaw', 'auto-services'),
        ):
            self.assertContains(response, f'href="#{anchor}"')
            self.assertContains(response, vehicle_name)
        self.assertContains(response, 'vehicle-category-card')

    def test_booking_page_renders_catalog_choices(self):
        user = get_user_model()(
            email='booking-catalog@example.com',
            full_name='Booking Catalog Test',
            mobile='9000000003',
        )
        user.set_password('TestPassword!482')
        user.save()
        self.client.force_login(user)

        response = self.client.get(reverse('website:booking'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '>Car</option>')
        self.assertContains(response, '>Auto Rickshaw</option>')
        self.assertContains(response, '>Car - Periodic service</option>')
        self.assertContains(response, 'booking-layout')
        self.assertContains(response, 'booking-summary-card')
        self.assertContains(response, 'Choose a date and time')
        self.assertContains(response, 'Confirm booking')


class ServiceAssistantTests(TestCase):
    def setUp(self):
        self.vehicle_type = VehicleType.objects.create(name='Chat Test Vehicle')
        self.service = Service.objects.create(
            vehicle_type=self.vehicle_type,
            name='Chat Test Service',
            description='A test service for the assistant.',
            starting_price='1250.00',
        )

    def test_assistant_answers_catalogue_price_questions(self):
        response = self.client.post(
            reverse('website:service_assistant'),
            data=json.dumps({'message': 'What is the price for Chat Test Service?'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('Chat Test Service', response.json()['reply'])
        self.assertIn('₹1,250', response.json()['reply'])
        self.assertEqual(
            response.json()['link']['url'],
            reverse('website:services'),
        )

    def test_assistant_explains_pickup_and_drop_process(self):
        response = self.client.post(
            reverse('website:service_assistant'),
            data=json.dumps({'message': 'How does the vehicle pickup process work?'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        reply = response.json()['reply']
        self.assertIn('choose a date and time slot', reply)
        self.assertIn('pickup address', reply)
        self.assertIn('supported service area', reply)
        self.assertEqual(
            response.json()['link']['url'],
            reverse('website:booking'),
        )

    def test_assistant_recognizes_pick_up_with_spaces(self):
        response = self.client.post(
            reverse('website:service_assistant'),
            data=json.dumps({'message': 'Can you pick up my vehicle?'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('pickup address', response.json()['reply'])

    def test_assistant_answers_whether_pickup_is_free(self):
        response = self.client.post(
            reverse('website:service_assistant'),
            data=json.dumps({'message': 'free pickup or not?'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('Yes.', response.json()['reply'])
        self.assertIn('free', response.json()['reply'])
        self.assertIn('supported service area', response.json()['reply'])

    def test_assistant_rejects_empty_messages(self):
        response = self.client.post(
            reverse('website:service_assistant'),
            data=json.dumps({'message': '  '}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.json())

    def test_assistant_only_accepts_post_requests(self):
        response = self.client.get(reverse('website:service_assistant'))

        self.assertEqual(response.status_code, 405)


class BookingPaymentTests(TestCase):
    def setUp(self):
        self.user = get_user_model()(
            email='booking-payment@example.com',
            full_name='Booking Payment Test',
            mobile='9000000006',
        )
        self.user.set_password('TestPassword!482')
        self.user.save()
        service = Service.objects.get(name='Periodic service', vehicle_type__name='Car')
        self.booking = Booking.objects.create(
            user=self.user,
            service=service,
            vehicle_number='TN09AB1234',
            vehicle_model='Payment Test Vehicle',
            service_date=date.today() + timedelta(days=1),
            time_slot='09:00 - 11:00',
        )

    def test_staff_can_record_cash_or_upi_after_service_completion(self):
        form = BookingAdminForm(
            data={
                'status': Booking.Status.COMPLETED,
                'payment_status': Booking.PaymentStatus.PAID,
                'final_amount': '1850.00',
                'payment_method': Booking.PaymentMethod.UPI,
            },
            instance=self.booking,
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_staff_cannot_record_payment_before_service_completion(self):
        form = BookingAdminForm(
            data={
                'status': Booking.Status.IN_PROGRESS,
                'payment_status': Booking.PaymentStatus.PAID,
                'final_amount': '1850.00',
                'payment_method': Booking.PaymentMethod.CASH,
            },
            instance=self.booking,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('payment_status', form.errors)

    def test_completed_booking_shows_manual_payment_instructions_to_customer(self):
        self.booking.status = Booking.Status.COMPLETED
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.user)

        response = self.client.get(reverse('website:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Payment due')
        self.assertContains(response, 'Pay by cash or UPI at the service center.')

    def test_uncompleted_booking_does_not_show_payment_due(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('website:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Payment due')


class CustomerFeedbackTests(TestCase):
    def setUp(self):
        self.user = get_user_model()(
            email='customer-feedback@example.com',
            full_name='Customer Feedback Test',
            mobile='9000000007',
        )
        self.user.set_password('TestPassword!482')
        self.user.save()
        service = Service.objects.get(name='Periodic service', vehicle_type__name='Car')
        self.booking = Booking.objects.create(
            user=self.user,
            service=service,
            vehicle_number='TN09AB1234',
            vehicle_model='Feedback Test Vehicle',
            service_date=date.today(),
            time_slot='09:00 - 11:00',
            status=Booking.Status.COMPLETED,
        )
        self.client.force_login(self.user)
        self.url = reverse('website:submit_feedback', args=[self.booking.pk])

    def test_customer_can_submit_rating_and_optional_comment_after_completion(self):
        response = self.client.post(self.url, {'rating': '5', 'comment': 'Great service!'})

        self.assertRedirects(response, reverse('website:dashboard'))
        feedback = CustomerFeedback.objects.get(booking=self.booking)
        self.assertEqual(feedback.rating, 5)
        self.assertEqual(feedback.comment, 'Great service!')

    def test_customer_can_submit_rating_without_comment(self):
        response = self.client.post(self.url, {'rating': '4', 'comment': ''})

        self.assertRedirects(response, reverse('website:dashboard'))
        self.assertEqual(CustomerFeedback.objects.get(booking=self.booking).rating, 4)

    def test_feedback_is_only_available_after_service_completion(self):
        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save(update_fields=['status'])

        self.client.post(self.url, {'rating': '5'})

        self.assertFalse(CustomerFeedback.objects.filter(booking=self.booking).exists())

    def test_customer_cannot_submit_feedback_for_another_customers_booking(self):
        other_user = get_user_model().objects.create_user(
            email='other-feedback@example.com',
            full_name='Other Customer',
            mobile='9000000008',
            password='TestPassword!482',
        )
        self.client.force_login(other_user)

        response = self.client.post(self.url, {'rating': '5'})

        self.assertEqual(response.status_code, 404)
        self.assertFalse(CustomerFeedback.objects.filter(booking=self.booking).exists())

    def test_customer_can_only_submit_feedback_once_per_booking(self):
        self.client.post(self.url, {'rating': '5'})
        response = self.client.post(self.url, {'rating': '1', 'comment': 'Changed'})

        self.assertRedirects(response, reverse('website:dashboard'))
        feedback = CustomerFeedback.objects.get(booking=self.booking)
        self.assertEqual(feedback.rating, 5)
        self.assertEqual(feedback.comment, '')

    def test_dashboard_shows_feedback_form_only_for_completed_bookings(self):
        response = self.client.get(reverse('website:dashboard'))

        self.assertContains(response, 'Rate your service')
        self.assertContains(response, 'Submit rating')

        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save(update_fields=['status'])
        response = self.client.get(reverse('website:dashboard'))
        self.assertNotContains(response, 'Rate your service')


class WarrantyClaimTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email='warranty-claim@example.com',
            full_name='Warranty Claim Test',
            mobile='9000000009',
            password='TestPassword!482',
        )
        service = Service.objects.get(name='Periodic service', vehicle_type__name='Car')
        self.booking = Booking.objects.create(
            user=self.user,
            service=service,
            vehicle_number='TN09AB1234',
            vehicle_model='Warranty Test Vehicle',
            city=City.CHENNAI,
            service_date=date.today() - timedelta(days=1),
            time_slot='09:00 - 11:00',
            status=Booking.Status.COMPLETED,
            completed_at=timezone.now() - timedelta(days=2),
        )
        self.client.force_login(self.user)
        self.url = reverse('website:warranty_claim', args=[self.booking.pk])

    def test_completed_service_has_claim_action_within_30_days(self):
        response = self.client.get(reverse('website:dashboard'))

        self.assertContains(response, 'Claim warranty')
        self.assertContains(response, reverse('website:warranty_claim', args=[self.booking.pk]))

    def test_customer_can_submit_a_warranty_claim(self):
        response = self.client.post(self.url, {'description': 'The engine makes an unusual noise.'})

        self.assertRedirects(response, self.url)
        claim = WarrantyClaim.objects.get(booking=self.booking)
        self.assertEqual(claim.description, 'The engine makes an unusual noise.')
        self.assertEqual(claim.status, WarrantyClaim.Status.PENDING)

    def test_customer_sees_claim_status_after_submission(self):
        WarrantyClaim.objects.create(
            booking=self.booking,
            description='The engine makes an unusual noise.',
            status=WarrantyClaim.Status.IN_REVIEW,
        )

        response = self.client.get(self.url)

        self.assertContains(response, 'In review')
        self.assertContains(response, 'The engine makes an unusual noise.')
        self.assertNotContains(response, 'Submit warranty claim')

    def test_customer_sees_resolved_claim_and_staff_response(self):
        WarrantyClaim.objects.create(
            booking=self.booking,
            description='The engine makes an unusual noise.',
            status=WarrantyClaim.Status.RESOLVED,
            staff_response='The covered repair is complete.',
        )

        response = self.client.get(self.url)

        self.assertContains(response, 'Resolved')
        self.assertContains(response, 'The covered repair is complete.')

    def test_claim_window_expires_30_days_after_completion(self):
        self.booking.completed_at = timezone.now() - timedelta(days=31)
        self.booking.save(update_fields=['completed_at'])

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse('website:dashboard'))
        self.assertFalse(WarrantyClaim.objects.filter(booking=self.booking).exists())

    def test_claim_window_does_not_open_before_completion_time(self):
        self.booking.completed_at = timezone.now() + timedelta(days=1)
        self.booking.save(update_fields=['completed_at'])

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse('website:dashboard'))

    def test_claim_is_not_available_before_completion_or_without_completion_date(self):
        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save(update_fields=['status'])

        response = self.client.post(self.url, {'description': 'The engine makes an unusual noise.'})

        self.assertRedirects(response, reverse('website:dashboard'))
        self.assertFalse(WarrantyClaim.objects.filter(booking=self.booking).exists())

        self.booking.status = Booking.Status.COMPLETED
        self.booking.completed_at = None
        self.booking.save(update_fields=['status', 'completed_at'])
        response = self.client.get(self.url)

        self.assertRedirects(response, reverse('website:dashboard'))

    def test_customer_cannot_claim_for_another_customers_booking(self):
        other_user = get_user_model().objects.create_user(
            email='other-warranty@example.com',
            full_name='Other Warranty Customer',
            mobile='9000000010',
            password='TestPassword!482',
        )
        self.client.force_login(other_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_claim_description_must_be_meaningful(self):
        response = self.client.post(self.url, {'description': 'issue'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'at least 10 characters')
        self.assertFalse(WarrantyClaim.objects.filter(booking=self.booking).exists())

    def test_staff_completion_transition_records_the_warranty_start(self):
        self.booking.status = Booking.Status.CONFIRMED
        self.booking.completed_at = None
        self.booking.save(update_fields=['status', 'completed_at'])
        self.booking.status = Booking.Status.COMPLETED
        booking_admin = BookingAdmin(Booking, admin.site)

        booking_admin.save_model(RequestFactory().post('/admin/'), self.booking, None, True)

        self.booking.refresh_from_db()
        self.assertIsNotNone(self.booking.completed_at)
        first_completion = self.booking.completed_at

        booking_admin.save_model(RequestFactory().post('/admin/'), self.booking, None, True)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.completed_at, first_completion)

        self.booking.status = Booking.Status.IN_PROGRESS
        booking_admin.save_model(RequestFactory().post('/admin/'), self.booking, None, True)
        self.booking.refresh_from_db()
        self.assertIsNone(self.booking.completed_at)


class AdminLoginTemplateTests(TestCase):
    def test_customer_login_does_not_show_admin_authorization_warning(self):
        user = get_user_model()(
            email='customer-admin-login@example.com',
            full_name='Customer Account',
            mobile='9000000005',
        )
        user.set_password('TestPassword!482')
        user.save()
        self.client.force_login(user)

        response = self.client.get(reverse('admin:login'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="login-form"')
        self.assertNotContains(response, 'You are authenticated as')
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class BookingLoginRedirectTests(TestCase):
    def test_anonymous_booking_redirect_opens_login_modal(self):
        response = self.client.get(reverse('website:booking'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/accounts/login/?next=/booking/')

        login_redirect = self.client.get(response['Location'])

        self.assertEqual(login_redirect.status_code, 302)
        self.assertEqual(
            login_redirect['Location'],
            '/?login=1&next=%2Fbooking%2F',
        )
        home = self.client.get(login_redirect['Location'])
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, 'id="loginModal"')

    def test_login_redirect_discards_external_next_url(self):
        response = self.client.get(
            reverse('accounts:login'),
            {'next': 'https://example.invalid/'},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/?login=1')


class BookingSubmissionTests(TestCase):
    def test_booking_prefills_separate_city_field_from_profile(self):
        user = get_user_model()(
            email='booking-city@example.com',
            full_name='Booking City Test',
            mobile='9000000012',
            city=City.MUMBAI,
        )
        user.set_password('TestPassword!482')
        user.save()
        self.client.force_login(user)

        response = self.client.get(reverse('website:booking'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form']['city'].value(), City.MUMBAI)
        self.assertIsNone(response.context['form']['pickup_address'].value())
        self.assertContains(response, '<label class="form-label" for="id_city">City</label>')
        self.assertContains(response, '<option value="Mumbai" selected>Mumbai</option>')

    def test_booking_saves_city_separately_from_pickup_address(self):
        user = get_user_model()(
            email='booking-city-no-pickup@example.com',
            full_name='Booking City Test',
            mobile='9000000013',
            city=City.MUMBAI,
        )
        user.set_password('TestPassword!482')
        user.save()
        self.client.force_login(user)
        vehicle_type = VehicleType.objects.get(name='Car')
        service = Service.objects.get(vehicle_type=vehicle_type, name='Periodic service')

        response = self.client.post(reverse('website:booking'), {
            'vehicle_type': vehicle_type.pk,
            'service': service.pk,
            'vehicle_number': 'TN09AB1234',
            'vehicle_model': 'Test vehicle',
            'service_date': (date.today() + timedelta(days=1)).isoformat(),
            'time_slot': '09:00 - 11:00',
            'city': City.MUMBAI,
        })

        self.assertRedirects(response, reverse('website:booking'))
        booking = Booking.objects.get(user=user, service=service)
        self.assertFalse(booking.pickup_required)
        self.assertEqual(booking.pickup_address, '')
        self.assertEqual(booking.city, City.MUMBAI)

    def test_valid_booking_is_saved_and_redirected(self):
        user = get_user_model()(
            email='booking-submit@example.com',
            full_name='Booking Submit Test',
            mobile='9000000004',
        )
        user.set_password('TestPassword!482')
        user.save()
        self.client.force_login(user)

        vehicle_type = VehicleType.objects.get(name='Car')
        service = Service.objects.get(vehicle_type=vehicle_type, name='Periodic service')
        response = self.client.post(reverse('website:booking'), {
            'vehicle_type': vehicle_type.pk,
            'service': service.pk,
            'vehicle_number': 'TN09AB1234',
            'vehicle_model': 'Test vehicle',
            'service_date': (date.today() + timedelta(days=1)).isoformat(),
            'time_slot': '09:00 - 11:00',
            'city': City.MUMBAI,
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.redirect_chain), 1)
        self.assertEqual(Booking.objects.filter(user=user, service=service).count(), 1)
        self.assertEqual(Booking.objects.get(user=user, service=service).city, City.MUMBAI)
        self.assertContains(response, 'Booking received for Periodic service')
