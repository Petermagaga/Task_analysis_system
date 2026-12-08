from django.shortcuts import render

# Create your views here.

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError

from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsActivePlatformSuperuser

from .serializers import (
    CompanyProvisioningSerializer,
    CompanyProvisioningResponseSerializer,
    InitialAdminResponseSerializer,
)
from .services import provision_company


class ProvisioningConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = (
        "A company code, username, or email address already exists."
    )
    default_code = "provisioning_conflict"


class PlatformCompanyProvisioningAPIView(APIView):
    """
    Creates a company and its initial company administrator.

    Restricted to active Django platform superusers.
    """

    permission_classes = [
        IsAuthenticated,
        IsActivePlatformSuperuser,
    ]

    def post(self, request):
        serializer = CompanyProvisioningSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        try:
            company, administrator = provision_company(
                company_data=validated_data["company"],
                initial_admin_data=validated_data["initial_admin"],
                actor=request.user,
            )

        except DjangoValidationError as exc:
            if hasattr(exc, "message_dict"):
                detail = exc.message_dict
            else:
                detail = exc.messages

            raise ValidationError(detail=detail) from exc

        except IntegrityError as exc:
            # Handles a uniqueness conflict caused by concurrent requests.
            # The provisioning service transaction has already rolled back.
            raise ProvisioningConflict() from exc

        return Response(
            {
                "message": (
                    "Company and initial administrator created successfully."
                ),
                "company": CompanyProvisioningResponseSerializer(
                    company
                ).data,
                "initial_admin": InitialAdminResponseSerializer(
                    administrator
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )
