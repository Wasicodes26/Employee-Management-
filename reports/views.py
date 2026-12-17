from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum, Value
from django.db.models.functions import NullIf
from django.utils import timezone
from rest_framework import generics, serializers
from rest_framework.response import Response

from config.permissions import IsAdminRole
from config.pagination import ApiPagination
from attendance.models import Attendance
from departments.models import Department
from employees.models import Employee
from leaves.models import LeaveRequest
from positions.models import Position
from .serializers import DepartmentSummarySerializer, MonthlyAttendanceSerializer


class ReportPeriodSerializer(serializers.Serializer):
    month = serializers.IntegerField(min_value=1, max_value=12, required=False)
    year = serializers.IntegerField(min_value=1900, required=False)


class ReportDateRangeSerializer(serializers.Serializer):
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)

    def validate(self, attrs):
        start = attrs.get("start_date")
        end = attrs.get("end_date")
        if start and end and start > end:
            raise serializers.ValidationError(
                {"end_date": "End date must be on or after start date."}
            )
        return attrs


class DashboardReportSerializer(serializers.Serializer):
    total_employees = serializers.IntegerField()
    active_employees = serializers.IntegerField()
    inactive_employees = serializers.IntegerField()
    total_departments = serializers.IntegerField()
    total_positions = serializers.IntegerField()
    pending_leave_requests = serializers.IntegerField()


class EmployeeReportSerializer(serializers.Serializer):
    total_employees = serializers.IntegerField()
    active_employees = serializers.IntegerField()
    inactive_employees = serializers.IntegerField()


class AttendanceReportSerializer(serializers.Serializer):
    total_records = serializers.IntegerField()
    present = serializers.IntegerField()
    late = serializers.IntegerField()
    half_day = serializers.IntegerField()
    absent = serializers.IntegerField()
    on_leave = serializers.IntegerField()
    absence_basis = serializers.CharField()


class LeaveReportSerializer(serializers.Serializer):
    total_requests = serializers.IntegerField()
    pending = serializers.IntegerField()
    approved = serializers.IntegerField()
    rejected = serializers.IntegerField()
    cancelled = serializers.IntegerField()


class AdminReportView(generics.GenericAPIView):
    permission_classes = [IsAdminRole]
    date_range_serializer = ReportDateRangeSerializer

    def validated_period(self, request):
        serializer = self.date_range_serializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class DashboardView(AdminReportView):
    serializer_class = DashboardReportSerializer

    def get(self, request):
        employee_totals = Employee.objects.aggregate(
            total=Count("id"),
            active=Count("id", filter=Q(status=Employee.Status.ACTIVE)),
            inactive=Count("id", filter=Q(status=Employee.Status.INACTIVE)),
        )
        return Response({
            "total_employees": employee_totals["total"],
            "active_employees": employee_totals["active"],
            "inactive_employees": employee_totals["inactive"],
            "total_departments": Department.objects.count(),
            "total_positions": Position.objects.count(),
            "pending_leave_requests": LeaveRequest.objects.filter(
                status="PENDING"
            ).count(),
        })


class EmployeeReportView(AdminReportView):
    serializer_class = EmployeeReportSerializer

    def get(self, request):
        totals = Employee.objects.aggregate(
            total_employees=Count("id"),
            active_employees=Count(
                "id", filter=Q(status=Employee.Status.ACTIVE)
            ),
            inactive_employees=Count(
                "id", filter=Q(status=Employee.Status.INACTIVE)
            ),
        )
        return Response(totals)


class AttendanceReportView(AdminReportView):
    serializer_class = AttendanceReportSerializer

    def get(self, request):
        period = self.validated_period(request)
        records = Attendance.objects.all()
        if period.get("start_date"):
            records = records.filter(date__gte=period["start_date"])
        if period.get("end_date"):
            records = records.filter(date__lte=period["end_date"])
        counts = records.aggregate(
            total_records=Count("id"),
            present=Count("id", filter=Q(status="PRESENT")),
            late=Count("id", filter=Q(status="LATE")),
            half_day=Count("id", filter=Q(status="HALF_DAY")),
            absent=Count("id", filter=Q(status="ABSENT")),
            on_leave=Count("id", filter=Q(status="ON_LEAVE")),
        )
        counts["absence_basis"] = (
            "Explicitly recorded ABSENT records only; missing attendance records "
            "are not treated as absences."
        )
        return Response(counts)


