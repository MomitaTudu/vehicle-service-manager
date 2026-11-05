from django.urls import path
from . import views

app_name = 'website'

urlpatterns = [
    path('', views.home, name='home'),
    path('assistant/', views.service_assistant, name='service_assistant'),
    path("services/", views.services, name="services"),
    path("blog/", views.blog, name="blog"),
    path("about/", views.about_us, name="about_us"),
    path("contact/", views.contact_us, name="contact_us"),
    path("booking/", views.booking, name="booking"),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/cancel/<int:pk>/', views.cancel_booking, name='cancel_booking'),
    path('dashboard/feedback/<int:pk>/', views.submit_feedback, name='submit_feedback'),
    path('dashboard/warranty/<int:pk>/', views.warranty_claim, name='warranty_claim'),
]
