from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password

from .cities import City

User = get_user_model()


class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['full_name'].required = True
        self.fields['mobile'].required = True

    class Meta:
        model = User
        fields = ['full_name', 'email', 'mobile']

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_mobile(self):
        mobile = self.cleaned_data['mobile']
        if User.objects.filter(mobile=mobile).exists():
            raise forms.ValidationError('An account with this mobile number already exists.')
        return mobile

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get('password'), cleaned.get('confirm_password')
        if p1 and p2 and p1 != p2:
            self.add_error('confirm_password', 'Passwords do not match.')
        elif p1:
            try:
                validate_password(p1)       # min length 8, not too common, etc.
            except forms.ValidationError as e:
                self.add_error('password', e)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    identifier = forms.CharField()           # email or mobile
    password = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        cleaned = super().clean()
        identifier, password = cleaned.get('identifier'), cleaned.get('password')
        if identifier and password:
            user = authenticate(self.request, username=identifier, password=password)
            if user is None:
                raise forms.ValidationError('Invalid email/mobile or password.')
            self.user = user
        return cleaned

    def __init__(self, *args, request=None, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['full_name', 'mobile', 'city']     # email is read-only
        widgets = {
            'city': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['full_name'].required = True
        self.fields['mobile'].required = True
        self.fields['city'].choices = [('', 'Select your city'), *City.choices]