class LeaveReportView(AdminReportView):
    serializer_class = LeaveReportSerializer

    def get(self, request):
        period = self.validated_period(request)
        requests = LeaveRequest.objects.all()
        if period.get("start_date"):
            requests = requests.filter(end_date__gte=period["start_date"])
        if period.get("end_date"):
            requests = requests.filter(start_date__lte=period["end_date"])
        return Response(requests.aggregate(
            total_requests=Count("id"),
            pending=Count("id", filter=Q(status="PENDING")),
            approved=Count("id", filter=Q(status="APPROVED")),
            rejected=Count("id", filter=Q(status="REJECTED")),
            cancelled=Count("id", filter=Q(status="CANCELLED")),
        ))


class DepartmentSummaryView(generics.GenericAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = DepartmentSummarySerializer

    def get(self, request):
        departments = (
            Department.objects.all()
            .order_by("name")
            .annotate(
                total_employee_count=Count("employees"),
                active_employee_count=Count(
                    "employees",
                    filter=Q(employees__status=Employee.Status.ACTIVE),
                ),
                inactive_employee_count=Count(
                    "employees",
                    filter=Q(employees__status=Employee.Status.INACTIVE),
                ),
                total_salary=Sum(
                    "employees__salary",
                    filter=Q(employees__status=Employee.Status.ACTIVE),
                ),
            )
            .annotate(
                average_salary=ExpressionWrapper(
                    F("total_salary")
                    / NullIf(F("active_employee_count"), Value(0)),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                ),
            )
            .values(
                "id",
                "name",
                "total_employee_count",
                "active_employee_count",
                "inactive_employee_count",
                "total_salary",
                "average_salary",
            )
        )
        totals = Employee.objects.aggregate(
            total_employee_count=Count("id"),
            inactive_employee_count=Count(
                "id", filter=Q(status=Employee.Status.INACTIVE)
            ),
            active_employee_count=Count(
                "id", filter=Q(status=Employee.Status.ACTIVE)
            ),
            active_department_count=Count(
                "department_id",
                filter=Q(status=Employee.Status.ACTIVE),
                distinct=True,
            ),
            total_salary=Sum(
                "salary", filter=Q(status=Employee.Status.ACTIVE)
            ),
        )
        return Response({
            "departments": DepartmentSummarySerializer(departments, many=True).data,
            "totals": totals,
        })


class MonthlyAttendanceView(generics.GenericAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = MonthlyAttendanceSerializer
    pagination_class = ApiPagination

    def get(self, request):
        period = ReportPeriodSerializer(data=request.query_params)
        period.is_valid(raise_exception=True)
        today = timezone.localdate()
        year = period.validated_data.get("year", today.year)
        month = period.validated_data.get("month", today.month)
        date_filter = Q(attendances__date__year=year, attendances__date__month=month)

        employees = (
            Employee.objects.filter(status=Employee.Status.ACTIVE)
            .select_related("user")
            .annotate(
                present_days=Count(
                    "attendances",
                    filter=date_filter & Q(attendances__status="PRESENT"),
                ),
                late_days=Count(
                    "attendances",
                    filter=date_filter & Q(attendances__status="LATE"),
                ),
                absent_days=Count(
                    "attendances",
                    filter=date_filter & Q(attendances__status="ABSENT"),
                ),
                on_leave_days=Count(
                    "attendances",
                    filter=date_filter & Q(attendances__status="ON_LEAVE"),
                ),
            )
            .order_by("employee_id")
        )
        page = self.paginate_queryset(employees)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
