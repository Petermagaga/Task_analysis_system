
from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from companies.models import Company, Department, WorkItem,WorkExecution,Outcome


class WorkItemAPITests(APITestCase):
    def setUp(self):
        # Create the first company and its department.
        self.company = Company.objects.create(
            name="API Test Company",
            code="APITEST",
        )

        self.department = Department.objects.create(
            company=self.company,
            name="Production",
            code="APIPROD",
        )

        # Create a second department for permission tests.
        self.other_department = Department.objects.create(
            company=self.company,
            name="Finance",
            code="APIFIN",
        )

        # Create the first employee.
        self.employee = User.objects.create_user(
            username="api_employee_one",
            email="api_employee_one@example.com",
            password="Test-Only-Password-123!",
            company=self.company,
            department=self.department,
            role="EMPLOYEE",
        )

        # Create another employee in the same department.
        self.other_employee = User.objects.create_user(
            username="api_employee_two",
            email="api_employee_two@example.com",
            password="Another-Test-Password-456!",
            company=self.company,
            department=self.department,
            role="EMPLOYEE",
        )

        # Authenticate using JWT access tokens.
        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {self.get_access_token(self.employee)}"
            )
        )

        self.url = "/api/work-items/"


    @staticmethod
    def get_access_token(user):
        refresh = RefreshToken.for_user(user)

        # Include the account's current authentication version.
        refresh["auth_version"] = user.auth_version

        return str(refresh.access_token)

    def valid_payload(self, **overrides):
        payload = {
            "department": str(self.department.id),
            "title": "Repair stitching machine",
            "description": "Inspect and repair the stitching machine.",
            "work_type": "TASK",
            "planned_at": (
                timezone.now() + timedelta(days=1)
            ).isoformat(),
        }
        payload.update(overrides)
        return payload

    def create_test_work_item(self, **overrides):
        data = {
            "company": self.company,
            "department": self.department,
            "owner": self.employee,
            "title": "Test work item",
            "work_type": "TASK",
            "planned_at": timezone.now() + timedelta(days=1),
        }
        data.update(overrides)
        return WorkItem.objects.create(**data)

    def create_test_outcome(self, work_item):
        return Outcome.objects.create(
            company=self.company,
            work_item=work_item,
            employee=self.employee,
            description="Completed the assigned inspection.",
        )

    def create_test_execution(
        self,
        work_item,
        employee=None,
        ended=True,
    ):
        started_at = timezone.now() - timedelta(minutes=10)

        return WorkExecution.objects.create(
            company=work_item.company,
            work_item=work_item,
            employee=employee or self.employee,
            started_at=started_at,
            ended_at=timezone.now() if ended else None,
            notes="Test execution",
        )

    def create_other_company_records(self):
        other_company = Company.objects.create(
            name="Other Test Company",
            code="OTHERTEST",
        )

        other_department = Department.objects.create(
            company=other_company,
            name="Operations",
            code="OTHEROPS",
        )

        other_employee = User.objects.create_user(
            username="other_company_employee",
            email="other_company_employee@example.com",
            password="Other-Test-Password-789!",
            company=other_company,
            department=other_department,
            role="EMPLOYEE",
        )

        other_work_item = WorkItem.objects.create(
            company=other_company,
            department=other_department,
            owner=other_employee,
            title="Other company task",
            work_type="TASK",
            planned_at=timezone.now() + timedelta(days=1),
        )

        other_outcome = Outcome.objects.create(
            company=other_company,
            work_item=other_work_item,
            employee=other_employee,
            description="Other company's completed work.",
        )

        other_execution = WorkExecution.objects.create(
            company=other_company,
            work_item=other_work_item,
            employee=other_employee,
            started_at=timezone.now() - timedelta(minutes=10),
            ended_at=timezone.now(),
            notes="Other company's execution",
        )

        return other_outcome, other_execution

    def test_unauthenticated_user_cannot_list_work_items(self):
        self.client.credentials()

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_employee_can_create_work_item(self):
        response = self.client.post(
            self.url,
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        item = WorkItem.objects.get(
            title="Repair stitching machine"
        )

        self.assertEqual(item.company_id, self.company.id)
        self.assertEqual(item.department_id, self.department.id)
        self.assertEqual(item.owner_id, self.employee.id)
        self.assertEqual(item.status, WorkItem.Status.DRAFT)

    def test_employee_cannot_see_another_employees_work_item(self):
        WorkItem.objects.create(
            company=self.company,
            department=self.department,
            owner=self.other_employee,
            title="Other employee task",
            work_type="TASK",
            planned_at=timezone.now() + timedelta(days=1),
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK,)
        self.assertEqual(response.data, [])

    def test_employee_cannot_create_work_for_another_department(self):
        response = self.client.post(
            self.url,
            self.valid_payload(
                department=str(self.other_department.id)
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        work_item = WorkItem.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(
            work_item.department_id,
            self.employee.department_id,
        )

        self.assertNotEqual(
            work_item.department_id,
            self.other_department.id,
        )

    def test_owner_cannot_be_changed_by_submitting_another_user_id(self):
        payload = self.valid_payload()
        payload["owner"] = str(self.other_employee.id)

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        item = WorkItem.objects.get(
            title="Repair stitching machine"
        )

        self.assertEqual(item.owner_id, self.employee.id)
        self.assertNotEqual(item.owner_id, self.other_employee.id)

    def test_due_date_cannot_be_before_planned_time(self):
        planned_at = timezone.now() + timedelta(days=2)
        due_at = planned_at - timedelta(hours=1)

        response = self.client.post(
            self.url,
            self.valid_payload(
                planned_at=planned_at.isoformat(),
                due_at=due_at.isoformat(),
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("due_at", response.data)

    def test_employee_can_attach_execution_to_outcome(self):
        work_item = self.create_test_work_item()
        outcome = self.create_test_outcome(work_item)
        execution = self.create_test_execution(work_item)

        url = f"/api/work-items/outcomes/{outcome.id}/executions/"

        response = self.client.post(
            url,
            {"execution_id": str(execution.id)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        outcome.refresh_from_db()

        self.assertTrue(
            outcome.executions.filter(id=execution.id).exists()
        )

    def test_employee_cannot_attach_execution_from_another_work_item(self):
        work_item = self.create_test_work_item()
        another_work_item = self.create_test_work_item(
            title="Another work item"
        )

        outcome = self.create_test_outcome(work_item)
        execution = self.create_test_execution(another_work_item)

        url = f"/api/work-items/outcomes/{outcome.id}/executions/"

        response = self.client.post(
            url,
            {"execution_id": str(execution.id)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

    def test_employee_cannot_attach_another_employees_execution(self):
        work_item = self.create_test_work_item()
        outcome = self.create_test_outcome(work_item)

        execution = self.create_test_execution(
            work_item,
            employee=self.other_employee,
        )

        url = f"/api/work-items/outcomes/{outcome.id}/executions/"

        response = self.client.post(
            url,
            {"execution_id": str(execution.id)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
            response.data,
        )

    def test_employee_cannot_attach_an_open_execution(self):
        work_item = self.create_test_work_item()
        outcome = self.create_test_outcome(work_item)

        execution = self.create_test_execution(
            work_item,
            ended=False,
        )

        url = f"/api/work-items/outcomes/{outcome.id}/executions/"

        response = self.client.post(
            url,
            {"execution_id": str(execution.id)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

    def test_attaching_same_execution_twice_does_not_duplicate_it(self):
        work_item = self.create_test_work_item()
        outcome = self.create_test_outcome(work_item)
        execution = self.create_test_execution(work_item)

        url = f"/api/work-items/outcomes/{outcome.id}/executions/"

        payload = {"execution_id": str(execution.id)}

        first_response = self.client.post(
            url,
            payload,
            format="json",
        )

        second_response = self.client.post(
            url,
            payload,
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(outcome.executions.count(), 1)



    def test_employee_cannot_access_another_company_outcome(self):
        other_outcome, other_execution = (
            self.create_other_company_records()
        )

        url = (
            f"/api/work-items/outcomes/"
            f"{other_outcome.id}/executions/"
        )

        response = self.client.post(
            url,
            {"execution_id": str(other_execution.id)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_employee_cannot_attach_another_company_execution(self):
        other_outcome, other_execution = (
            self.create_other_company_records()
        )

        own_work_item = self.create_test_work_item()
        own_outcome = self.create_test_outcome(own_work_item)

        url = (
            f"/api/work-items/outcomes/"
            f"{own_outcome.id}/executions/"
        )

        response = self.client.post(
            url,
            {"execution_id": str(other_execution.id)},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_one_execution_can_support_multiple_outcomes(self):
        work_item = self.create_test_work_item()

        first_outcome = self.create_test_outcome(work_item)
        second_outcome = Outcome.objects.create(
            company=self.company,
            work_item=work_item,
            employee=self.employee,
            description="Replaced the worn drive belt.",
        )

        execution = self.create_test_execution(work_item)

        first_url = (
            f"/api/work-items/outcomes/"
            f"{first_outcome.id}/executions/"
        )
        second_url = (
            f"/api/work-items/outcomes/"
            f"{second_outcome.id}/executions/"
        )

        payload = {"execution_id": str(execution.id)}

        first_response = self.client.post(
            first_url,
            payload,
            format="json",
        )
        second_response = self.client.post(
            second_url,
            payload,
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
            first_response.data,
        )
        self.assertEqual(
            second_response.status_code,
            status.HTTP_200_OK,
            second_response.data,
        )

        first_outcome.refresh_from_db()
        second_outcome.refresh_from_db()

        self.assertTrue(
            first_outcome.executions.filter(id=execution.id).exists()
        )
        self.assertTrue(
            second_outcome.executions.filter(id=execution.id).exists()
        )
        self.assertEqual(execution.outcomes.count(), 2)

    def test_employee_can_start_execution(self):
        work_item = self.create_test_work_item(
            status=WorkItem.Status.PLANNED
        )

        url = (
            f"/api/work-items/{work_item.id}/executions/start/"
        )

        response = self.client.post(
            url,
            {"notes": "Beginning machine inspection."},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        execution = WorkExecution.objects.get(
            work_item=work_item,
            employee=self.employee,
        )

        self.assertIsNone(execution.ended_at)
        self.assertEqual(
            execution.notes,
            "Beginning machine inspection.",
        )

        work_item.refresh_from_db()

        self.assertEqual(
            work_item.status,
            WorkItem.Status.IN_PROGRESS,
        )

    def test_employee_cannot_start_second_active_execution(self):
        first_work_item = self.create_test_work_item(
            status=WorkItem.Status.PLANNED
        )

        second_work_item = self.create_test_work_item(
            title="Update warehouse inventory",
            status=WorkItem.Status.PLANNED,
        )

        first_url = (
            f"/api/work-items/{first_work_item.id}/executions/start/"
        )

        second_url = (
            f"/api/work-items/{second_work_item.id}/executions/start/"
        )

        first_response = self.client.post(
            first_url,
            {"notes": "Starting first task."},
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
            first_response.data,
        )

        second_response = self.client.post(
            second_url,
            {"notes": "Starting second task."},
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_400_BAD_REQUEST,
            second_response.data,
        )

        self.assertEqual(
            WorkExecution.objects.filter(
                employee=self.employee,
                ended_at__isnull=True,
            ).count(),
            1,
        )

    def test_employee_can_restart_after_stopping_execution(self):
        work_item = self.create_test_work_item(
            status=WorkItem.Status.PLANNED
        )

        start_url = (
            f"/api/work-items/{work_item.id}/executions/start/"
        )

        first_response = self.client.post(
            start_url,
            {"notes": "First inspection."},
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
            first_response.data,
        )

        first_execution_id = first_response.data["id"]

        stop_url = (
            f"/api/work-items/executions/"
            f"{first_execution_id}/stop/"
        )

        stop_response = self.client.post(
            stop_url,
            {},
            format="json",
        )

        self.assertEqual(
            stop_response.status_code,
            status.HTTP_200_OK,
            stop_response.data,
        )

        start_again_response = self.client.post(
            start_url,
            {"notes": "Continuing with another execution."},
            format="json",
        )

        self.assertEqual(
            start_again_response.status_code,
            status.HTTP_201_CREATED,
            start_again_response.data,
        )

        self.assertEqual(
            WorkExecution.objects.filter(
                employee=self.employee,
                ended_at__isnull=True,
            ).count(),
            1,
        )

        self.assertEqual(
            WorkExecution.objects.filter(
                employee=self.employee,
            ).count(),
            2,
        )