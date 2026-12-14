
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from companies.models import Company

from accounts.services import change_own_password


User = get_user_model()


class ChangeOwnPasswordTests(TestCase):

    def setUp(self):
        self.company = Company.objects.create(
            name="Example Industries",
            code="EXAMPLE",
        )

        self.employee = User.objects.create_user(
            username="employee001",
            email="employee@example.com",
            password="OldPassword!2026",
            company=self.company,
            role=User.Role.EMPLOYEE,
            must_change_password=True,
        )

    def test_user_can_change_own_password(self):
        updated = change_own_password(
            actor=self.employee,
            current_password="OldPassword!2026",
            new_password="NewSecurePassword!2026",
        )

        self.assertTrue(
            updated.check_password("NewSecurePassword!2026")
        )
        self.assertFalse(updated.must_change_password)
        self.assertEqual(updated.auth_version, 2)

    def test_incorrect_current_password_is_rejected(self):
        with self.assertRaises(ValidationError):
            change_own_password(
                actor=self.employee,
                current_password="WrongPassword!2026",
                new_password="NewSecurePassword!2026",
            )

        self.employee.refresh_from_db()

        self.assertTrue(
            self.employee.check_password("OldPassword!2026")
        )
        self.assertEqual(self.employee.auth_version, 1)

    def test_same_password_is_rejected(self):
        with self.assertRaises(ValidationError):
            change_own_password(
                actor=self.employee,
                current_password="OldPassword!2026",
                new_password="OldPassword!2026",
            )

    def test_weak_new_password_is_rejected(self):
        with self.assertRaises(ValidationError):
            change_own_password(
                actor=self.employee,
                current_password="OldPassword!2026",
                new_password="12345678",
            )

    def test_successful_change_invalidates_previous_version(self):
        old_version = self.employee.auth_version

        updated = change_own_password(
            actor=self.employee,
            current_password="OldPassword!2026",
            new_password="NewSecurePassword!2026",
        )

        self.assertEqual(
            updated.auth_version,
            old_version + 1,
        )

    def test_inactive_account_cannot_change_password(self):
        self.employee.is_active = False
        self.employee.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            change_own_password(
                actor=self.employee,
                current_password="OldPassword!2026",
                new_password="NewSecurePassword!2026",
            )


    def test_stale_account_session_cannot_change_password(self):
        from django.db import transaction

        stale_actor = User.objects.get(pk=self.employee.pk)

        self.employee.auth_version += 1
        self.employee.save(update_fields=["auth_version"])

        with self.assertRaises(PermissionDenied):
            change_own_password(
                actor=stale_actor,
                current_password="OldPassword!2026",
                new_password="NewSecurePassword!2026",
            )
