
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from companies.models import Company, Department


User = get_user_model()


class ForcedPasswordChangePermissionTests(APITestCase):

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

        self.admin = User.objects.create_user(
            username="companyadmin",
            email="admin@example.com",
            password="AdminPassword!2026",
            company=self.company,
            department=self.department,
            role=User.Role.ADMIN,
            must_change_password=True,
        )

        self.workforce_urls = [
            reverse("company-user-list"),
            reverse("company-department-list"),
            reverse("work-item-list-create"),
        ]

    def test_forced_password_change_blocks_workforce_endpoints(self):
        self.client.force_authenticate(user=self.admin)

        for url in self.workforce_urls:
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )

    def test_user_can_access_workforce_endpoints_after_password_requirement_is_cleared(self):
        self.admin.must_change_password = False
        self.admin.save(update_fields=["must_change_password"])

        self.client.force_authenticate(user=self.admin)

        for url in self.workforce_urls:
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                )

    def test_profile_remains_accessible_during_forced_password_change(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            reverse("current-user-profile")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(response.data["must_change_password"])
