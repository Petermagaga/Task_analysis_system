
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from companies.models import Company


User = get_user_model()


class PlatformCompanyProvisioningAPITests(APITestCase):

    def setUp(self):
        self.url = reverse("platform-company-provisioning")

        self.platform_superuser = User.objects.create_superuser(
            username="platformroot",
            email="root@example.com",
            password="RootPassword!2026",
        )

        self.existing_company = Company.objects.create(
            name="Existing Industries",
            code="EXISTING",
        )

        self.employee = User.objects.create_user(
            username="employee1",
            email="employee@example.com",
            password="EmployeePassword!2026",
            company=self.existing_company,
            role=User.Role.EMPLOYEE,
        )

        self.company_admin = User.objects.create_user(
            username="companyadmin",
            email="companyadmin@example.com",
            password="CompanyPassword!2026",
            company=self.existing_company,
            role=User.Role.ADMIN,
        )

    def get_payload(self):
        return {
            "company": {
                "name": "New Industries Limited",
                "code": "NEWIND",
                "email": "info@newind.example",
                "phone": "0712345678",
                "address": "Nairobi, Kenya",
                "timezone": "Africa/Nairobi",
            },
            "initial_admin": {
                "username": "newindadmin",
                "email": "admin@newind.example",
                "first_name": "Jane",
                "last_name": "Administrator",
                "password": "N7!qR4#vT9@pL2x",
            },
        }

    def test_platform_superuser_can_provision_company(self):
        self.client.force_authenticate(
            user=self.platform_superuser
        )

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        company = Company.objects.get(code="NEWIND")
        administrator = User.objects.get(username="newindadmin")

        self.assertEqual(administrator.company, company)
        self.assertEqual(administrator.role, User.Role.ADMIN)

        self.assertFalse(administrator.is_superuser)
        self.assertFalse(administrator.is_staff)
        self.assertTrue(administrator.is_active)
        self.assertTrue(administrator.must_change_password)

        self.assertEqual(
            administrator.created_by,
            self.platform_superuser,
        )

        self.assertTrue(
            administrator.check_password("N7!qR4#vT9@pL2x")
        )

        self.assertNotIn(
            "password",
            response.data["initial_admin"],
        )

    def test_unauthenticated_user_cannot_provision_company(self):
        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertFalse(
            Company.objects.filter(code="NEWIND").exists()
        )

    def test_employee_cannot_provision_company(self):
        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertFalse(
            Company.objects.filter(code="NEWIND").exists()
        )

    def test_company_admin_cannot_provision_company(self):
        self.client.force_authenticate(user=self.company_admin)

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertFalse(
            Company.objects.filter(code="NEWIND").exists()
        )

    def test_duplicate_company_code_is_rejected_by_api(self):
        self.client.force_authenticate(
            user=self.platform_superuser
        )

        payload = self.get_payload()
        payload["company"]["code"] = "EXISTING"

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Company.objects.count(),
            1,
        )


class PlatformCompanyAdminProvisioningAPITests(APITestCase):

    def setUp(self):
        self.url = reverse("platform-company-admin-provisioning")

        self.platform_superuser = User.objects.create_superuser(
            username="platformroot",
            email="root@example.com",
            password="RootPassword!2026",
        )

        self.company = Company.objects.create(
            name="Unibrain Kenya",
            code="UNIBRAIN",
        )

        self.employee = User.objects.create_user(
            username="employee1",
            email="employee@example.com",
            password="EmployeePassword!2026",
            company=self.company,
            role=User.Role.EMPLOYEE,
        )

        self.company_admin = User.objects.create_user(
            username="companyadmin",
            email="companyadmin@example.com",
            password="CompanyPassword!2026",
            company=self.company,
            role=User.Role.ADMIN,
        )

    def get_payload(self):
        return {
            "company_id": str(self.company.pk),
            "initial_admin": {
                "username": "newcompanyadmin",
                "email": "newadmin@example.com",
                "first_name": "New",
                "last_name": "Administrator",
                "password": "TemporaryPassword!2026",
            },
        }

    def test_platform_superuser_can_provision_admin_for_existing_company(self):
        self.client.force_authenticate(
            user=self.platform_superuser
        )

        initial_company_count = Company.objects.count()

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        administrator = User.objects.get(
            username="newcompanyadmin"
        )

        self.assertEqual(administrator.company, self.company)
        self.assertEqual(administrator.role, User.Role.ADMIN)
        self.assertIsNone(administrator.department)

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
                "TemporaryPassword!2026"
            )
        )

        self.assertNotIn("password", response.data["admin"])

        self.assertEqual(
            Company.objects.count(),
            initial_company_count,
        )

    def test_unauthenticated_user_cannot_provision_admin(self):
        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertFalse(
            User.objects.filter(
                username="newcompanyadmin"
            ).exists()
        )

    def test_employee_cannot_provision_admin(self):
        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertFalse(
            User.objects.filter(
                username="newcompanyadmin"
            ).exists()
        )

    def test_company_admin_cannot_provision_another_admin(self):
        self.client.force_authenticate(user=self.company_admin)

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertFalse(
            User.objects.filter(
                username="newcompanyadmin"
            ).exists()
        )

    def test_missing_company_is_rejected(self):
        self.client.force_authenticate(
            user=self.platform_superuser
        )

        payload = self.get_payload()
        payload["company_id"] = (
            "00000000-0000-0000-0000-000000000000"
        )

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_inactive_company_is_rejected(self):
        self.client.force_authenticate(
            user=self.platform_superuser
        )

        self.company.is_active = False
        self.company.save(update_fields=["is_active"])

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertFalse(
            User.objects.filter(
                username="newcompanyadmin"
            ).exists()
        )

    def test_duplicate_username_is_rejected(self):
        self.client.force_authenticate(
            user=self.platform_superuser
        )

        payload = self.get_payload()
        payload["initial_admin"]["username"] = "employee1"

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_duplicate_email_is_rejected(self):
        self.client.force_authenticate(
            user=self.platform_superuser
        )

        payload = self.get_payload()
        payload["initial_admin"]["email"] = "employee@example.com"

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_password_is_rejected(self):
        self.client.force_authenticate(
            user=self.platform_superuser
        )

        payload = self.get_payload()
        payload["initial_admin"]["password"] = "123"

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
