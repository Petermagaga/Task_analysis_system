from django.shortcuts import render
from django.contrib.auth import get_user_model

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError

from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import ListCreateAPIView

from accounts.permissions import IsActivePlatformSuperuser,CanUseWorkforceFeatures

from .serializers import (
    CompanyProvisioningSerializer,
    CompanyProvisioningResponseSerializer,
    InitialAdminResponseSerializer,
    ExistingCompanyAdminProvisioningSerializer
)
from .services import ( provision_company,
                       provision_company_admin)
from .models import Department,Company
from .permissions import (
    IsActiveCompanyUser,CanReadDepartmentsAndAdminWrite,
)

from .serializers import DepartmentSerializer

User = get_user_model()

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

class PlatformCompanyAdminProvisioningAPIView(APIView):
    """
    Creates a Company ADMIN for an existing company.

    Restricted to active Django platform superusers.
    """

    permission_classes = [
        IsAuthenticated,
        IsActivePlatformSuperuser,
    ]

    def post(self, request):
        serializer = ExistingCompanyAdminProvisioningSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        try:
            company = Company.objects.get(
                pk=validated_data["company_id"]
            )

            administrator = provision_company_admin(
                company=company,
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
            raise ProvisioningConflict() from exc

        return Response(
            {
                "message": (
                    "Company administrator created successfully."
                ),
                "admin": InitialAdminResponseSerializer(
                    administrator
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )

class PlatformCompanyAdminProvisioningAPIView(APIView):
    """
    Creates a Company ADMIN for an existing company.

    Restricted to active Django platform superusers.
    """

    permission_classes = [
        IsAuthenticated,
        IsActivePlatformSuperuser,
    ]

    def post(self, request):
        serializer = ExistingCompanyAdminProvisioningSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        try:
            company = Company.objects.get(
                pk=validated_data["company_id"]
            )

            administrator = provision_company_admin(
                company=company,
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
            raise ProvisioningConflict() from exc

        return Response(
            {
                "message": (
                    "Company administrator created successfully."
                ),
                "admin": InitialAdminResponseSerializer(
                    administrator
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )

class CompanyDepartmentListCreateAPIView(ListCreateAPIView):
    """
    Lists departments within the authenticated user's company.

    Company ADMIN:
        Can list every active department and create departments.

    Other company users:
        Can only see their own active department.
    """

    serializer_class = DepartmentSerializer

    permission_classes = [
        IsAuthenticated,
        IsActiveCompanyUser,
        CanUseWorkforceFeatures,
        CanReadDepartmentsAndAdminWrite,
    ]

    def get_queryset(self):
        user = self.request.user

        queryset = Department.objects.filter(
            company_id=user.company_id,
            is_active=True,
        )

        if user.role == User.Role.ADMIN:
            return queryset

        if not user.department_id:
            return queryset.none()

        return queryset.filter(
            pk=user.department_id,
        )

    def perform_create(self, serializer):
        serializer.save(
            company=self.request.user.company,
        )
