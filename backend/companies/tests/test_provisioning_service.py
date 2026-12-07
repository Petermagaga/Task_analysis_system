
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from companies.models import Company
from companies.services import provision_company


User = get_user_model()


class CompanyProvisioningServiceTests(TestCase):

    def setUp(self):
        self.platform_superuser = User.objects.create_superuser(
            username="platformroot",
            email="root@example.com",
            password="RootPassword!2026",
        )

        self.company_data = {
            "name": "Example Industries Limited",
            "code": "EXAMPLE",
            "email": "info@example.com",
            "phone": "0712345678",
            "address": "Nairobi, Kenya",
            "timezone": "Africa/Nairobi",
        }

        self.admin_data = {
            "username": "exampleadmin",
            "email": "admin@example.com",
            "first_name": "Jane",
            "last_name": "Admin",
            "password": "TemporaryPassword!2026",
        }

    def test_platform_superuser_can_create_company_and_admin(self):

        company, administrator = provision_company(
            company_data=self.company_data,
            initial_admin_data=self.admin_data,
            actor=self.platform_superuser,
        )

        self.assertEqual(company.name, "Example Industries Limited")
        self.assertEqual(company.code, "EXAMPLE")

        self.assertEqual(administrator.company, company)
        self.assertEqual(administrator.role, User.Role.ADMIN)

        self.assertTrue(administrator.is_active)
        self.assertFalse(administrator.is_staff)
        self.assertFalse(administrator.is_superuser)

        self.assertTrue(administrator.must_change_password)

        self.assertEqual(
            administrator.created_by,
            self.platform_superuser,
        )

        self.assertTrue(
            administrator.check_password(
                self.admin_data["password"]
            )
        )

    def test_company_admin_cannot_create_another_company(self):

        existing_company = Company.objects.create(
            name="Existing Industries",
            code="EXISTING",
        )

        company_admin = User.objects.create_user(
            username="companyadmin",
            email="companyadmin@example.com",
            password="CompanyPassword!2026",
            company=existing_company,
            role=User.Role.ADMIN,
        )

        initial_company_count = Company.objects.count()

        with self.assertRaises(PermissionDenied):
            provision_company(
                company_data=self.company_data,
                initial_admin_data=self.admin_data,
                actor=company_admin,
            )

        self.assertEqual(
            Company.objects.count(),
            initial_company_count,
        )

    def test_inactive_superuser_cannot_create_company(self):

        self.platform_superuser.is_active = False
        self.platform_superuser.save(update_fields=["is_active"])

        initial_company_count = Company.objects.count()

        with self.assertRaises(PermissionDenied):
            provision_company(
                company_data=self.company_data,
                initial_admin_data=self.admin_data,
                actor=self.platform_superuser,
            )

        self.assertEqual(
            Company.objects.count(),
            initial_company_count,
        )

    def test_duplicate_admin_username_rolls_back_company_creation(self):

        existing_company = Company.objects.create(
            name="Existing Industries",
            code="EXISTING",
        )

        User.objects.create_user(
            username="exampleadmin",
            email="existing@example.com",
            password="ExistingPassword!2026",
            company=existing_company,
        )

        initial_company_count = Company.objects.count()

        with self.assertRaises(ValidationError):
            provision_company(
                company_data=self.company_data,
                initial_admin_data=self.admin_data,
                actor=self.platform_superuser,
            )

        self.assertEqual(
            Company.objects.count(),
            initial_company_count,
        )

    def test_duplicate_company_code_is_rejected(self):

        Company.objects.create(
            name="Existing Industries",
            code="EXAMPLE",
        )

        initial_company_count = Company.objects.count()

        with self.assertRaises(ValidationError):
            provision_company(
                company_data=self.company_data,
                initial_admin_data=self.admin_data,
                actor=self.platform_superuser,
            )

        self.assertEqual(
            Company.objects.count(),
            initial_company_count,
        )
