
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.contrib.auth.password_validation import validate_password
from .models import Company


User = get_user_model()


@transaction.atomic
def provision_company(*, company_data, initial_admin_data, actor):
    """
    If administrator creation fails, company creation is rolled back.
    """

    # 1. Enforce platform-level authorization.
    if not (
        actor
        and actor.is_authenticated
        and actor.is_active
        and actor.is_superuser
    ):
        raise PermissionDenied(
            "Only an active platform superuser can create companies."
        )

    # 2. Normalize and check the company code.
    company_data = dict(company_data)

    company_code = company_data.get("code", "").strip().upper()
    company_data["code"] = company_code

    if Company.objects.filter(code__iexact=company_code).exists():
        raise ValidationError({
            "code": "A company with this code already exists."
        })

    # 3. Create and validate the company.
    company = Company(**company_data)
    company.full_clean()
    company.save(force_insert=True)

    # 4. Normalize and check administrator credentials.
    admin_data = dict(initial_admin_data)

    username = User.normalize_username(
        admin_data["username"].strip()
    )

    email = User.objects.normalize_email(
        admin_data["email"].strip()
    ).lower()

    if User.objects.filter(username__iexact=username).exists():
        raise ValidationError({
            "username": "This username is already registered."
        })

    if User.objects.filter(email__iexact=email).exists():
        raise ValidationError({
            "email": "This email address is already registered."
        })

    # 5. Build the initial company administrator.
    administrator = User(
        username=username,
        email=email,
        first_name=admin_data.get("first_name", "").strip(),
        last_name=admin_data.get("last_name", "").strip(),

        company=company,
        department=None,

        role=User.Role.ADMIN,

        is_active=True,
        is_staff=False,
        is_superuser=False,

        must_change_password=True,
        created_by=actor,
    )

    # Always hash passwords using Django's password system.
    administrator.set_password(admin_data["password"])

    # Validate the complete user record before insertion.
    administrator.full_clean()
    administrator.save(force_insert=True)

    return company, administrator

@transaction.atomic
def provision_company_admin(*, company, initial_admin_data, actor):
    """
    Provision a Company ADMIN for an existing company.

    Only an active platform superuser may perform this operation.
    """

    # 1. Enforce platform-level authorization.
    if not (
        actor
        and actor.is_authenticated
        and actor.is_active
        and actor.is_superuser
    ):
        raise PermissionDenied(
            "Only an active platform superuser can provision "
            "company administrators."
        )

    # 2. Lock and verify the existing company.
    company = Company.objects.select_for_update().get(
        pk=company.pk
    )

    if not company.is_active:
        raise ValidationError({
            "company": "Cannot provision an administrator "
                       "for an inactive company."
        })

    # 3. Normalize administrator credentials.
    admin_data = dict(initial_admin_data)

    username = User.normalize_username(
        admin_data["username"].strip()
    )

    email = User.objects.normalize_email(
        admin_data["email"].strip()
    ).lower()

    if User.objects.filter(username__iexact=username).exists():
        raise ValidationError({
            "username": "This username is already registered."
        })

    if User.objects.filter(email__iexact=email).exists():
        raise ValidationError({
            "email": "This email address is already registered."
        })

    # 4. Build the Company ADMIN.
    administrator = User(
        username=username,
        email=email,
        first_name=admin_data.get("first_name", "").strip(),
        last_name=admin_data.get("last_name", "").strip(),

        company=company,
        department=None,

        role=User.Role.ADMIN,

        is_active=True,
        is_staff=False,
        is_superuser=False,

        must_change_password=True,
        created_by=actor,
    )

    # 5. Validate password and complete user record.
    validate_password(
        admin_data["password"],
        user=administrator,
    )

    administrator.set_password(admin_data["password"])
    administrator.full_clean()
    administrator.save(force_insert=True)

    return administrator