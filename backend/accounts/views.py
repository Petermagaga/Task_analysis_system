from django.shortcuts import render


from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError

from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import CanAccessCompanyUserDirectory
from companies.permissions import IsActiveCompanyUser

from .serializers import (
    CompanyUserCreateSerializer,
    CompanyUserReadSerializer,
)
from .services import provision_company_user


User = get_user_model()


class AccountProvisioningConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = (
        "The username, email address or employee number "
        "conflicts with an existing record."
    )
    default_code = "account_provisioning_conflict"


class CompanyUserListCreateAPIView(ListCreateAPIView):
    """
    Company user directory.

    ADMIN:
        Lists all users within their company.

    MANAGER and SUPERVISOR:
        List users within their own department.

    ADMIN:
        Creates employees, supervisors and managers.

    MANAGER:
        Creates employees in their own department.
    """

    permission_classes = [
        IsAuthenticated,
        IsActiveCompanyUser,
        CanAccessCompanyUserDirectory,
    ]

    def get_queryset(self):
        user = self.request.user

        queryset = (
            User.objects
            .filter(
                company_id=user.company_id,
                is_superuser=False,
            )
            .select_related(
                "company",
                "department",
                "created_by",
            )
        )

        if user.role == User.Role.ADMIN:
            return queryset.order_by(
                "first_name",
                "last_name",
                "username",
            )

        if (
            user.role in (
                User.Role.MANAGER,
                User.Role.SUPERVISOR,
            )
            and user.department_id
        ):
            return queryset.filter(
                department_id=user.department_id,
            ).order_by(
                "first_name",
                "last_name",
                "username",
            )

        return queryset.none()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CompanyUserCreateSerializer

        return CompanyUserReadSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            account = provision_company_user(
                actor=request.user,
                user_data=serializer.validated_data,
            )

        except DjangoValidationError as exc:
            if hasattr(exc, "message_dict"):
                detail = exc.message_dict
            else:
                detail = exc.messages

            raise ValidationError(detail=detail) from exc

        except IntegrityError as exc:
            raise AccountProvisioningConflict() from exc

        response_serializer = CompanyUserReadSerializer(
            account,
            context=self.get_serializer_context(),
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )
