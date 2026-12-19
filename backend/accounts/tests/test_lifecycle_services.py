
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone
from companies.models import (
    Company,
    Department,
    WorkItem,
    WorkExecution,
)

from accounts.services import (
    update_company_user,
    deactivate_company_user,
    reactivate_company_user,
)


User = get_user_model()


class CompanyUserLifecycleServiceTests(TestCase):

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

        self.employee = User.objects.create_user(
            username="employee",
            email="employee@example.com",
            password="EmployeePassword!2026",
            company=self.company,
            department=self.production,
            role=User.Role.EMPLOYEE,
        )

        self.other_employee = User.objects.create_user(
            username="financeemployee",
            email="finance@example.com",
            password="FinancePassword!2026",
            company=self.company,
            department=self.finance,
            role=User.Role.EMPLOYEE,
        )

    def create_active_execution(self, employee=None):
        employee = employee or self.employee

        work_item = WorkItem.objects.create(
            company=employee.company,
            department=employee.department,
            owner=employee,
            title="Test active work",
            status=WorkItem.Status.IN_PROGRESS,
            planned_at=timezone.now(),
        )

        return WorkExecution.objects.create(
            company=employee.company,
            work_item=work_item,
            employee=employee,
            started_at=timezone.now(),
        )

    def test_admin_can_update_employee_profile(self):
        updated = update_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
            changes={
                "first_name": "Jane",
                "position": "Senior Operator",
            },
        )

        self.assertEqual(updated.first_name, "Jane")
        self.assertEqual(updated.position, "Senior Operator")

    def test_manager_can_update_limited_employee_fields(self):
        updated = update_company_user(
            actor=self.manager,
            target_user_id=self.employee.pk,
            changes={
                "first_name": "Janet",
                "position": "Production Assistant",
                "phone": "0711111111",
            },
        )

        self.assertEqual(updated.first_name, "Janet")
        self.assertEqual(updated.phone, "0711111111")

    def test_manager_cannot_change_employee_email(self):
        with self.assertRaises(PermissionDenied):
            update_company_user(
                actor=self.manager,
                target_user_id=self.employee.pk,
                changes={
                    "email": "newemail@example.com",
                },
            )

    def test_admin_can_reassign_employee_department(self):
        updated = update_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
            changes={
                "department": self.finance,
            },
        )

        self.assertEqual(updated.department, self.finance)

    def test_active_execution_blocks_department_change(self):
        self.create_active_execution()

        with self.assertRaises(ValidationError):
            update_company_user(
                actor=self.company_admin,
                target_user_id=self.employee.pk,
                changes={
                    "department": self.finance,
                },
            )

        self.employee.refresh_from_db()

        self.assertEqual(
            self.employee.department,
            self.production,
        )

    def test_active_execution_blocks_role_change(self):
        self.create_active_execution()

        with self.assertRaises(ValidationError):
            update_company_user(
                actor=self.company_admin,
                target_user_id=self.employee.pk,
                changes={
                    "role": User.Role.SUPERVISOR,
                },
            )

        self.employee.refresh_from_db()

        self.assertEqual(
            self.employee.role,
            User.Role.EMPLOYEE,
        )

    def test_admin_can_deactivate_employee(self):
        updated = deactivate_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
        )

        self.assertFalse(updated.is_active)

    def test_active_execution_blocks_deactivation(self):
        self.create_active_execution()

        with self.assertRaises(ValidationError):
            deactivate_company_user(
                actor=self.company_admin,
                target_user_id=self.employee.pk,
            )

        self.employee.refresh_from_db()

        self.assertTrue(self.employee.is_active)

    def test_manager_cannot_deactivate_employee_in_another_department(self):
        with self.assertRaises(PermissionDenied):
            deactivate_company_user(
                actor=self.manager,
                target_user_id=self.other_employee.pk,
            )

        self.other_employee.refresh_from_db()

        self.assertTrue(self.other_employee.is_active)

    def test_admin_can_reactivate_employee(self):
        self.employee.is_active = False
        self.employee.must_change_password = False
        self.employee.save(
            update_fields=[
                "is_active",
                "must_change_password",
            ]
        )

        updated = reactivate_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
        )

        self.assertTrue(updated.is_active)
        self.assertTrue(updated.must_change_password)

    def test_manager_cannot_reactivate_employee(self):
        self.employee.is_active = False
        self.employee.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            reactivate_company_user(
                actor=self.manager,
                target_user_id=self.employee.pk,
            )

    def test_company_admin_cannot_manage_another_admin(self):
        another_admin = User.objects.create_user(
            username="anotheradmin",
            email="anotheradmin@example.com",
            password="AnotherPassword!2026",
            company=self.company,
            role=User.Role.ADMIN,
        )

        with self.assertRaises(PermissionDenied):
            deactivate_company_user(
                actor=self.company_admin,
                target_user_id=another_admin.pk,
            )

    def test_cross_company_target_cannot_be_managed(self):
        other_department = Department.objects.create(
            company=self.other_company,
            name="Production",
            code="PROD",
        )

        other_employee = User.objects.create_user(
            username="othercompanyemployee",
            email="othercompany@example.com",
            password="OtherPassword!2026",
            company=self.other_company,
            department=other_department,
            role=User.Role.EMPLOYEE,
        )

        with self.assertRaises(PermissionDenied):
            deactivate_company_user(
                actor=self.company_admin,
                target_user_id=other_employee.pk,
            )

        other_employee.refresh_from_db()

        self.assertTrue(other_employee.is_active)



    def test_role_change_increments_auth_version(self):
        original_version = self.employee.auth_version

        updated = update_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
            changes={"role": User.Role.SUPERVISOR},
        )

        self.assertEqual(
            updated.auth_version,
            original_version + 1,
        )

    def test_department_change_increments_auth_version(self):
        original_version = self.employee.auth_version

        updated = update_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
            changes={"department": self.finance},
        )

        self.assertEqual(
            updated.auth_version,
            original_version + 1,
        )

    def test_deactivation_increments_auth_version(self):
        original_version = self.employee.auth_version

        updated = deactivate_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
        )

        self.assertEqual(
            updated.auth_version,
            original_version + 1,
        )

    def test_reactivation_increments_auth_version(self):
        self.employee.is_active = False
        self.employee.save(update_fields=["is_active"])

        original_version = self.employee.auth_version

        updated = reactivate_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
        )

        self.assertEqual(
            updated.auth_version,
            original_version + 1,
        )


    def test_role_change_increments_auth_version(self):
        original_version = self.employee.auth_version

        updated = update_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
            changes={"role": User.Role.SUPERVISOR},
        )

        self.assertEqual(
            updated.auth_version,
            original_version + 1,
        )

    def test_department_change_increments_auth_version(self):
        original_version = self.employee.auth_version

        updated = update_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
            changes={"department": self.finance},
        )

        self.assertEqual(
            updated.auth_version,
            original_version + 1,
        )

    def test_deactivation_increments_auth_version(self):
        original_version = self.employee.auth_version

        updated = deactivate_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
        )

        self.assertEqual(
            updated.auth_version,
            original_version + 1,
        )

    def test_reactivation_increments_auth_version(self):
        self.employee.is_active = False
        self.employee.save(update_fields=["is_active"])

        original_version = self.employee.auth_version

        updated = reactivate_company_user(
            actor=self.company_admin,
            target_user_id=self.employee.pk,
        )


        self.assertEqual(
            updated.auth_version,
            original_version + 1,
        )
