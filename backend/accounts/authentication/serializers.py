
from django.contrib.auth import get_user_model

from rest_framework.exceptions import AuthenticationFailed

from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken


User = get_user_model()


class WorkforceTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Universal login serializer.

    Supports platform superusers and all company user roles.
    Uses username and password.
    """

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        # Every token pair carries the current account version.
        token["auth_version"] = user.auth_version

        return token

    def validate(self, attrs):
        data = super().validate(attrs)

        user = self.user

        # Platform superusers do not need company membership.
        # Ordinary users must belong to an active company.
        if not user.is_superuser:
            if not user.company_id or not user.company.is_active:
                raise AuthenticationFailed(
                    "Your company account is unavailable."
                )

        data["must_change_password"] = user.must_change_password

        data["user"] = {
            "id": user.pk,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "role": (
                "PLATFORM_SUPERUSER"
                if user.is_superuser
                else user.role
            ),
            "is_superuser": user.is_superuser,
            "company_id": (
                str(user.company_id)
                if user.company_id
                else None
            ),
            "department_id": (
                str(user.department_id)
                if user.department_id
                else None
            ),
        }

        return data


class WorkforceTokenRefreshSerializer(TokenRefreshSerializer):
    """
    Refresh serializer that checks account existence,
    activation and authentication version.
    """

    def validate(self, attrs):
        try:
            refresh = RefreshToken(attrs["refresh"])

            user_id = refresh.get(api_settings.USER_ID_CLAIM)

            if user_id is None:
                raise InvalidToken("Token does not identify an account.")

            user = User._default_manager.select_related(
                "company"
            ).get(
                **{api_settings.USER_ID_FIELD: user_id}
            )

        except (TokenError, User.DoesNotExist) as exc:
            raise InvalidToken(
                "This refresh session is invalid or expired."
            ) from exc

        token_version = refresh.get("auth_version")

        if (
            token_version is None
            or token_version != user.auth_version
        ):
            raise InvalidToken(
                "This session has expired. Please sign in again."
            )

        if not user.is_active:
            raise InvalidToken("This account is inactive.")

        if (
            not user.is_superuser
            and (
                not user.company_id
                or not user.company.is_active
            )
        ):
            raise InvalidToken("This company's account is inactive.")

        return super().validate(attrs)
