
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import AccessToken

from companies.models import Company


User = get_user_model()


class WorkforceAuthenticationTests(APITestCase):

    def setUp(self):
        self.company = Company.objects.create(
            name="Example Industries",
            code="EXAMPLE",
        )

        self.employee = User.objects.create_user(
            username="employee001",
            email="employee@example.com",
            password="EmployeePassword!2026",
            company=self.company,
            role=User.Role.EMPLOYEE,
            must_change_password=True,
        )

        self.login_url = reverse("token_obtain_pair")
        self.refresh_url = reverse("token_refresh")

    def login(self):
        return self.client.post(
            self.login_url,
            {
                "username": "employee001",
                "password": "EmployeePassword!2026",
            },
            format="json",
        )

    def test_employee_can_login(self):
        response = self.login()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertTrue(response.data["must_change_password"])

    def test_login_returns_safe_user_information(self):
        response = self.login()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        user_data = response.data["user"]

        self.assertEqual(user_data["username"], "employee001")
        self.assertEqual(user_data["role"], User.Role.EMPLOYEE)

        self.assertNotIn("password", user_data)
        self.assertNotIn("password", response.data)

    def test_access_token_contains_auth_version(self):
        response = self.login()

        token = AccessToken(response.data["access"])

        self.assertEqual(
            token["auth_version"],
            self.employee.auth_version,
        )

    def test_invalid_password_is_rejected(self):
        response = self.client.post(
            self.login_url,
            {
                "username": "employee001",
                "password": "WrongPassword!2026",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_inactive_company_cannot_login(self):
        self.company.is_active = False
        self.company.save(update_fields=["is_active"])

        response = self.login()

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_platform_superuser_without_company_can_login(self):
        platform_admin = User.objects.create_superuser(
            username="platformroot",
            email="root@example.com",
            password="PlatformPassword!2026",
        )

        response = self.client.post(
            self.login_url,
            {
                "username": "platformroot",
                "password": "PlatformPassword!2026",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            response.data["user"]["is_superuser"]
        )

        self.assertEqual(
            response.data["user"]["role"],
            "PLATFORM_SUPERUSER",
        )

        self.assertIsNone(
            response.data["user"]["company_id"]
        )

    def test_current_refresh_token_can_be_refreshed(self):
        login_response = self.login()

        response = self.client.post(
            self.refresh_url,
            {
                "refresh": login_response.data["refresh"],
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("access", response.data)

    def test_old_refresh_token_is_rejected_after_version_change(self):
        login_response = self.login()

        self.employee.auth_version += 1
        self.employee.save(update_fields=["auth_version"])

        response = self.client.post(
            self.refresh_url,
            {
                "refresh": login_response.data["refresh"],
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
