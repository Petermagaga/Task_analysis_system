
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from companies.models import Company, Department, WorkItem, WorkExecution


User = get_user_model()


class CompanyUserLifecycleAPITests(APITestCase):

    def setUp(self):
        self.company = Company.objects.create(
            name="Example Industries",
            code="EXAMPLE",
        )

        self.other_company = Company.objects.create(
            name="Other Industries",
            code="OTHER",
        )

        self.production = Department.objects.create(
            company=self.company,
            name="Production",
            code="PROD",
        )

        self.finance = Department.objects.create(
            company=self.company,
            name="Finance",
            code="FIN",
        )

        self.other_department = Department.objects.create(
            company=self.other_company,
            name="Production",
            code="PROD",
        )

        self.admin = User.objects.create_user(
            username="companyadmin",
            email="admin@example.com",
            password="AdminPassword!2026",
            company=self.company,
            role=User.Role.ADMIN,
        )

        self.manager = User.objects.create_user(
            username="manager",
            email="manager@example.com",
            password="ManagerPassword!2026",
            company=self.company,
            department=self.production,
            role=User.Role.MANAGER,
        )

        self.employee = User.objects.create_user(
            username="employee",
            email="employee@example.com",
            password="EmployeePassword!2026",
            company=self.company,
            department=self.production,
            role=User.Role.EMPLOYEE,
        )

        self.other_employee = User.objects.create_user(
            username="otheremployee",
            email="otheremployee@example.com",
            password="OtherPassword!2026",
            company=self.company,
            department=self.finance,
            role=User.Role.EMPLOYEE,
        )

    def detail_url(self, user):
        return reverse(
            "company-user-detail",
            kwargs={"user_id": user.pk},
        )

    def deactivate_url(self, user):
        return reverse(
            "company-user-deactivate",
            kwargs={"user_id": user.pk},
        )

    def reactivate_url(self, user):
        return reverse(
            "company-user-reactivate",
            kwargs={"user_id": user.pk},
        )

    def create_active_execution(self, employee=None):
        employee = employee or self.employee

        work_item = WorkItem.objects.create(
            company=employee.company,
            department=employee.department,
            owner=employee,
            title="Active test work",
            status=WorkItem.Status.IN_PROGRESS,
            planned_at=timezone.now(),
        )

        return WorkExecution.objects.create(
            company=employee.company,
            work_item=work_item,
            employee=employee,
            started_at=timezone.now(),
        )

    def test_admin_can_update_employee(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(self.employee),
            {
                "first_name": "Jane",
                "position": "Senior Operator",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.employee.refresh_from_db()

        self.assertEqual(self.employee.first_name, "Jane")
        self.assertEqual(
            self.employee.position,
            "Senior Operator",
        )

    def test_manager_can_update_limited_employee_fields(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.patch(
            self.detail_url(self.employee),
            {
                "first_name": "Janet",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_manager_cannot_update_employee_email(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.patch(
            self.detail_url(self.employee),
            {
                "email": "different@example.com",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_cannot_update_another_company_admin(self):
        other_admin = User.objects.create_user(
            username="otheradmin",
            email="otheradmin@example.com",
            password="OtherAdminPassword!2026",
            company=self.company,
            role=User.Role.ADMIN,
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url(other_admin),
            {
                "first_name": "Changed",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_deactivate_employee(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.deactivate_url(self.employee),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.employee.refresh_from_db()

        self.assertFalse(self.employee.is_active)

    def test_active_execution_blocks_deactivation(self):
        self.create_active_execution()

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.deactivate_url(self.employee),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.employee.refresh_from_db()

        self.assertTrue(self.employee.is_active)

    def test_manager_can_deactivate_own_department_employee(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.deactivate_url(self.employee),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_manager_cannot_deactivate_employee_in_another_department(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.deactivate_url(self.other_employee),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_admin_can_reactivate_employee(self):
        self.employee.is_active = False
        self.employee.must_change_password = False
        self.employee.save(
            update_fields=[
                "is_active",
                "must_change_password",
            ]
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.reactivate_url(self.employee),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.employee.refresh_from_db()

        self.assertTrue(self.employee.is_active)
        self.assertTrue(self.employee.must_change_password)

    def test_manager_cannot_reactivate_employee(self):
        self.employee.is_active = False
        self.employee.save(update_fields=["is_active"])

        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.reactivate_url(self.employee),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_another_company_user_cannot_access_employee(self):
        another_company_employee = User.objects.create_user(
            username="externalemployee",
            email="external@example.com",
            password="ExternalPassword!2026",
            company=self.other_company,
            department=self.other_department,
        )

        other_admin = User.objects.create_user(
            username="otheradmin",
            email="otheradmin@example.com",
            password="OtherAdminPassword!2026",
            company=self.other_company,
            role=User.Role.ADMIN,
        )

        self.client.force_authenticate(user=other_admin)

        response = self.client.get(
            self.detail_url(self.employee),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_unauthenticated_user_cannot_deactivate_employee(self):
        response = self.client.post(
            self.deactivate_url(self.employee),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
