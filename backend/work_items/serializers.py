
from rest_framework import serializers

from companies.models import WorkItem,WorkExecution,Outcome


class WorkItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkItem
        fields = [
            "id",
            "department",
            "title",
            "description",
            "work_type",
            "planned_at",
            "due_at",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "department",
            "status",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        request = self.context.get("request")

        if request is not None:
            user = request.user

            if user.department_id is None:
                raise serializers.ValidationError({
                    "department": (
                        "Your account must have a department before "
                        "you can create a work item."
                    )
                })

            department = user.department

            if department.company_id != user.company_id:
                raise serializers.ValidationError({
                    "department": (
                        "Your department must belong to your company."
                    )
                })

            if not department.is_active:
                raise serializers.ValidationError({
                    "department": (
                        "You cannot create work in an inactive department."
                    )
                })

        planned_at = attrs.get("planned_at")
        due_at = attrs.get("due_at")

        if (
            planned_at is not None
            and due_at is not None
            and due_at < planned_at
        ):
            raise serializers.ValidationError({
                "due_at": (
                    "Due date and time cannot be earlier "
                    "than the planned time."
                )
            })

        return attrs

    def to_internal_value(self, data):
        if "department" in data:
            raise serializers.ValidationError({
                "department": (
                    "Department is assigned automatically "
                    "from your account."
                )
            })

        return super().to_internal_value(data)
    
class WorkExecutionSerializer(serializers.ModelSerializer):
    duration_seconds=serializers.SerializerMethodField()

    class Meta:
        model=WorkExecution
        fields=[
            'id',
            "work_item",
            "employee",
            "started_at",
            "ended_at",
            "notes",
            "duration_seconds",
            "created_at",
            "updated_at",
        ]
        read_only_fields=[
            "id",
            "work_item",
            "employee",
            "started_at",
            "ended_at",
            "duration_seconds",
            "created_at",
            "updated_at",
        ]
    def get_duration_seconds(self,obj):
        duration=obj.duration
        if duration is None:
            return None

        return int(duration.total_seconds())


class OutcomeSerializer(serializers.ModelSerializer):
    executions=serializers.PrimaryKeyRelatedField(
        many=True,read_only=True,)

    class Meta:
        model=Outcome
        fields=[
            "id",
            "work_item",
            "employee",
            "description",
            "is_confirmed",
            "confirmed_at",
            "executions",
            "created_at",
        ]

        read_only_fields =[
            "id",
            "work_item",
            "employee",
            "is_confirmed",
            "confirmed_at",
            "executions",
            "created_at",
            "updated_at",
        ]
