from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('forgot/send/', views.forgot_send_otp, name='forgot_send'),
    path('forgot/reset/', views.forgot_reset, name='forgot_reset'),
]
