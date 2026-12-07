
from rest_framework.permissions import BasePermission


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
