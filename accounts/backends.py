from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

User = get_user_model()


class EmailOrMobileBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None
        identifier = username.strip()
        try:
            if '@' in identifier:
                user = User.objects.get(email__iexact=identifier)
            else:
                user = User.objects.get(mobile=identifier)
        except User.DoesNotExist:
            User().set_password(password)   # keeps timing similar, prevents user probing
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
