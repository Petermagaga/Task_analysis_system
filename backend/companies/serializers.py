
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import serializers

from .models import Company,Department


User = get_user_model()


class CompanyProvisioningDetailsSerializer(serializers.Serializer):

    name = serializers.CharField(max_length=200)

    code = serializers.CharField(max_length=50)

    email = serializers.EmailField(
        required=False,
        allow_blank=True,
    )

    phone = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )

    address = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    timezone = serializers.CharField(
        max_length=64,
        required=False,
        default="Africa/Nairobi",
    )

    def validate_code(self, value):
        code = value.strip().upper()

        if Company.objects.filter(code__iexact=code).exists():
            raise serializers.ValidationError(
                "A company with this code already exists."
            )

        return code

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise serializers.ValidationError(
                "Enter a valid IANA timezone."
            )

        return value


class InitialCompanyAdminSerializer(serializers.Serializer):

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

    password = serializers.CharField(
        write_only=True,
        min_length=12,
        trim_whitespace=False,
    )

    def validate_username(self, value):
        username = value.strip()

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
                "password": exc.messages
            })

        return attrs


class ExistingCompanyAdminProvisioningSerializer(
    serializers.Serializer
):
    company_id = serializers.UUIDField()

    initial_admin = InitialCompanyAdminSerializer()

    def validate_company_id(self, value):
        try:
            company = Company.objects.get(pk=value)
        except Company.DoesNotExist:
            raise serializers.ValidationError(
                "The requested company does not exist."
            )

        if not company.is_active:
            raise serializers.ValidationError(
                "Cannot provision an administrator for an inactive company."
            )

        return value

class CompanyProvisioningSerializer(serializers.Serializer):

    company = CompanyProvisioningDetailsSerializer()

    initial_admin = InitialCompanyAdminSerializer()


class CompanyProvisioningResponseSerializer(serializers.ModelSerializer):

    class Meta:
        model = Company
        fields = [
            "id",
            "name",
            "code",
            "email",
            "phone",
            "address",
            "timezone",
            "is_active",
            "created_at",
        ]
        read_only_fields = fields


class InitialAdminResponseSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "company",
            "role",
            "must_change_password",
        ]
        read_only_fields = fields


class DepartmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Department

        fields = [
            "id",
            "name",
            "code",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Department name cannot be empty."
            )

        return value

    def validate_code(self, value):
        code = value.strip().upper()

        if not code:
            raise serializers.ValidationError(
                "Department code cannot be empty."
            )

        company = self.context["request"].user.company

        duplicate_exists = Department.objects.filter(
            company=company,
            code__iexact=code,
        ).exists()

        if duplicate_exists:
            raise serializers.ValidationError(
                "This department code already exists in your company."
            )

        return code
    
    