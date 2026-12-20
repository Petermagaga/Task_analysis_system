
from django.contrib.auth import get_user_model
from django.core.exceptions import (
    PermissionDenied as DjangoPermissionDenied,
    ValidationError as DjangoValidationError,
)
from django.db import IntegrityError
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    PermissionDenied as DRFPermissionDenied,
    ValidationError as DRFValidationError,
)
from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    CanAccessCompanyUserDirectory,
    CanUseWorkforceFeatures,
    IsActiveCompanyAdmin,
)
from companies.permissions import IsActiveCompanyUser

from .serializers import (
    CompanyUserCreateSerializer,
    CompanyUserReadSerializer,
    CompanyUserUpdateSerializer,
    CurrentUserProfileSerializer,
    ChangeOwnPasswordSerializer,
)

from .services import (
    provision_company_user,
    update_company_user,
    deactivate_company_user,
    reactivate_company_user,
    change_own_password,
)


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
        CanUseWorkforceFeatures,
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

            raise DRFValidationError(detail=detail) from exc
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



class AccountLifecycleConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The account operation conflicts with existing data."
    default_code = "account_lifecycle_conflict"


def handle_account_service_error(exc):
    """
    Convert Django service 
    exceptions to REST API exceptions.
    """

    if isinstance(exc, DjangoPermissionDenied):
        raise DRFPermissionDenied(str(exc)) from exc

    if isinstance(exc, DjangoValidationError):
        if hasattr(exc, "message_dict"):
            detail = exc.message_dict
        else:
            detail = exc.messages

        raise DRFValidationError(detail=detail) from exc


def get_company_user_queryset(user):
    """
    Restrict account retrieval to the actor's company and department.
    """

    queryset = User.objects.filter(
        company_id=user.company_id,
        is_superuser=False,
    ).select_related(
        "department",
        "created_by",
    )

    if user.role == User.Role.ADMIN:
        return queryset

    if (
        user.role in (
            User.Role.MANAGER,
            User.Role.SUPERVISOR,
        )
        and user.department_id
    ):
        return queryset.filter(
            department_id=user.department_id,
        )

    return queryset.none()


class CompanyUserDetailAPIView(APIView):
    """
    Retrieve and partially update a company user.
    """

    permission_classes = [
        IsAuthenticated,
        IsActiveCompanyUser,
        CanUseWorkforceFeatures,
        CanAccessCompanyUserDirectory,
    ]

    def get_object(self, request, user_id):
        return get_object_or_404(
            get_company_user_queryset(request.user),
            pk=user_id,
        )

    def get(self, request, user_id):
        account = self.get_object(request, user_id)

        serializer = CompanyUserReadSerializer(account)

        return Response(serializer.data)

    def patch(self, request, user_id):
        account = self.get_object(request, user_id)

        serializer = CompanyUserUpdateSerializer(
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        try:
            account = update_company_user(
                actor=request.user,
                target_user_id=account.pk,
                changes=serializer.validated_data,
            )

        except (DjangoPermissionDenied, DjangoValidationError) as exc:
            handle_account_service_error(exc)

        except IntegrityError as exc:
            raise AccountLifecycleConflict() from exc

        return Response(
            CompanyUserReadSerializer(account).data,
            status=status.HTTP_200_OK,
        )


class CompanyUserDeactivateAPIView(APIView):
    """
    Deactivate an eligible employee, supervisor or manager.
    """

    permission_classes = [
        IsAuthenticated,
        IsActiveCompanyUser,
        CanUseWorkforceFeatures,
        CanAccessCompanyUserDirectory,
    ]

    def post(self, request, user_id):
        get_object_or_404(
            get_company_user_queryset(request.user),
            pk=user_id,
        )

        try:
            account = deactivate_company_user(
                actor=request.user,
                target_user_id=user_id,
            )

        except (DjangoPermissionDenied, DjangoValidationError) as exc:
            handle_account_service_error(exc)

        return Response(
            {
                "message": "Account deactivated "
                "successfully.",
                "user": CompanyUserReadSerializer(account).data,
            },
            status=status.HTTP_200_OK,
        )


class CompanyUserReactivateAPIView(APIView):
    """
    Reactivate an account. 
    Company ADMIN only.
    """

    permission_classes = [
        IsAuthenticated,
        IsActiveCompanyUser,
        CanUseWorkforceFeatures,
        IsActiveCompanyAdmin,
    ]

    def post(self, request, user_id):
        get_object_or_404(
            get_company_user_queryset(request.user),
            pk=user_id,
        )

        try:
            account = reactivate_company_user(
                actor=request.user,
                target_user_id=user_id,
            )

        except (DjangoPermissionDenied, DjangoValidationError) as exc:
            handle_account_service_error(exc)

        return Response(
            {
                "message": (
                    "Account reactivated successfully. "
                    "A password change is required."
                ),
                "user": CompanyUserReadSerializer(account).data,
            },
            status=status.HTTP_200_OK,
        )

class CurrentUserProfileAPIView(APIView):
    """
    Return the authenticated user's own profile.

    Available even when a password change is required.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = CurrentUserProfileSerializer(request.user)

        return Response(serializer.data, status=status.HTTP_200_OK)


class ChangeOwnPasswordAPIView(APIView):
    """
    Allow an authenticated user to change their own password.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangeOwnPasswordSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        try:
            change_own_password(
                actor=request.user,
                current_password=serializer.validated_data["current_password"],
                new_password=serializer.validated_data["new_password"],
            )
        except (DjangoPermissionDenied, DjangoValidationError) as exc:
            handle_account_service_error(exc)

        return Response(
            {
                "message": (
                    "Password changed successfully. "
                    "Please sign in again."
                )
            },
            status=status.HTTP_200_OK,
        )