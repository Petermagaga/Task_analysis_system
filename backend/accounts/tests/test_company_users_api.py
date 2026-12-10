
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from companies.models import Company, Department


User = get_user_model()


class CompanyUserManagementAPITests(APITestCase):

    def setUp(self):
        self.url = reverse("company-user-list")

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

        self.company_admin = User.objects.create_user(
            username="companyadmin",
            email="admin@example.com",
            password="AdminPassword!2026",
            company=self.company,
            role=User.Role.ADMIN,
        )

        self.manager = User.objects.create_user(
            username="productionmanager",
            email="manager@example.com",
            password="ManagerPassword!2026",
            company=self.company,
            department=self.production,
            role=User.Role.MANAGER,
        )

        self.supervisor = User.objects.create_user(
            username="supervisor",
            email="supervisor@example.com",
            password="SupervisorPassword!2026",
            company=self.company,
            department=self.production,
            role=User.Role.SUPERVISOR,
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
            password="OtherEmployeePassword!2026",
            company=self.other_company,
            department=self.other_department,
            role=User.Role.EMPLOYEE,
        )

    def get_payload(self, **overrides):
        payload = {
            "username": "newemployee",
            "email": "newemployee@example.com",
            "first_name": "Jane",
            "last_name": "Employee",
            "employee_number": "EMP-100",
            "position": "Production Operator",
            "phone": "0712345678",
            "role": User.Role.EMPLOYEE,
            "department": str(self.production.id),
            "password": "N8!vQ3#xL7@pR5$z",
        }

        payload.update(overrides)
        return payload

    def test_company_admin_can_create_employee(self):
        self.client.force_authenticate(user=self.company_admin)

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        account = User.objects.get(username="newemployee")

        self.assertEqual(account.company, self.company)
        self.assertEqual(account.department, self.production)
        self.assertEqual(account.role, User.Role.EMPLOYEE)

        self.assertEqual(account.created_by, self.company_admin)
        self.assertTrue(account.must_change_password)

        self.assertFalse(account.is_superuser)
        self.assertFalse(account.is_staff)

        self.assertTrue(
            account.check_password("N8!vQ3#xL7@pR5$z")
        )

        self.assertNotIn("password", response.data)

    def test_company_admin_cannot_create_another_company_admin(self):
        self.client.force_authenticate(user=self.company_admin)

        response = self.client.post(
            self.url,
            self.get_payload(role=User.Role.ADMIN),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_manager_can_create_employee_in_own_department(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        account = User.objects.get(username="newemployee")

        self.assertEqual(account.department, self.production)
        self.assertEqual(account.created_by, self.manager)

    def test_manager_cannot_create_employee_in_another_department(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.url,
            self.get_payload(
                department=str(self.finance.id),
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertFalse(
            User.objects.filter(username="newemployee").exists()
        )

    def test_manager_cannot_create_manager(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.url,
            self.get_payload(role=User.Role.MANAGER),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_employee_cannot_access_user_directory(self):
        self.client.force_authenticate(user=self.employee)

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_supervisor_can_only_view_own_department_users(self):
        self.client.force_authenticate(user=self.supervisor)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        usernames = {
            item["username"] for item in response.data
        }

        self.assertIn("employee", usernames)
        self.assertIn("productionmanager", usernames)
        self.assertNotIn("otheremployee", usernames)

    def test_company_admin_only_sees_own_company_users(self):
        self.client.force_authenticate(user=self.company_admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        usernames = {
            item["username"] for item in response.data
        }

        self.assertIn("employee", usernames)
        self.assertNotIn("otheremployee", usernames)

    def test_company_id_from_request_cannot_override_authenticated_company(self):
        self.client.force_authenticate(user=self.company_admin)

        response = self.client.post(
            self.url,
            self.get_payload(
                company=str(self.other_company.id),
                is_superuser=True,
                is_staff=True,
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        account = User.objects.get(username="newemployee")

        self.assertEqual(account.company, self.company)
        self.assertFalse(account.is_superuser)
        self.assertFalse(account.is_staff)

    def test_duplicate_username_is_rejected(self):
        self.client.force_authenticate(user=self.company_admin)

        response = self.client.post(
            self.url,
            self.get_payload(username="employee"),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_unauthenticated_user_cannot_access_directory(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
