
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from companies.models import Company, Department, WorkExecution


User = get_user_model()


COMPANY_ADMIN_ALLOWED_ROLES = {
    User.Role.EMPLOYEE,
    User.Role.SUPERVISOR,
    User.Role.MANAGER,
}

MANAGER_ALLOWED_ROLES = {
    User.Role.EMPLOYEE,
}


@transaction.atomic
def provision_company_user(*, actor, user_data):
    """
    Provision an employee, supervisor or manager account.

    Company ADMIN:
        May create EMPLOYEE, SUPERVISOR and MANAGER.

    MANAGER:
        May create EMPLOYEE within their own department.

    Company ADMIN creation is reserved for platform provisioning.
    """

    # 1. Authenticate and authorize the account creator.
    if not (
        actor
        and actor.is_authenticated
        and actor.is_active
        and not actor.is_superuser
        and actor.company_id
    ):
        raise PermissionDenied(
            "An active company administrator or manager is required."
        )

    if actor.role not in (
        User.Role.ADMIN,
        User.Role.MANAGER,
    ):
        raise PermissionDenied(
            "You are not permitted to create company accounts."
        )

    # 2. Lock and validate the company.
    company = Company.objects.select_for_update().filter(
        pk=actor.company_id,
        is_active=True,
    ).first()

    if company is None:
        raise PermissionDenied("The company is not active.")

    # 3. Validate the requested role against creator authority.
    role = user_data["role"]

    if actor.role == User.Role.ADMIN:
        allowed_roles = COMPANY_ADMIN_ALLOWED_ROLES

    else:
        allowed_roles = MANAGER_ALLOWED_ROLES

    if role not in allowed_roles:
        raise PermissionDenied(
            "You are not permitted to create an account with this role."
        )

    # 4. Validate the department against company ownership.
    supplied_department = user_data["department"]

    department = Department.objects.filter(
        pk=supplied_department.pk,
        company=company,
        is_active=True,
    ).first()

    if department is None:
        raise ValidationError({
            "department": "Select an active department in your company."
        })

    # A manager cannot create accounts outside their department.
    if (
        actor.role == User.Role.MANAGER
        and actor.department_id != department.id
    ):
        raise PermissionDenied(
            "Managers can only create employees in their own department."
        )

    # 5. Normalize account identifiers.
    username = User.normalize_username(
        user_data["username"].strip()
    )

    email = User.objects.normalize_email(
        user_data["email"].strip()
    ).lower()

    if User.objects.filter(username__iexact=username).exists():
        raise ValidationError({
            "username": "This username is already registered."
        })

    if User.objects.filter(email__iexact=email).exists():
        raise ValidationError({
            "email": "This email address is already registered."
        })

    # 6. Construct the account using backend-controlled fields.
    account = User(
        username=username,
        email=email,
        first_name=user_data.get("first_name", "").strip(),
        last_name=user_data.get("last_name", "").strip(),

        company=company,
        department=department,
        role=role,

        employee_number=user_data.get(
            "employee_number", ""
        ).strip(),

        position=user_data.get("position", "").strip(),
        phone=user_data.get("phone", "").strip(),

        is_active=True,
        is_staff=False,
        is_superuser=False,

        must_change_password=True,
        created_by=actor,
    )

    # 7. Validate and securely hash the initial password.
    password = user_data["password"]

    validate_password(password, user=account)

    account.set_password(password)

    account.full_clean()
    account.save(force_insert=True)

    return account


COMPANY_ADMIN_EDITABLE_FIELDS = {
    "first_name",
    "last_name",
    "email",
    "employee_number",
    "position",
    "phone",
    "role",
    "department",
}

MANAGER_EDITABLE_FIELDS = {
    "first_name",
    "last_name",
    "position",
    "phone",
}


