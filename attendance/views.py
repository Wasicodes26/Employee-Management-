from datetime import datetime, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from django_filters import rest_framework as filters
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from config.pagination import ApiPagination
from config.permissions import IsAdminRole
from employees.models import Employee
from .models import Attendance
from .serializers import AttendanceCorrectionSerializer, AttendanceSerializer


class AttendanceActionResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    attendance = AttendanceSerializer()


def get_my_employee(user):
    return Employee.objects.filter(
        user=user, status=Employee.Status.ACTIVE
    ).first()


def require_employee(user):
    employee = get_my_employee(user)
    if employee is None:
        raise ValidationError(
            {"detail": "You do not have an active employee record."}
        )
    return employee


class EmployeeOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "EMPLOYEE"
        )


class AttendanceFilter(filters.FilterSet):
    employee = filters.CharFilter(method="filter_employee")
    start_date = filters.DateFilter(field_name="date", lookup_expr="gte")
    end_date = filters.DateFilter(field_name="date", lookup_expr="lte")

    class Meta:
        model = Attendance
        fields = ["employee", "status", "date"]

    def filter_employee(self, queryset, name, value):
        if value.isdecimal():
            return queryset.filter(employee_id=value)
        return queryset.filter(employee__employee_id__iexact=value)


@extend_schema(request=None, responses=AttendanceActionResponseSerializer)
class CheckInView(generics.GenericAPIView):
    serializer_class = AttendanceSerializer
    permission_classes = [EmployeeOnly]

    def post(self, request):
        employee = require_employee(request.user)
        now = timezone.localtime()
        try:
            with transaction.atomic():
                attendance = Attendance.objects.create(
                    employee=employee,
                    date=now.date(),
                    check_in=now.time().replace(microsecond=0),
                    status=(
                        "LATE"
                        if now.time() > settings.LATE_AFTER
                        else "PRESENT"
                    ),
                )
        except IntegrityError:
            if not Attendance.objects.filter(
                employee=employee, date=now.date()
            ).exists():
                raise
            return Response(
                {"detail": "You already checked in today."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "message": "Check-in successful",
                "attendance": AttendanceSerializer(attendance).data,
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(request=None, responses=AttendanceActionResponseSerializer)
class CheckOutView(generics.GenericAPIView):
    serializer_class = AttendanceSerializer
    permission_classes = [EmployeeOnly]

    def post(self, request):
        employee = require_employee(request.user)
        now = timezone.localtime()
        with transaction.atomic():
            attendance = (
                Attendance.objects.select_for_update()
                .filter(employee=employee, date=now.date())
                .first()
            )
            if attendance is None or attendance.check_in is None:
                return Response(
                    {"detail": "You have not checked in today."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if attendance.check_out is not None:
                return Response(
                    {"detail": "You already checked out today."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            check_out = now.time().replace(microsecond=0)
            if check_out < attendance.check_in:
                return Response(
                    {"detail": "Check-out cannot be earlier than check-in."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            attendance.check_out = check_out
            duration = datetime.combine(now.date(), check_out) - datetime.combine(
                now.date(), attendance.check_in
            )
            if duration < timedelta(hours=4):
                attendance.status = "HALF_DAY"
            attendance.save(update_fields=["check_out", "status", "updated_at"])

        return Response(
            {
                "message": "Check-out successful",
                "attendance": AttendanceSerializer(attendance).data,
            }
        )


class AttendanceListView(generics.ListAPIView):
    queryset = Attendance.objects.select_related("employee__user")
    serializer_class = AttendanceSerializer
    permission_classes = [IsAdminRole]
    pagination_class = ApiPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = AttendanceFilter
    search_fields = [
        "employee__employee_id",
        "employee__first_name",
        "employee__last_name",
    ]
    ordering_fields = ["date", "check_in", "check_out", "status"]
    ordering = ["-date"]


class MyAttendanceView(generics.ListAPIView):
    serializer_class = AttendanceSerializer
    permission_classes = [EmployeeOnly]
    pagination_class = ApiPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = AttendanceFilter
    ordering_fields = ["date", "check_in", "check_out", "status"]
    ordering = ["-date"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Attendance.objects.none()
        employee = get_my_employee(self.request.user)
        if employee is None:
            return Attendance.objects.none()
        return Attendance.objects.filter(employee=employee)


class AttendanceDetailPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.user.role == "ADMIN"
            or (
                request.user.role == "EMPLOYEE"
                and request.method in permissions.SAFE_METHODS
            )
        )

    def has_object_permission(self, request, view, obj):
        return request.user.role == "ADMIN" or (
            request.method in permissions.SAFE_METHODS
            and obj.employee.user_id == request.user.id
        )


class AttendanceDetailView(generics.RetrieveUpdateAPIView):
    queryset = Attendance.objects.select_related("employee__user")
    permission_classes = [AttendanceDetailPermission]
    http_method_names = ["get", "patch", "head", "options"]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return AttendanceCorrectionSerializer
        return AttendanceSerializer
