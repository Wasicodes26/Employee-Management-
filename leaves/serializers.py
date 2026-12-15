from django.utils import timezone
from rest_framework import serializers
from employees.models import Employee
from .models import LeaveRequest
from .utils import working_days, get_leave_balance


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_id = serializers.CharField(source="employee.employee_id", read_only=True)
    employee_name = serializers.CharField(source="employee.user.get_full_name", read_only=True)
    reviewed_by_name = serializers.CharField(source="reviewed_by.username", read_only=True)

    class Meta:
        model = LeaveRequest
        fields = [
            "id", "employee", "employee_id", "employee_name",
            "leave_type", "start_date", "end_date", "reason",
            "status", "reviewed_by", "reviewed_by_name", "admin_comment",
            "created_at",
        ]
        read_only_fields = ["employee", "status", "reviewed_by", "admin_comment", "created_at"]

    def validate(self, data):
        start = data["start_date"]
        end = data["end_date"]

        if end < start:
            raise serializers.ValidationError("End date cannot be before start date.")
        if start < timezone.localdate():
            raise serializers.ValidationError("Start date cannot be in the past.")
        # NEW
        if start.year != end.year:
            raise serializers.ValidationError(
                "A leave must start and end in the same year. Please send two requests."
            )

        user = self.context["request"].user
        employee = Employee.objects.filter(user=user, is_active=True).first()
        if employee is None:
            raise serializers.ValidationError("You do not have an active employee record.")

        overlap = LeaveRequest.objects.filter(
            employee=employee,
            status__in=["PENDING", "APPROVED"],
            start_date__lte=end,
            end_date__gte=start,
        ).exists()
        if overlap:
            raise serializers.ValidationError(
                "You already have a pending or approved leave on some of these dates."
            )

        # ----------  balance check ----------
        days = len(working_days(start, end))
        if days == 0:
            raise serializers.ValidationError(
                "These dates are only weekends, so no leave is needed."
            )
        for item in get_leave_balance(employee, start.year):
            if item["leave_type"] == data["leave_type"] and days > item["remaining"]:
                raise serializers.ValidationError(
                    f"Not enough {item['leave_type']} leave. You asked for {days} "
                    f"working day(s) but only {max(item['remaining'], 0)} are left this year."
                )
        # ----------------------------------------
        return data


class LeaveReviewSerializer(serializers.Serializer):
    admin_comment = serializers.CharField(required=False, allow_blank=True, default="")


# only used to show the balance format in Swagger
class LeaveBalanceSerializer(serializers.Serializer):
    leave_type = serializers.CharField()
    allowed = serializers.IntegerField()
    used = serializers.IntegerField()
    pending = serializers.IntegerField()
    remaining = serializers.IntegerField()