def _lock_company_actor(*, actor, allowed_roles):
    """
    Refresh and lock the requesting account and its company.
    """

    if not actor or not actor.is_authenticated:
        raise PermissionDenied("Authentication is required.")

    try:
        locked_actor = User.objects.select_for_update().get(
            pk=actor.pk
        )
    except User.DoesNotExist:
        raise PermissionDenied(
            "The requesting account is unavailable."
        )

    if (
        not locked_actor.is_active
        or locked_actor.is_superuser
        or not locked_actor.company_id
    ):
        raise PermissionDenied(
            "An active company account is required."
        )

    if locked_actor.role not in allowed_roles:
        raise PermissionDenied(
            "You are not permitted to perform this operation."
        )

    company = Company.objects.select_for_update().filter(
        pk=locked_actor.company_id,
        is_active=True,
    ).first()

    if company is None:
        raise PermissionDenied("The company is not active.")

    return locked_actor, company


def _lock_company_target(*, target_user_id, company):
    """
    Lock a target user without exposing other companies' accounts.
    """

    target = User.objects.select_for_update().filter(
        pk=target_user_id,
        company_id=company.pk,
        is_superuser=False,
    ).first()

    if target is None:
        raise PermissionDenied(
            "This user is not available in your company."
        )

    return target


def _ensure_target_manageable(*, actor, target):
    """
    Apply role-specific account management boundaries.
    """

    if actor.pk == target.pk:
        raise PermissionDenied(
            "You cannot manage your own account through this operation."
        )

    # Company ADMIN accounts are managed separately.
    if target.role == User.Role.ADMIN:
        raise PermissionDenied(
            "Company administrator accounts are managed separately."
        )

    if actor.role == User.Role.ADMIN:
        return

    if actor.role == User.Role.MANAGER:
        if (
            target.role != User.Role.EMPLOYEE
            or target.department_id != actor.department_id
        ):
            raise PermissionDenied(
                "Managers can manage employees only within "
                "their own department."
            )

        return

    raise PermissionDenied(
        "You are not permitted to manage this account."
    )


def _has_active_execution(employee):
    return WorkExecution.objects.filter(
        employee_id=employee.pk,
        ended_at__isnull=True,
    ).exists()


@transaction.atomic
def update_company_user(*, actor, target_user_id, changes):
    """
    Update company user details.

    ADMIN:
        Can update employee, supervisor and manager accounts.

    MANAGER:
        Can update limited profile fields of employees in their
        own department.
    """

    actor, company = _lock_company_actor(
        actor=actor,
        allowed_roles={
            User.Role.ADMIN,
            User.Role.MANAGER,
        },
    )

    target = _lock_company_target(
        target_user_id=target_user_id,
        company=company,
    )

    _ensure_target_manageable(
        actor=actor,
        target=target,
    )

    if not changes:
        raise ValidationError({
            "detail": "At least one field must be supplied."
        })

    changes = dict(changes)

    allowed_fields = (
        COMPANY_ADMIN_EDITABLE_FIELDS
        if actor.role == User.Role.ADMIN
        else MANAGER_EDITABLE_FIELDS
    )

    unexpected_fields = set(changes) - allowed_fields

    if unexpected_fields:
        raise PermissionDenied(
            "You are not permitted to modify one or more "
            "supplied fields."
        )

    if "role" in changes:
        if changes["role"] not in COMPANY_ADMIN_ALLOWED_ROLES:
            raise PermissionDenied(
                "This role cannot be assigned through "
                "company user management."
            )

    if "department" in changes:
        department = Department.objects.select_for_update().filter(
            pk=changes["department"].pk,
            company=company,
            is_active=True,
        ).first()

        if department is None:
            raise ValidationError({
                "department": (
                    "Select an active department in your company."
                )
            })

        changes["department"] = department

    if "email" in changes:
        email = User.objects.normalize_email(
            changes["email"].strip()
        ).lower()

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=target.pk).exists():
            raise ValidationError({
                "email": "This email address is already registered."
            })

        changes["email"] = email

    responsibility_changed = (
        "role" in changes or "department" in changes
    )

    if responsibility_changed and _has_active_execution(target):
        raise ValidationError({
            "detail": (
                "Role and department changes are not permitted "
                "while the employee has an active execution. "
                "Stop the execution first."
            )
        })



    for field, value in changes.items():
        setattr(target, field, value)

    if responsibility_changed:
        target.auth_version += 1

    target.full_clean()

    update_fields = set(changes) | {"updated_at"}

    if responsibility_changed:
        update_fields.add("auth_version")

    target.save(
        update_fields=sorted(update_fields)
    )


    return target


