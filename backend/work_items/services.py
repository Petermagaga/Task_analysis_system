from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import PermissionDenied,ValidationError
from companies.models import WorkExecution,Outcome,WorkItem,Company, Department
from django.contrib.auth import get_user_model


User = get_user_model()
STATUS_TRANSITIONS = {
    "DRAFT": {
        "PLANNED",
        "CANCELLED",
    },

    "PLANNED": {
        "IN_PROGRESS",
        "DEFERRED",
        "CANCELLED",
    },

    "IN_PROGRESS": {
        "PARTIALLY_COMPLETED",
        "COMPLETED",
        "BLOCKED",
        "DEFERRED",
        "CANCELLED",
    },

    "PARTIALLY_COMPLETED": {
        "IN_PROGRESS",
        "COMPLETED",
        "BLOCKED",
        "DEFERRED",
        "CANCELLED",
    },

    "BLOCKED": {
        "IN_PROGRESS",
        "DEFERRED",
        "CANCELLED",
    },

    "DEFERRED": {
        "PLANNED",
        "CANCELLED",
    },

    "COMPLETED": {
        "REVIEWED",
    },

    "REVIEWED": {
        "ARCHIVED",
    },

    "CANCELLED": set(),

    "ARCHIVED": set(),
}



@transaction.atomic
def transition_work_item(work_item, new_status):
    current_status = work_item.status

    allowed_statuses = STATUS_TRANSITIONS.get(
        current_status,
        set(),
    )

    # Step 1: Validate the requested transition.
    if new_status not in allowed_statuses:
        raise ValidationError(
            {
                "status": (
                    f"Cannot transition work item from "
                    f"{current_status} to {new_status}."
                )
            }
        )

    # Step 2: Require a confirmed outcome before completion.
    if new_status == "COMPLETED":
        has_confirmed_outcome = (
            work_item.outcomes.filter(
                is_confirmed=True,
            ).exists()
        )

        if not has_confirmed_outcome:
            raise ValidationError(
                {
                    "status": (
                        "A work item cannot be completed "
                        "without at least one confirmed outcome."
                    )
                }
            )

        # Step 3: Reject completion if an execution is still active.
        has_active_execution = WorkExecution.objects.filter(
            work_item=work_item,
            ended_at__isnull=True,
        ).exists()

        if has_active_execution:
            raise ValidationError(
                {
                    "status": (
                        "A work item cannot be completed while "
                        "an execution is still active. "
                        "Stop all executions first."
                    )
                }
            )

    # Step 4: Save only after all validations succeed.
    work_item.status = new_status
    work_item.save(
        update_fields=["status", "updated_at"]
    )

    return work_item

@transaction.atomic
def start_execution(work_item, employee, started_at=None, notes=""):
    # 1. Employee and work item must belong to the same company.
    if work_item.company_id != employee.company_id:
        raise ValidationError({
            "employee": (
                "Employee must belong to the same company "
                "as the work item."
            )
        })

    # 2. Validate the work item status.
    allowed_statuses = {
        "PLANNED",
        "IN_PROGRESS",
        "PARTIALLY_COMPLETED",
        "BLOCKED",
    }

    if work_item.status not in allowed_statuses:
        raise ValidationError({
            "status": (
                f"Cannot start execution for a work item "
                f"with status {work_item.status}."
            )
        })

    # 3. Enforce one active execution per employee.
    has_active_execution = WorkExecution.objects.filter(
        employee=employee,
        ended_at__isnull=True,
    ).exists()

    if has_active_execution:
        raise ValidationError({
            "employee": (
                "Employee already has an active execution. "
                "Stop it before starting another execution."
            )
        })

    # 4. Set the execution start time.
    if started_at is None:
        started_at = timezone.now()

    # 5. Create the execution.
    execution = WorkExecution(
        company=work_item.company,
        work_item=work_item,
        employee=employee,
        started_at=started_at,
        notes=notes,
    )

    execution.full_clean()
    execution.save()

    # 6. Move the work item into IN_PROGRESS if necessary.
    if work_item.status != "IN_PROGRESS":
        transition_work_item(work_item, "IN_PROGRESS")

    return execution


