from .models import UserActionLog


class UserActionLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        try:
            UserActionLog.objects.create(
                user=request.user if getattr(request, 'user', None) and request.user.is_authenticated else None,
                path=request.path,
                method=request.method,
                ip_address=(request.META.get('REMOTE_ADDR') or request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0] or None),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )
        except Exception:
            pass
        return response
