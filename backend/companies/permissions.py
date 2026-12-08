
from rest_framework.permissions import BasePermission, SAFE_METHODS

from accounts.models import User


class IsActiveCompanyUser(BasePermission):
    """
    Allows active, non-superuser users belonging to an active company.
    """

    message = "An active company account is required."

    def has_permission(self, request, view):
        user = request.user

        if not (
            user
            and user.is_authenticated
            and user.is_active
            and not user.is_superuser
            and user.company_id
        ):
            return False

        return user.company.is_active


class CanReadDepartmentsAndAdminWrite(BasePermission):
    """
    All active company users may read their permitted department records.
    Only company administrators may create departments.
    """

    message = "Only a company administrator can create departments."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and not user.is_superuser
            and user.role == User.Role.ADMIN
        )
