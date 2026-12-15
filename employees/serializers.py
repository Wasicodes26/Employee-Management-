from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Employee

User = get_user_model()


class EmployeeSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)

    class Meta:
        model = Employee
        fields = [
             "employee_id", "username", "email", "first_name", "last_name",
            "phone", "address", "date_of_birth", "hire_date", "salary",
            "department", "position", "is_active", "created_at",
        ]
        read_only_fields = ["created_at"]

    def validate(self, data):
        department = data.get("department", getattr(self.instance, "department", None))
        position = data.get("position", getattr(self.instance, "position", None))

        if position and not department:
            raise serializers.ValidationError("Choose a department for this position.")
        if position and department and position.department != department:
            raise serializers.ValidationError(
                "This position does not belong to the chosen department."
            )
        return data


class EmployeeCreateSerializer(EmployeeSerializer):
    # The admin sends the id of a registered user.
    # Only users with the EMPLOYEE role can be chosen, never admins.
    user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role="EMPLOYEE", is_active=True)
    )

    class Meta(EmployeeSerializer.Meta):
        fields = EmployeeSerializer.Meta.fields + ["user"]

    def validate_user(self, user):
        if Employee.objects.filter(user=user).exists():
            raise serializers.ValidationError("This user already has an employee profile.")
        return user

    # After creating, show the normal employee data
    def to_representation(self, instance):
        return EmployeeSerializer(instance).data