
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import AccessToken

from companies.models import Company, Department


User = get_user_model()


class CurrentUserProfileAPITests(APITestCase):

    def setUp(self):
        self.company = Company.objects.create(
            name="Example Industries",
            code="EXAMPLE",
        )

        self.department = Department.objects.create(
            company=self.company,
            name="Production",
            code="PROD",
        )

        self.employee = User.objects.create_user(
            username="employee001",
            email="employee@example.com",
            password="EmployeePassword!2026",
            company=self.company,
            department=self.department,
            role=User.Role.EMPLOYEE,
            must_change_password=True,
        )

        self.profile_url = reverse("current-user-profile")
        self.change_password_url = reverse("change-own-password")

    def test_authenticated_employee_can_view_own_profile(self):
        self.client.force_authenticate(user=self.employee)

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["id"], self.employee.id)
        self.assertEqual(response.data["username"], "employee001")
        self.assertEqual(response.data["email"], "employee@example.com")
        self.assertEqual(response.data["role"], User.Role.EMPLOYEE)

        self.assertEqual(
            response.data["company_id"],
            str(self.company.id),
        )
        self.assertEqual(
            response.data["company_name"],
            "Example Industries",
        )

        self.assertEqual(
            response.data["department_id"],
            str(self.department.id),
        )
        self.assertEqual(
            response.data["department_name"],
            "Production",
        )

        self.assertTrue(response.data["must_change_password"])

        self.assertNotIn("password", response.data)

    def test_unauthenticated_user_cannot_view_profile(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_employee_can_view_profile_during_forced_password_change(self):
        self.assertTrue(self.employee.must_change_password)

        self.client.force_authenticate(user=self.employee)

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )


class ChangeOwnPasswordAPITests(APITestCase):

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

        self.change_password_url = reverse("change-own-password")
        self.profile_url = reverse("current-user-profile")

    def get_payload(self, **overrides):
        payload = {
            "current_password": "EmployeePassword!2026",
            "new_password": "RiverStone!84CloudMap",
        }

        payload.update(overrides)
        return payload

    def test_employee_can_change_own_password(self):
        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            self.change_password_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.employee.refresh_from_db()

        self.assertTrue(
            self.employee.check_password("RiverStone!84CloudMap")
        )
        self.assertFalse(self.employee.must_change_password)

        self.assertIn("sign in again", response.data["message"].lower())

    def test_password_change_increments_auth_version(self):
        original_version = self.employee.auth_version

        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            self.change_password_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.employee.refresh_from_db()

        self.assertEqual(
            self.employee.auth_version,
            original_version + 1,
        )

    def test_wrong_current_password_is_rejected(self):
        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            self.change_password_url,
            self.get_payload(
                current_password="IncorrectPassword!2026",
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.employee.refresh_from_db()

        self.assertTrue(
            self.employee.check_password("EmployeePassword!2026")
        )
        self.assertTrue(self.employee.must_change_password)

    def test_same_password_is_rejected(self):
        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            self.change_password_url,
            self.get_payload(
                new_password="EmployeePassword!2026",
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_weak_password_is_rejected(self):
        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            self.change_password_url,
            self.get_payload(
                new_password="12345678",
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_unauthenticated_user_cannot_change_password(self):
        response = self.client.post(
            self.change_password_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_old_access_token_is_invalidated_after_password_change(self):
        login_response = self.client.post(
            reverse("token_obtain_pair"),
            {
                "username": "employee001",
                "password": "EmployeePassword!2026",
            },
            format="json",
        )

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK,
        )

        old_access_token = login_response.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {old_access_token}"
        )

        change_response = self.client.post(
            self.change_password_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            change_response.status_code,
            status.HTTP_200_OK,
        )

        # The old token must no longer authenticate requests.
        profile_response = self.client.get(self.profile_url)

        self.assertEqual(
            profile_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
