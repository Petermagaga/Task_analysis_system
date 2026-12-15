
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import serializers
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from companies.models import Department


User = get_user_model()


class CompanyUserCreateSerializer(serializers.Serializer):
    """
    Input serializer for company user provisioning.

    Company membership, creator and privilege flags are never
    accepted as trusted client-controlled fields.
    """

    username = serializers.CharField(max_length=150)

    email = serializers.EmailField()

    first_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    last_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    employee_number = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )

    position = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    phone = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )

    role = serializers.ChoiceField(
        choices=User.Role.choices,
    )

    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.none(),
    )

    password = serializers.CharField(
        write_only=True,
        min_length=12,
        max_length=128,
        trim_whitespace=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        request = self.context.get("request")

        if request and request.user.is_authenticated:
            self.fields["department"].queryset = (
                Department.objects.filter(
                    company_id=request.user.company_id,
                    is_active=True,
                )
            )

    def validate_username(self, value):
        username = User.normalize_username(value.strip())

        if User.objects.filter(username__iexact=username).exists():
            raise serializers.ValidationError(
                "This username is already registered."
            )

        return username

    def validate_email(self, value):
        email = value.strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "This email address is already registered."
            )

        return email

    def validate(self, attrs):
        candidate = User(
            username=attrs["username"],
            email=attrs["email"],
            first_name=attrs.get("first_name", ""),
            last_name=attrs.get("last_name", ""),
        )

        try:
            validate_password(
                attrs["password"],
                user=candidate,
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError({
                "password": exc.messages,
            }) from exc

        return attrs


class CompanyUserReadSerializer(serializers.ModelSerializer):
    """
    Safe representation of a company user.

    Password and authentication secrets are never serialized.
    """

    department_id = serializers.UUIDField(
        read_only=True,
        allow_null=True,
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )

    created_by_username = serializers.CharField(
        source="created_by.username",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = User

        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "employee_number",
            "position",
            "phone",
            "role",
            "department_id",
            "department_name",
            "is_active",
            "must_change_password",
            "created_by_username",
            "created_at",
        ]

        read_only_fields = fields


class CompanyUserUpdateSerializer(serializers.Serializer):
    """
    Partial updates for existing company users.

    Actual role and field permissions are enforced by the service.
    """

    first_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    last_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    email = serializers.EmailField(required=False)

    employee_number = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )

    position = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    phone = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )

    role = serializers.ChoiceField(
        choices=[
            choice for choice in User.Role.choices
            if choice[0] != User.Role.ADMIN
        ],
        required=False,
    )

    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.none(),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        request = self.context.get("request")

        if request and request.user.is_authenticated:
            self.fields["department"].queryset = (
                Department.objects.filter(
                    company_id=request.user.company_id,
                    is_active=True,
                )
            )

    def validate_email(self, value):
        return value.strip().lower()

class CurrentUserProfileSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
        allow_null=True,
    )
    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )

    company_id = serializers.IntegerField(
        read_only=True, allow_null=True)
    department_id = serializers.IntegerField(
        read_only=True, allow_null=True)
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "employee_number",
            "role",
            "position",
            "phone",
            "company_id",
            "company_name",
            "department_id",
            "department_name",
            "must_change_password",
        ]
        read_only_fields = fields


class ChangeOwnPasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=128,
    )
    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        min_length=12,
        max_length=128,
    )

    def validate_new_password(self, value):
        user = self.context["request"].user

        try:
            validate_password(value, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc

        return value