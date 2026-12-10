from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    message = "Forbidden."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "admin"
        )


class IsUserRole(BasePermission):
    message = "Forbidden."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "user"
        )
