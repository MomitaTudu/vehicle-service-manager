import re
from datetime import date

from django import forms

from accounts.cities import City
from .models import Booking, ContactMessage, CustomerFeedback, Service, VehicleType, WarrantyClaim

RATING_CHOICES = (
    (5, '5 stars - Excellent'),
    (4, '4 stars - Very good'),
    (3, '3 stars - Good'),
    (2, '2 stars - Fair'),
    (1, '1 star - Poor'),
)

TIME_SLOTS = [
    ('', 'Select a time slot'),
    ('09:00 - 11:00', '9:00 AM - 11:00 AM'),
    ('11:00 - 13:00', '11:00 AM - 1:00 PM'),
    ('14:00 - 16:00', '2:00 PM - 4:00 PM'),
    ('16:00 - 18:00', '4:00 PM - 6:00 PM'),
]


class BookingForm(forms.ModelForm):
    # helper field: used to filter services, not saved in the Booking table
    vehicle_type = forms.ModelChoiceField(
        queryset=VehicleType.objects.all(),
        empty_label='Select vehicle type',
    )
    time_slot = forms.ChoiceField(choices=TIME_SLOTS)
    city = forms.ChoiceField(
        choices=[('', 'Select your city'), *City.choices],
        required=True,
    )

    class Meta:
        model = Booking
        fields = ['vehicle_type', 'service', 'vehicle_number', 'vehicle_model', 'city',
                  'service_date', 'time_slot', 'pickup_required',
                  'pickup_address', 'notes']
        widgets = {
            'service_date': forms.DateInput(attrs={'type': 'date'}),
            'pickup_address': forms.Textarea(attrs={'rows': 2}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['service'].queryset = Service.objects.filter(is_active=True)
        self.fields['service'].empty_label = 'Select a service'
        self.fields['service_date'].widget.attrs['min'] = date.today().isoformat()

        # Bootstrap classes
        for name, field in self.fields.items():
            if name == 'pickup_required':
                field.widget.attrs['class'] = 'form-check-input'
            elif isinstance(field, (forms.ModelChoiceField, forms.ChoiceField)):
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'

        self.fields['vehicle_number'].widget.attrs['placeholder'] = 'TN09AB1234'
        self.fields['vehicle_model'].widget.attrs['placeholder'] = 'e.g. Maruti Swift, Hero Splendor'

    def clean_vehicle_number(self):
        number = re.sub(r'[\s-]', '', self.cleaned_data['vehicle_number']).upper()
        if not re.match(r'^[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{4}$', number):
            raise forms.ValidationError('Enter a valid vehicle number, for example TN09AB1234.')
        return number

    def clean_service_date(self):
        d = self.cleaned_data['service_date']
        if d < date.today():
            raise forms.ValidationError('Please choose today or a future date.')
        return d

    def clean(self):
        cleaned = super().clean()
        vtype, service = cleaned.get('vehicle_type'), cleaned.get('service')
        if vtype and service and service.vehicle_type_id != vtype.id:
            self.add_error('service', 'This service is not available for the selected vehicle type.')
        if cleaned.get('pickup_required'):
            if not (cleaned.get('pickup_address') or '').strip():
                self.add_error('pickup_address', 'Enter the pickup address.')
        return cleaned


class CustomerFeedbackForm(forms.ModelForm):
    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect,
    )

    class Meta:
        model = CustomerFeedback
        fields = ('rating', 'comment')
        widgets = {
            'comment': forms.Textarea(attrs={
                'rows': 2,
                'maxlength': 1000,
                'placeholder': 'Share any feedback (optional)',
            }),
        }


class WarrantyClaimForm(forms.ModelForm):
    class Meta:
        model = WarrantyClaim
        fields = ('description',)
        widgets = {
            'description': forms.Textarea(attrs={
                'rows': 5,
                'maxlength': 2000,
                'class': 'form-control',
                'placeholder': 'Describe the issue and when you first noticed it.',
            }),
        }

    def clean_description(self):
        description = self.cleaned_data['description'].strip()
        if len(description) < 10:
            raise forms.ValidationError('Please describe the issue in at least 10 characters.')
        return description


class ContactMessageForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ('name', 'email', 'subject', 'message')
        widgets = {
            'name': forms.TextInput(attrs={'autocomplete': 'name', 'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email', 'class': 'form-control'}),
            'subject': forms.TextInput(attrs={'maxlength': 150, 'class': 'form-control'}),
            'message': forms.Textarea(attrs={'rows': 5, 'class': 'form-control'}),
        }
