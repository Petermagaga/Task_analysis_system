
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    """
    Workforce Intelligence application user.

    Platform superusers operate globally.
    All ordinary users must belong to one company.
    """

    class Role(models.TextChoices):
        EMPLOYEE = "EMPLOYEE", "Employee"
        SUPERVISOR = "SUPERVISOR", "Supervisor"
        MANAGER = "MANAGER", "Manager"
        ADMIN = "ADMIN", "Company Administrator"

    email = models.EmailField(unique=True)

    employee_number = models.CharField(
        max_length=50,
        blank=True,
    )

    company = models.ForeignKey(

        "companies.Company",
        on_delete=models.PROTECT,
        related_name="users",
        null=True,
        blank=True,
    )

    department = models.ForeignKey(
        
        "companies.Department",
        on_delete=models.PROTECT,
        related_name="users",
        null=True,
        blank=True,
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
    )

    position = models.CharField(
        max_length=150,
        blank=True,
    )

    phone = models.CharField(
        max_length=50,
        blank=True,
    )

    must_change_password = models.BooleanField(
        default=False,
    )

    auth_version=models.PositiveBigIntegerField(
        default=1,editable=False
    )

    created_by = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        related_name="created_accounts",
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(is_superuser=True)
                    | models.Q(company__isnull=False)
                ),
                name="non_superuser_requires_company",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if not self.is_superuser and not self.company_id:
            errors["company"] = (
                "Every non-superuser account must belong to a company."
            )

        if self.department_id:
            if not self.company_id:
                errors["department"] = (
                    "A department cannot be assigned without a company."
                )
            elif self.department.company_id != self.company_id:
                errors["department"] = (
                    "The department must belong to the user's company."
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.get_full_name() or self.email or self.username
