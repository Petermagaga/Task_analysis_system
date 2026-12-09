
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from companies.models import Company, Department
from accounts.services import provision_company_user


User = get_user_model()


class CompanyUserProvisioningTests(TestCase):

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

    def build_user_data(
        self,
        username="newemployee",
        email="employee@example.com",
        role=User.Role.EMPLOYEE,
        department=None,
        password="R7!mQ9#vL2@xP4$z",
    ):
        return {
            "username": username,
            "email": email,
            "first_name": "Jane",
            "last_name": "Employee",
            "employee_number": "EMP-001",
            "position": "Production Operator",
            "phone": "0712345678",
            "role": role,
            "department": department or self.production,
            "password": password,
        }

    def test_company_admin_can_create_employee(self):
        account = provision_company_user(
            actor=self.company_admin,
            user_data=self.build_user_data(),
        )

        self.assertEqual(account.company, self.company)
        self.assertEqual(account.department, self.production)
        self.assertEqual(account.role, User.Role.EMPLOYEE)

        self.assertEqual(account.created_by, self.company_admin)
        self.assertTrue(account.must_change_password)

        self.assertFalse(account.is_superuser)
        self.assertFalse(account.is_staff)
        self.assertTrue(account.is_active)

        self.assertTrue(
            account.check_password("R7!mQ9#vL2@xP4$z")
        )

        self.assertNotEqual(
            account.password,
            "R7!mQ9#vL2@xP4$z",
        )

    def test_company_admin_can_create_manager_and_supervisor(self):
        roles = [
            User.Role.MANAGER,
            User.Role.SUPERVISOR,
        ]

        for index, role in enumerate(roles):
            with self.subTest(role=role):
                account = provision_company_user(
                    actor=self.company_admin,
                    user_data=self.build_user_data(
                        username=f"user_{index}",
                        email=f"user_{index}@example.com",
                        role=role,
                    ),
                )

                self.assertEqual(account.role, role)
                self.assertEqual(account.company, self.company)
                self.assertTrue(account.must_change_password)

    def test_manager_can_create_employee_in_own_department(self):
        account = provision_company_user(
            actor=self.manager,
            user_data=self.build_user_data(),
        )

        self.assertEqual(account.company, self.company)
        self.assertEqual(account.department, self.production)
        self.assertEqual(account.role, User.Role.EMPLOYEE)
        self.assertEqual(account.created_by, self.manager)

    def test_manager_cannot_create_employee_in_another_department(self):
        with self.assertRaises(PermissionDenied):
            provision_company_user(
                actor=self.manager,
                user_data=self.build_user_data(
                    department=self.finance,
                ),
            )

        self.assertFalse(
            User.objects.filter(username="newemployee").exists()
        )

    def test_manager_cannot_create_manager(self):
        with self.assertRaises(PermissionDenied):
            provision_company_user(
                actor=self.manager,
                user_data=self.build_user_data(
                    role=User.Role.MANAGER,
                ),
            )

    def test_manager_cannot_create_supervisor(self):
        with self.assertRaises(PermissionDenied):
            provision_company_user(
                actor=self.manager,
                user_data=self.build_user_data(
                    role=User.Role.SUPERVISOR,
                ),
            )

    def test_company_admin_cannot_create_another_admin(self):
        with self.assertRaises(PermissionDenied):
            provision_company_user(
                actor=self.company_admin,
                user_data=self.build_user_data(
                    role=User.Role.ADMIN,
                ),
            )

    def test_supervisor_cannot_create_accounts(self):
        with self.assertRaises(PermissionDenied):
            provision_company_user(
                actor=self.supervisor,
                user_data=self.build_user_data(),
            )

    def test_other_company_department_is_rejected(self):
        with self.assertRaises(ValidationError):
            provision_company_user(
                actor=self.company_admin,
                user_data=self.build_user_data(
                    department=self.other_department,
                ),
            )

    def test_duplicate_username_is_rejected(self):
        User.objects.create_user(
            username="newemployee",
            email="existing@example.com",
            password="ExistingPassword!2026",
            company=self.company,
        )

        initial_user_count = User.objects.count()

        with self.assertRaises(ValidationError):
            provision_company_user(
                actor=self.company_admin,
                user_data=self.build_user_data(),
            )

        self.assertEqual(User.objects.count(), initial_user_count)

    def test_inactive_company_cannot_create_users(self):
        self.company.is_active = False
        self.company.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            provision_company_user(
                actor=self.company_admin,
                user_data=self.build_user_data(),
            )

        self.assertFalse(
            User.objects.filter(username="newemployee").exists()
        )
