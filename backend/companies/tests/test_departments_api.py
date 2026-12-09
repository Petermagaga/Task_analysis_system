
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from companies.models import Company, Department


User = get_user_model()


class CompanyDepartmentAPITests(APITestCase):

    def setUp(self):
        self.url = reverse("company-department-list")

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
            name="Other Production",
            code="PROD",
        )

        self.company_admin = User.objects.create_user(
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

        self.other_company_admin = User.objects.create_user(
            username="otheradmin",
            email="otheradmin@example.com",
            password="OtherAdminPassword!2026",
            company=self.other_company,
            role=User.Role.ADMIN,
        )

    def test_company_admin_can_view_all_company_departments(self):
        self.client.force_authenticate(
            user=self.company_admin
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

        department_ids = {
            item["id"] for item in response.data
        }

        self.assertIn(str(self.production.id), department_ids)
        self.assertIn(str(self.finance.id), department_ids)

    def test_employee_can_only_view_own_department(self):
        self.client.force_authenticate(
            user=self.employee
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["id"],
            str(self.production.id),
        )

    def test_manager_can_only_view_own_department(self):
        self.client.force_authenticate(
            user=self.manager
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["id"],
            str(self.production.id),
        )

    def test_company_admin_can_create_department(self):
        self.client.force_authenticate(
            user=self.company_admin
        )

        response = self.client.post(
            self.url,
            {
                "name": "Human Resources",
                "code": "HR",
                "description": "People management",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        department = Department.objects.get(
            company=self.company,
            code="HR",
        )

        self.assertEqual(
            department.name,
            "Human Resources",
        )

    def test_department_is_assigned_to_authenticated_company(self):
        self.client.force_authenticate(
            user=self.company_admin
        )

        response = self.client.post(
            self.url,
            {
                "name": "Human Resources",
                "code": "HR",
                "description": "",
                "company": str(self.other_company.id),
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        department = Department.objects.get(code="HR")

        self.assertEqual(department.company, self.company)
        self.assertNotEqual(department.company, self.other_company)

    def test_employee_cannot_create_department(self):
        self.client.force_authenticate(
            user=self.employee
        )

        response = self.client.post(
            self.url,
            {
                "name": "Human Resources",
                "code": "HR",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_manager_cannot_create_department(self):
        self.client.force_authenticate(
            user=self.manager
        )

        response = self.client.post(
            self.url,
            {
                "name": "Human Resources",
                "code": "HR",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_company_admin_cannot_see_another_company_departments(self):
        self.client.force_authenticate(
            user=self.company_admin
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        department_ids = {
            item["id"] for item in response.data
        }

        self.assertNotIn(
            str(self.other_department.id),
            department_ids,
        )

    def test_duplicate_department_code_is_rejected(self):
        self.client.force_authenticate(
            user=self.company_admin
        )

        response = self.client.post(
            self.url,
            {
                "name": "Production Two",
                "code": "PROD",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_inactive_company_cannot_access_departments(self):
        self.company.is_active = False
        self.company.save(update_fields=["is_active"])

        self.client.force_authenticate(
            user=self.company_admin
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
