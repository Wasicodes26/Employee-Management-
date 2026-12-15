from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminRole(BasePermission):
    """Only users whose role is ADMIN can use this."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "ADMIN"


class IsAdminOrReadOnly(BasePermission):
    """Any logged-in user can VIEW. Only ADMIN can add, change or delete."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:   # GET, HEAD, OPTIONS = just looking
            return True
        return request.user.role == "ADMIN"