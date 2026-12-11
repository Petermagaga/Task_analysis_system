
from rest_framework.exceptions import AuthenticationFailed

from rest_framework_simplejwt.authentication import JWTAuthentication


class VersionedJWTAuthentication(JWTAuthentication):
    """
    JWT authentication with database-backed account version checks.

    Old access tokens are rejected after sensitive account changes.
    """

    def get_user(self, validated_token):
        user = super().get_user(validated_token)

        token_version = validated_token.get("auth_version")

        if (
            token_version is None
            or token_version != user.auth_version
        ):
            raise AuthenticationFailed(
                "Your session is no longer valid. Please sign in again."
            )

        # Verify the current company state on every request.
        if not user.is_superuser:
            if not user.company_id or not user.company.is_active:
                raise AuthenticationFailed(
                    "Your company's account is unavailable."
                )

        return user
