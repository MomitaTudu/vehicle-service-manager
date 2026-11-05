from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from .cities import City
from .forms import ProfileForm, RegisterForm


class SuperuserCreationTests(TestCase):
    def test_create_superuser_only_requires_email_and_password(self):
        user = get_user_model().objects.create_superuser(
            email='admin@example.com',
            password='TestAdminPassword!482',
        )

        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.check_password('TestAdminPassword!482'))
        self.assertEqual(user.full_name, '')
        self.assertIsNone(user.mobile)
        self.assertEqual(get_user_model().REQUIRED_FIELDS, [])

    def test_customer_registration_still_requires_name_and_mobile(self):
        self.assertTrue(RegisterForm().fields['full_name'].required)
        self.assertTrue(RegisterForm().fields['mobile'].required)

    def test_profile_still_requires_name_and_mobile(self):
        self.assertTrue(ProfileForm().fields['full_name'].required)
        self.assertTrue(ProfileForm().fields['mobile'].required)
        self.assertFalse(ProfileForm().fields['city'].required)
        self.assertIn(('Mumbai', 'Mumbai'), ProfileForm().fields['city'].choices)


class SeparateAdminSessionTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            email='separate-admin@example.com',
            password='TestAdminPassword!482',
        )
        self.customer = get_user_model().objects.create_user(
            email='separate-customer@example.com',
            full_name='Separate Customer',
            mobile='9000000009',
            password='TestCustomerPassword!482',
        )

    def test_admin_login_does_not_log_customer_site_in(self):
        response = self.client.post(reverse('admin:login'), {
            'username': self.admin.email,
            'password': 'TestAdminPassword!482',
        })

        self.assertEqual(response.status_code, 302)
        self.assertIn('admin_sessionid', response.cookies)
        self.assertNotIn('sessionid', response.cookies)

        home = self.client.get(reverse('website:home'))
        self.assertFalse(home.context['user'].is_authenticated)

        admin_home = self.client.get(reverse('admin:index'))
        self.assertEqual(admin_home.status_code, 200)
        self.assertTrue(admin_home.wsgi_request.user.is_authenticated)

    def test_customer_login_does_not_log_admin_session_out(self):
        self.client.post(reverse('admin:login'), {
            'username': self.admin.email,
            'password': 'TestAdminPassword!482',
        })

        response = self.client.post(reverse('accounts:login'), {
            'identifier': self.customer.email,
            'password': 'TestCustomerPassword!482',
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertIn('sessionid', response.cookies)

        home = self.client.get(reverse('website:home'))
        self.assertTrue(home.context['user'].is_authenticated)
        self.assertEqual(home.context['user'], self.customer)

        admin_home = self.client.get(reverse('admin:index'))
        self.assertEqual(admin_home.status_code, 200)
        self.assertEqual(admin_home.wsgi_request.user, self.admin)

    def test_staff_cannot_sign_in_through_customer_login(self):
        response = self.client.post(reverse('accounts:login'), {
            'identifier': self.admin.email,
            'password': 'TestAdminPassword!482',
        })

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['success'])
        self.assertNotIn('sessionid', response.cookies)


class ProfileCityTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email='profile-city@example.com',
            full_name='Profile City',
            mobile='9000000010',
            password='TestCustomerPassword!482',
        )
        self.client.force_login(self.user)
        self.url = reverse('accounts:profile')

    def test_profile_shows_indian_city_dropdown(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<label class="form-label" for="id_city">City</label>')
        self.assertContains(response, '<option value="" selected>Select your city</option>')
        self.assertContains(response, '<option value="Chennai">Chennai</option>')
        self.assertContains(response, '<option value="Mumbai">Mumbai</option>')

    def test_profile_saves_selected_city(self):
        response = self.client.post(self.url, {
            'full_name': self.user.full_name,
            'mobile': self.user.mobile,
            'city': City.BENGALURU,
        })

        self.assertRedirects(response, self.url)
        self.user.refresh_from_db()
        self.assertEqual(self.user.city, City.BENGALURU)

    def test_profile_rejects_city_outside_dropdown_choices(self):
        response = self.client.post(self.url, {
            'full_name': self.user.full_name,
            'mobile': self.user.mobile,
            'city': 'Atlantis',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Select a valid choice')
        self.user.refresh_from_db()
        self.assertEqual(self.user.city, '')