@transaction.atomic
def stop_execution(execution,ended_at=None,):

    if execution.ended_at is not None:
        raise ValidationError(
            {
                "ended_at":(
                    "This execution has already been stopped."
                )
            }
        )
    if ended_at is None:
        ended_at=timezone.now()

    if ended_at<execution.started_at:
        raise ValidationError(
            {
                "ended_at":(
                    "End time cannot be earlier than"
                    "start time"
                )
            }
        )
    execution.ended_at=ended_at
    execution.full_clean()
    execution.save(
        update_fields=[
            "ended_at",
            "updated_at"
        ]
    )
    return execution

@transaction.atomic
def create_outcome(work_item,employee,description,):
    if work_item.company_id !=employee.company_id:
        raise ValidationError(
            {
                "employee":(
                    "Employee must belong to the same company "
                    "as the work item."
                )
            }
        )
    if not description or not description.strip():
        raise ValidationError(
            {
                "Description":(
                    "Outcome description cannot be empty."
                )
            }
        )
    outcome=Outcome(
        company=work_item.company,
        work_item=work_item,
        employee=employee,
        description=description.strip(),
    )

    outcome.full_clean()
    outcome.save()

    return outcome


@transaction.atomic
def confirm_outcome(outcome,confirmed_at=None,):
    if outcome.is_confirmed:
        raise ValidationError(
            {
                "is_confirmed":("This outcome has already been confirmed.")
            }
        )
    if confirmed_at is None:
        confirmed_at=timezone.now()

    outcome.is_confirmed=True
    outcome.confirmed_at=confirmed_at

    outcome.full_clean()

    outcome.save(
        update_fields=[
            "is_confirmed",
            "confirmed_at",
            "updated_at",
        ]
    )
    return outcome


@transaction.atomic
def attach_execution_to_outcome(outcome, execution):

    if outcome.company_id != execution.company_id:
        raise ValidationError({
            "execution": (
                "Execution must belong to the same "
                "company as the outcome."
            )
        })

    if outcome.work_item_id != execution.work_item_id:
        raise ValidationError({
            "execution": (
                "Execution must belong to the same "
                "work item as the outcome."
            )
        })

    if outcome.employee_id != execution.employee_id:
        raise ValidationError({
            "execution": (
                "Execution and outcome must belong "
                "to the same employee."
            )
        })

    if execution.ended_at is None:
        raise ValidationError({
            "execution": (
                "An execution must be stopped before "
                "it can be attached to an outcome."
            )
        })

    outcome.executions.add(execution)

    return outcome


@transaction.atomic
def start_execution(work_item, employee, started_at=None, notes=""):
    """
    Start an execution while protecting employee account state.

    Lock order:
        1. Employee account
        2. Work item

    Account deactivation and other account lifecycle operations
    must lock the employee first as well.
    """

    # 1. Lock and refresh the employee account.
    try:
        employee = User.objects.select_for_update().get(
            pk=employee.pk
        )
    except User.DoesNotExist:
        raise ValidationError({
            "employee": "Employee account no longer exists."
        })

    # 2. An inactive account cannot start new executions.
    if not employee.is_active:
        raise ValidationError({
            "employee": "Inactive employees cannot start executions."
        })

    # 3. The company must still be active.
    if not employee.company_id or not employee.company.is_active:
        raise ValidationError({
            "employee": "Employee's company is not active."
        })

    # 4. Lock and refresh the work item.
    try:
        work_item = WorkItem.objects.select_for_update().get(
            pk=work_item.pk
        )
    except WorkItem.DoesNotExist:
        raise ValidationError({
            "work_item": "Work item no longer exists."
        })

    # 5. Employee and work item must belong to the same company.
    if work_item.company_id != employee.company_id:
        raise ValidationError({
            "employee": (
                "Employee must belong to the same company "
                "as the work item."
            )
        })

    # 6. Validate work item status.
    allowed_statuses = {
        "PLANNED",
        "IN_PROGRESS",
        "PARTIALLY_COMPLETED",
        "BLOCKED",
    }

    if work_item.status not in allowed_statuses:
        raise ValidationError({
            "status": (
                f"Cannot start execution for a work item "
                f"with status {work_item.status}."
            )
        })

    # 7. Enforce one active execution per employee.
    has_active_execution = WorkExecution.objects.filter(
        employee=employee,
        ended_at__isnull=True,
    ).exists()

    if has_active_execution:
        raise ValidationError({
            "employee": (
                "Employee already has an active execution. "
                "Stop it before starting another execution."
            )
        })

    # 8. Set execution start time.
    if started_at is None:
        started_at = timezone.now()

    # 9. Create execution.
    execution = WorkExecution(
        company_id=employee.company_id,
        work_item=work_item,
        employee=employee,
        started_at=started_at,
        notes=notes,
    )

    execution.full_clean()
    execution.save()

    # 10. Transition work item when necessary.
    if work_item.status != "IN_PROGRESS":
        transition_work_item(work_item, "IN_PROGRESS")

    return execution



