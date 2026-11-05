from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.utils.deprecation import MiddlewareMixin


class AdminSessionCookieMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if request.path == '/admin' or request.path.startswith('/admin/'):
            admin_cookie = request.COOKIES.get(settings.ADMIN_SESSION_COOKIE_NAME)
            request.COOKIES.pop(settings.SESSION_COOKIE_NAME, None)
            if admin_cookie:
                request.COOKIES[settings.SESSION_COOKIE_NAME] = admin_cookie

    def process_response(self, request, response):
        if request.path == '/admin' or request.path.startswith('/admin/'):
            session_cookie = response.cookies.pop(settings.SESSION_COOKIE_NAME, None)
            if session_cookie is not None:
                response.set_cookie(
                    settings.ADMIN_SESSION_COOKIE_NAME,
                    session_cookie.value,
                    max_age=session_cookie['max-age'] or None,
                    expires=session_cookie['expires'] or None,
                    path=settings.ADMIN_SESSION_COOKIE_PATH,
                    domain=session_cookie['domain'] or None,
                    secure=bool(session_cookie['secure']),
                    httponly=bool(session_cookie['httponly']),
                    samesite=session_cookie['samesite'] or None,
                )
        return response


class StaffCustomerAccessMiddleware(MiddlewareMixin):
    def process_request(self, request):
        is_admin_path = request.path == '/admin' or request.path.startswith('/admin/')
        if not is_admin_path and request.user.is_authenticated and request.user.is_staff:
            request.user = AnonymousUser()
