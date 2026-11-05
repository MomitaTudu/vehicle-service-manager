# from django.shortcuts import render
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST
from .forms import RegisterForm, LoginForm, ProfileForm

from .models import PasswordResetOTP
from .utils import send_otp_email, send_otp_sms

# Create your views here.
def _errors(form):
    return {field: [str(e) for e in errs] for field, errs in form.errors.items()}


@require_POST
def register_view(request):
    form = RegisterForm(request.POST)
    if form.is_valid():
        form.save()                                  # NOT logged in; they must log in
        return JsonResponse({
            'success': True,
            'email': form.cleaned_data['email'],
            'message': 'Registration successful! Please log in to continue.',
        })
    return JsonResponse({'success': False, 'errors': _errors(form)}, status=400)


@require_http_methods(['GET', 'POST'])
def login_view(request):
    if request.method == 'GET':
        next_url = request.GET.get('next', '')
        if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            next_url = ''
        params = {'login': '1'}
        if next_url:
            params['next'] = next_url
        return redirect(f"{reverse('website:home')}?{urlencode(params)}")

    form = LoginForm(request.POST, request=request)
    if form.is_valid():
        if form.user.is_staff:
            return JsonResponse({
                'success': False,
                'errors': {
                    '__all__': ['Staff accounts must sign in through the admin login.'],
                },
            }, status=400)
        login(request, form.user)
        nxt = request.POST.get('next', '')
        if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
            nxt = ''
        return JsonResponse({'success': True, 'redirect': nxt})
    return JsonResponse({'success': False, 'errors': _errors(form)}, status=400)


@require_POST
def logout_view(request):
    logout(request)
    return redirect('website:home')


@login_required
def profile_view(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated.')
        return redirect('accounts:profile')
    return render(request, 'accounts/profile.html', {'form': form})

User = get_user_model()
OTP_MINUTES = 10
MAX_ATTEMPTS = 5
RESEND_SECONDS = 60


def _find_user(identifier):
    identifier = (identifier or '').strip()
    if not identifier:
        return None
    return User.objects.filter(Q(email__iexact=identifier) | Q(mobile=identifier), is_active=True).first()


@require_POST
def forgot_send_otp(request):
    identifier = request.POST.get('identifier', '').strip()
    if not identifier:
        return JsonResponse({'success': False,
                             'errors': {'identifier': ['Enter your email or mobile number.']}}, status=400)

    user = _find_user(identifier)
    if user:
        last = user.reset_otps.order_by('-created_at').first()
        too_soon = last and (timezone.now() - last.created_at).total_seconds() < RESEND_SECONDS
        if not too_soon:
            user.reset_otps.filter(is_used=False).update(is_used=True)   # old codes stop working
            code = f'{secrets.randbelow(10**6):06d}'
            PasswordResetOTP.objects.create(user=user, code_hash=make_password(code))
            send_otp_email(user, code)
            send_otp_sms(user.mobile, code)

    # same answer whether or not the account exists
    return JsonResponse({
        'success': True,
        'message': 'If an account exists, a 6-digit code has been sent to its registered email and mobile.',
    })


@require_POST
def forgot_reset(request):
    identifier = request.POST.get('identifier', '')
    code = request.POST.get('otp', '').strip()
    p1 = request.POST.get('password', '')
    p2 = request.POST.get('confirm_password', '')

    errors = {}
    if not code:
        errors['otp'] = ['Enter the 6-digit code.']
    if not p1:
        errors['password'] = ['Enter a new password.']
    elif p1 != p2:
        errors['confirm_password'] = ['Passwords do not match.']
    if errors:
        return JsonResponse({'success': False, 'errors': errors}, status=400)

    bad_code = JsonResponse({'success': False, 'errors': {'otp': ['Invalid or expired code.']}}, status=400)

    user = _find_user(identifier)
    if not user:
        return bad_code
    otp = user.reset_otps.filter(is_used=False).order_by('-created_at').first()
    if not otp:
        return bad_code
    expired = timezone.now() - otp.created_at > timedelta(minutes=OTP_MINUTES)
    if expired or otp.attempts >= MAX_ATTEMPTS:
        otp.is_used = True
        otp.save(update_fields=['is_used'])
        return bad_code

    otp.attempts += 1
    otp.save(update_fields=['attempts'])
    if not check_password(code, otp.code_hash):
        return bad_code

    try:
        validate_password(p1, user)
    except ValidationError as e:
        return JsonResponse({'success': False, 'errors': {'password': list(e.messages)}}, status=400)

    user.set_password(p1)
    user.save(update_fields=['password'])
    otp.is_used = True
    otp.save(update_fields=['is_used'])
    return JsonResponse({'success': True, 'message': 'Password changed successfully. Please log in.'})