COMPANY_ADMIN_EDITABLE_FIELDS = {
    "first_name",
    "last_name",
    "email",
    "employee_number",
    "position",
    "phone",
    "role",
    "department",
}

MANAGER_EDITABLE_FIELDS = {
    "first_name",
    "last_name",
    "position",
    "phone",
}


def _lock_company_actor(*, actor, allowed_roles):
    """
    Refresh and lock the requesting company user.

    Also locks the company so that account lifecycle operations
    can safely coordinate company-level administrative checks.
    """

    if not actor or not actor.is_authenticated:
        raise PermissionDenied("Authentication is required.")

    try:
        locked_actor = User.objects.select_for_update().get(
            pk=actor.pk
        )
    except User.DoesNotExist:
        raise PermissionDenied("The requesting account is unavailable.")

    if (
        not locked_actor.is_active
        or locked_actor.is_superuser
        or not locked_actor.company_id
    ):
        raise PermissionDenied("An active company account is required.")

    if locked_actor.role not in allowed_roles:
        raise PermissionDenied(
            "You are not permitted to perform this operation."
        )

    company = Company.objects.select_for_update().filter(
        pk=locked_actor.company_id,
        is_active=True,
    ).first()

    if company is None:
        raise PermissionDenied("The company is not active.")

    return locked_actor, company


def _lock_company_target(*, target_user_id, company):
    """
    Retrieve and lock a user inside the actor's company.

    Deliberately does not expose users from other companies.
    """

    target = User.objects.select_for_update().filter(
        pk=target_user_id,
        company_id=company.pk,
        is_superuser=False,
    ).first()

    if target is None:
        raise PermissionDenied(
            "This user is not available in your company."
        )

    return target


def _ensure_target_manageable(*, actor, target):
    """
    Apply role-specific target account restrictions.
    """

    if actor.pk == target.pk:
        raise PermissionDenied(
            "You cannot manage your own account through this operation."
        )

    # Company administrators cannot manage other company ADMIN accounts.
    if target.role == User.Role.ADMIN:
        raise PermissionDenied(
            "Company administrator accounts are managed separately."
        )

    if actor.role == User.Role.ADMIN:
        return

    if actor.role == User.Role.MANAGER:
        if (
            target.role != User.Role.EMPLOYEE
            or target.department_id != actor.department_id
        ):
            raise PermissionDenied(
                "Managers can manage employees only within their department."
            )

        return

    raise PermissionDenied(
        "You are not permitted to manage this account."
    )


def _has_active_execution(employee):
    return WorkExecution.objects.filter(
        employee_id=employee.pk,
        ended_at__isnull=True,
    ).exists()


