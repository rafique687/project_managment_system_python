from django.utils.deprecation import MiddlewareMixin

from .services import mark_overdue_tasks


class OverdueTaskMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if request.path.startswith("/api/"):
            mark_overdue_tasks()
