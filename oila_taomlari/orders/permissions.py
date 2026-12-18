from rest_framework.permissions import SAFE_METHODS, BasePermission


def role_of(user):
    """Foydalanuvchi biznes rolini qaytaradi: admin / kitchen / courier / customer."""
    if user.is_superuser or user.is_staff:
        return 'admin'
    try:
        return user.profile.role
    except Exception:
        return 'customer'


class IsStaffRole(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and role_of(request.user) in self.allowed_roles)


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or (
            request.user.is_authenticated and role_of(request.user) == 'admin')
