from rest_framework import serializers


class MonthlyAttendanceSerializer(serializers.Serializer):
    employee_id = serializers.IntegerField(source="id")
    # employee_id = serializers.CharField()
    employee_name = serializers.CharField(source="user.get_full_name")
    # These four numbers are added by the view (see "annotate" below)
    present_days = serializers.IntegerField()
    late_days = serializers.IntegerField()
    absent_days = serializers.IntegerField()
    on_leave_days = serializers.IntegerField()