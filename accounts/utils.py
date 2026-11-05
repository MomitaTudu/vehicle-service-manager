from django.conf import settings
from django.core.mail import send_mail


def send_otp_email(user, code):
    send_mail(
        subject='Your Service Manager password reset code',
        message=f'Hi {user.full_name},\n\nYour password reset code is {code}.\n'
                f'It is valid for 10 minutes. If you did not request this, ignore this email.',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )


def send_otp_sms(mobile, code):
    text = f'Your Service Manager reset code is {code}. Valid for 10 minutes.'
    if settings.DEBUG:
        print(f'[SMS to {mobile}] {text}')      # development: shows in the terminal
        return
    # Production: call your SMS provider here (MSG91, Twilio, Fast2SMS...).
    # Example with requests: requests.post(PROVIDER_URL, data={...})
