from rest_framework.permissions import BasePermission, SAFE_METHODS

from accounts.models import UserRole


class IsPanelUser(BasePermission):
    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_active)


class IsAdminOrManager(IsPanelUser):
    def has_permission(self, request, view) -> bool:
        return super().has_permission(request, view) and request.user.role in {
            UserRole.ADMIN,
            UserRole.MANAGER,
        }


class ReadOnlyOrAdminManager(IsPanelUser):
    def has_permission(self, request, view) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in {UserRole.ADMIN, UserRole.MANAGER}
