
from rest_framework.permissions import BasePermission
from rest_framework.permissions import SAFE_METHODS
from .models import User

class IsActivePlatformSuperuser(BasePermission):
    """
    Allows access only to active Django platform superusers.

    Company administrators are not platform superusers.
    """

    message = "Only an active platform superuser can perform this action."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_superuser
        )





class CanAccessCompanyUserDirectory(BasePermission):
    """
    Company user directory access.

    ADMIN:
        Read company users and create permitted roles.

    MANAGER:
        Read department users and create employees.

    SUPERVISOR:
        Read department users only.
    """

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

        if request.method in SAFE_METHODS:
            return user.role in (
                User.Role.ADMIN,
                User.Role.MANAGER,
                User.Role.SUPERVISOR,
            )

        return user.role in (
            User.Role.ADMIN,
            User.Role.MANAGER,
        )


class IsActiveCompanyAdmin(BasePermission):
    """
    Allows active company administrators only.
    """

    message = "Only an active company administrator can perform this action."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and not user.is_superuser
            and user.company_id
            and user.role == User.Role.ADMIN
            and user.company.is_active
        )

class CanUseWorkforceFeatures(BasePermission):
    """
    Blocks normal workforce features until a required
    password change has been completed.
    """

    message = (
        "You must change your password before accessing "
        "workforce features."
    )

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        return not user.must_change_password