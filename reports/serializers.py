from rest_framework import serializers


class MonthlyAttendanceSerializer(serializers.Serializer):
    employee_id = serializers.CharField()
    employee_name = serializers.CharField(source="user.get_full_name")
    present_days = serializers.IntegerField()
    late_days = serializers.IntegerField()
    absent_days = serializers.IntegerField()
    on_leave_days = serializers.IntegerField()


class DepartmentSummarySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    total_employee_count = serializers.IntegerField()
    active_employee_count = serializers.IntegerField()
    inactive_employee_count = serializers.IntegerField()
    total_salary = serializers.DecimalField(
        max_digits=14, decimal_places=2, allow_null=True
    )
    average_salary = serializers.DecimalField(
        max_digits=14, decimal_places=2, allow_null=True
    )