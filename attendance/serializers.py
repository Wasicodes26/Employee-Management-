from rest_framework import serializers
from .models import Attendance


class AttendanceSerializer(serializers.ModelSerializer):
    # Extra info for reading, so you don't only see an employee id
    employee_id = serializers.CharField(source="employee.employee_id", read_only=True)
    employee_name = serializers.CharField(source="employee.user.get_full_name", read_only=True)

    class Meta:
        model = Attendance
        fields = [
            "id", "employee", "employee_id", "employee_name",
            "date", "check_in", "check_out", "status",
        ]

    # Check the fields together: leaving time can't be before arriving time
    def validate(self, data):
        check_in = data.get("check_in", getattr(self.instance, "check_in", None))
        check_out = data.get("check_out", getattr(self.instance, "check_out", None))

        if check_in and check_out and check_out < check_in:
            raise serializers.ValidationError("Check-out time cannot be before check-in time.")
        return data