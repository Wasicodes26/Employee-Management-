from collections.abc import Mapping

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from .models import Employee

User = get_user_model()


class EmployeeSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Employee
        fields = [
            "id", "employee_id", "username", "email", "first_name", "last_name",
            "phone", "address", "date_of_birth", "joining_date", "salary",
            "department", "position", "status", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, data):
        department = data.get("department", getattr(self.instance, "department", None))
        position = data.get("position", getattr(self.instance, "position", None))

        if position and department and position.department != department:
            raise serializers.ValidationError(
                "This position does not belong to the chosen department."
            )
        return data

    @transaction.atomic
    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        user_fields = []
        for field in ("first_name", "last_name"):
            if field in validated_data and getattr(instance.user, field) != validated_data[field]:
                setattr(instance.user, field, validated_data[field])
                user_fields.append(field)
        if user_fields:
            instance.user.save(update_fields=user_fields)
        return instance


class EmployeeCreateSerializer(EmployeeSerializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    date_of_birth = serializers.DateField()

    class Meta(EmployeeSerializer.Meta):
        fields = [
            "id", "username", "email", "password", "employee_id", "first_name",
            "last_name", "phone", "address", "date_of_birth", "joining_date",
            "salary", "department", "position", "status", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "status", "created_at", "updated_at"]

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already registered.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email address is already registered.")
        return value

    def validate_employee_id(self, value):
        if Employee.objects.filter(employee_id__iexact=value).exists():
            raise serializers.ValidationError("This employee ID is already registered.")
        return value

    def validate(self, data):
        user = User(
            username=data["username"],
            email=data["email"],
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
        )
        try:
            password_validation.validate_password(data["password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages})
        return super().validate(data)

    def validate_salary(self, value):
        if value < 0:
            raise serializers.ValidationError("Salary must be non-negative.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop("password")
        email = validated_data.pop("email")
        username = validated_data.pop("username")
        first_name = validated_data["first_name"]
        last_name = validated_data["last_name"]
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role=User.Role.EMPLOYEE,
        )
        return Employee.objects.create(user=user, **validated_data)

    def to_representation(self, instance):
        return EmployeeSerializer(instance).data


class EmployeeSelfProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ["first_name", "last_name", "phone", "address", "date_of_birth"]

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            forbidden_fields = set(data) - set(self.fields)
            if forbidden_fields:
                raise serializers.ValidationError(
                    {
                        field: ["This field cannot be modified by an employee."]
                        for field in sorted(forbidden_fields)
                    }
                )
        return super().to_internal_value(data)

    @transaction.atomic
    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        user_fields = []
        for field in ("first_name", "last_name"):
            if field in validated_data and getattr(instance.user, field) != validated_data[field]:
                setattr(instance.user, field, validated_data[field])
                user_fields.append(field)
        if user_fields:
            instance.user.save(update_fields=user_fields)
        return instance