@transaction.atomic
def deactivate_company_user(*, actor, target_user_id):
    """
    Deactivate an employee, supervisor or manager.
    Permanent deletion is not supported.
    """

    actor, company = _lock_company_actor(
        actor=actor,
        allowed_roles={
            User.Role.ADMIN,
            User.Role.MANAGER,
        },
    )

    target = _lock_company_target(
        target_user_id=target_user_id,
        company=company,
    )

    _ensure_target_manageable(
        actor=actor,
        target=target,
    )

    if not target.is_active:
        raise ValidationError({
            "detail": "This account is already inactive."
        })

    if _has_active_execution(target):
        raise ValidationError({
            "detail": (
                "This account cannot be deactivated while an "
                "execution is active. Stop the execution first."
            )
        })



    target.is_active = False
    target.auth_version += 1

    target.save(
        update_fields=[
            "is_active",
            "auth_version",
            "updated_at",
        ]
    )

    target.save(
        update_fields=[
            "is_active",
            "updated_at",
        ]
    )

    return target


@transaction.atomic
def reactivate_company_user(*, actor, target_user_id):
    """
    Reactivate an inactive employee, supervisor or manager.

    Only a company ADMIN may perform this operation.
    """

    actor, company = _lock_company_actor(
        actor=actor,
        allowed_roles={
            User.Role.ADMIN,
        },
    )

    target = _lock_company_target(
        target_user_id=target_user_id,
        company=company,
    )

    _ensure_target_manageable(
        actor=actor,
        target=target,
    )

    if target.is_active:
        raise ValidationError({
            "detail": "This account is already active."
        })

    department_is_active = (
        target.department_id
        and Department.objects.filter(
            pk=target.department_id,
            company=company,
            is_active=True,
        ).exists()
    )

    if not department_is_active:
        raise ValidationError({
            "department": (
                "The employee must be assigned to an active "
                "department before reactivation."
            )
        })

    if _has_active_execution(target):
        raise ValidationError({
            "detail": (
                "This account has an active execution and cannot "
                "be reactivated until it is resolved."
            )
        })

 
    target.is_active = True
    target.must_change_password = True
    target.auth_version += 1

    target.save(
        update_fields=[
            "is_active",
            "must_change_password",
            "auth_version",
            "updated_at",
        ]
    )


    target.save(
        update_fields=[
            "is_active",
            "must_change_password",
            "updated_at",
        ]
    )

    return target



@transaction.atomic
def change_own_password(*, actor, current_password, new_password):
    """
    Allow an authenticated user to change their own password.

    A successful password change:
    - Verifies the current password.
    - Validates the new password.
    - Clears the forced password-change flag.
    - Invalidates previously issued authentication tokens.
    """

    if not actor or not actor.is_authenticated:
        raise PermissionDenied("Authentication is required.")

    try:
        account = (
            User.objects
            .select_for_update()
            .select_related("company")
            .get(pk=actor.pk)
        )
    except User.DoesNotExist:
        raise PermissionDenied("This account is unavailable.")

    if not account.is_active:
        raise PermissionDenied("This account is inactive.")

    if (
        not account.is_superuser
        and (
            not account.company_id
            or not account.company.is_active
        )
    ):
        raise PermissionDenied("This company's account is unavailable.")

    # Reject requests authenticated with an outdated session.
    if account.auth_version != actor.auth_version:
        raise PermissionDenied(
            "Your session has expired. Please sign in again."
        )

    if not account.check_password(current_password):
        raise ValidationError({
            "current_password": "The current password is incorrect."
        })

    if account.check_password(new_password):
        raise ValidationError({
            "new_password": (
                "Your new password must be different from your current password."
            )
        })

    validate_password(new_password, user=account)

    account.set_password(new_password)
    account.must_change_password = False
    account.auth_version += 1

    account.save(
        update_fields=[
            "password",
            "must_change_password",
            "auth_version",
            "updated_at",
        ]
    )

    return account