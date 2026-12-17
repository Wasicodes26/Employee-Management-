from collections.abc import Mapping

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from departments.models import Department
from positions.models import Position

from .models import Employee

User = get_user_model()


class DepartmentNameField(serializers.CharField):
    def to_representation(self, value):
        return value.name


class PositionTitleField(serializers.CharField):
    def to_representation(self, value):
        return value.title


class EmployeeSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    employee_id = serializers.CharField(read_only=True)
    department = DepartmentNameField()
    position = PositionTitleField()

    class Meta:
        model = Employee
        fields = [
            "employee_id", "username", "email", "first_name", "last_name",
            "phone", "address", "date_of_birth", "joining_date", "salary",
            "department", "position", "status", "created_at", "updated_at",
        ]
        read_only_fields = ["employee_id", "created_at", "updated_at"]

    def validate(self, data):
        department_value = data.get(
            "department", getattr(self.instance, "department", None)
        )
        position_value = data.get(
            "position", getattr(self.instance, "position", None)
        )
        date_of_birth = data.get(
            "date_of_birth", getattr(self.instance, "date_of_birth", None)
        )
        joining_date = data.get(
            "joining_date", getattr(self.instance, "joining_date", None)
        )

        if (
            date_of_birth is not None
            and joining_date is not None
            and date_of_birth >= joining_date
        ):
            raise serializers.ValidationError(
                {"joining_date": "Joining date must be after date of birth."}
            )

        department = department_value
        if isinstance(department_value, str):
            department = Department.objects.filter(
                name__iexact=department_value.strip()
            ).first()
            if department is None:
                raise serializers.ValidationError(
                    {"department": "No department with this name exists."}
                )

        position = position_value
        if isinstance(position_value, str):
            position = Position.objects.filter(
                department=department,
                title__iexact=position_value.strip(),
            ).first()
            if position is None:
                raise serializers.ValidationError(
                    {
                        "position":
                            "No position with this title exists in that department."
                    }
                )

        if position and department and position.department_id != department.pk:
            raise serializers.ValidationError(
                {"position": "This position does not belong to the chosen department."}
            )

        if "department" in data:
            data["department"] = department
        if "position" in data:
            data["position"] = position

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
            "username", "email", "password", "employee_id", "first_name",
            "last_name", "phone", "address", "date_of_birth", "joining_date",
            "salary", "department", "position", "status", "created_at", "updated_at",
        ]
        read_only_fields = [
            "employee_id", "status", "created_at", "updated_at"
        ]

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already registered.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email address is already registered.")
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
        data = EmployeeSerializer(instance).data
        data.pop("salary", None)
        return data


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