@transaction.atomic
def update_company_user(*, actor, target_user_id, changes):
    """
    Update a company user.

    ADMIN:
        Can update employee, supervisor and manager profiles.
        Can change their role and department.

    MANAGER:
        Can update limited profile fields of employees
        in their own department.

    Role or department changes are blocked while an execution
    is active.
    """

    actor, company = _lock_company_actor(
        actor=actor,
        allowed_roles={
            User.Role.ADMIN,
            User.Role.MANAGER,
        },
    )

    target = _lock_company_target(
        target_user_id=target_user_id,
        company=company,
    )

    _ensure_target_manageable(
        actor=actor,
        target=target,
    )

    if not changes:
        raise ValidationError({
            "detail": "At least one field must be supplied."
        })

    changes = dict(changes)

    if actor.role == User.Role.ADMIN:
        allowed_fields = COMPANY_ADMIN_EDITABLE_FIELDS
    else:
        allowed_fields = MANAGER_EDITABLE_FIELDS

    unexpected_fields = set(changes) - allowed_fields

    if unexpected_fields:
        raise PermissionDenied(
            "You are not permitted to modify one or more supplied fields."
        )

    # Validate requested role changes.
    if "role" in changes:
        if changes["role"] not in COMPANY_ADMIN_ALLOWED_ROLES:
            raise PermissionDenied(
                "This role cannot be assigned through company user management."
            )

    # Department reassignment must remain inside the same company.
    if "department" in changes:
        supplied_department = changes["department"]

        department = Department.objects.select_for_update().filter(
            pk=supplied_department.pk,
            company=company,
            is_active=True,
        ).first()

        if department is None:
            raise ValidationError({
                "department": (
                    "Select an active department in your company."
                )
            })

        changes["department"] = department

    # Prevent identity changes that could compromise historical ownership.
    if "email" in changes:
        email = User.objects.normalize_email(
            changes["email"].strip()
        ).lower()

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=target.pk).exists():
            raise ValidationError({
                "email": "This email address is already registered."
            })

        changes["email"] = email

    # Changes affecting operational responsibility require no active execution.
    responsibility_changed = (
        "role" in changes or "department" in changes
    )

    if responsibility_changed and _has_active_execution(target):
        raise ValidationError({
            "detail": (
                "Role and department changes are not permitted "
                "while the employee has an active execution. "
                "Stop the execution first."
            )
        })

    for field, value in changes.items():
        setattr(target, field, value)

    target.full_clean()

    update_fields = sorted(set(changes) | {"updated_at"})

    target.save(update_fields=update_fields)

    return target


@transaction.atomic
def deactivate_company_user(*, actor, target_user_id):
    """
    Deactivate an employee, supervisor or manager.

    Permanent deletion is deliberately not supported.

    An account cannot be deactivated while an execution is active.
    """

    actor, company = _lock_company_actor(
        actor=actor,
        allowed_roles={
            User.Role.ADMIN,
            User.Role.MANAGER,
        },
    )

    target = _lock_company_target(
        target_user_id=target_user_id,
        company=company,
    )

    _ensure_target_manageable(
        actor=actor,
        target=target,
    )

    if not target.is_active:
        raise ValidationError({
            "detail": "This account is already inactive."
        })

    if _has_active_execution(target):
        raise ValidationError({
            "detail": (
                "This account cannot be deactivated while an execution "
                "is active. Stop the execution first."
            )
        })

    target.is_active = False

    target.save(
        update_fields=[
            "is_active",
            "updated_at",
        ]
    )

    return target


@transaction.atomic
def reactivate_company_user(*, actor, target_user_id):
    """
    Reactivate an inactive employee, supervisor or manager.

    Reactivation is reserved for company administrators.
    A new password change is required after reactivation.
    """

    actor, company = _lock_company_actor(
        actor=actor,
        allowed_roles={
            User.Role.ADMIN,
        },
    )

    target = _lock_company_target(
        target_user_id=target_user_id,
        company=company,
    )

    _ensure_target_manageable(
        actor=actor,
        target=target,
    )

    if target.is_active:
        raise ValidationError({
            "detail": "This account is already active."
        })

    if not target.department_id or not Department.objects.filter(
        pk=target.department_id,
        company=company,
        is_active=True,
    ).exists():
        raise ValidationError({
            "department": (
                "The employee must be assigned to an active department "
                "before reactivation."
            )
        })

    if _has_active_execution(target):
        raise ValidationError({
            "detail": (
                "This account has an active execution and cannot "
                "be reactivated until it is resolved."
            )
        })

    target.is_active = True
    target.must_change_password = True

    target.save(
        update_fields=[
            "is_active",
            "must_change_password",
            "updated_at",
        ]
    )

    return target
