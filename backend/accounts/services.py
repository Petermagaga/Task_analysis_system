
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from companies.models import Company, Department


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


