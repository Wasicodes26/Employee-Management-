from django.db import transaction
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework import generics, permissions, status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.generics import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from attendance.models import Attendance
from config.pagination import ApiPagination
from config.permissions import IsAdminRole
from employees.models import Employee
from .models import LeaveRequest
from .serializers import (
    LeaveRequestSerializer, LeaveReviewSerializer, LeaveBalanceSerializer,
)
from .utils import working_days, get_leave_balance


class EmployeeOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "EMPLOYEE"
        )


class LeaveOwnerOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        return (
            request.user.role == "ADMIN"
            or obj.employee.user_id == request.user.id
        )


class LeaveDateFilter(filters.FilterSet):
    employee = filters.CharFilter(method="filter_employee")
    start_date = filters.DateFilter(method="filter_start_date")
    end_date = filters.DateFilter(method="filter_end_date")

    class Meta:
        model = LeaveRequest
        fields = ["employee", "status", "leave_type"]

    def filter_employee(self, queryset, name, value):
        if value.isdecimal():
            return queryset.filter(employee_id=value)
        return queryset.filter(employee__employee_id__iexact=value)

    def filter_start_date(self, queryset, name, value):
        return queryset.filter(end_date__gte=value)

    def filter_end_date(self, queryset, name, value):
        return queryset.filter(start_date__lte=value)


class LeaveQuerysetMixin:
    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return LeaveRequest.objects.none()

        leaves = LeaveRequest.objects.select_related("employee__user", "reviewed_by")
        if self.request.user.role == "ADMIN":
            return leaves
        return leaves.filter(employee__user=self.request.user)


class LeaveListCreateView(LeaveQuerysetMixin, generics.ListCreateAPIView):
    serializer_class = LeaveRequestSerializer
    pagination_class = ApiPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = LeaveDateFilter
    search_fields = [
        "employee__employee_id",
        "employee__first_name",
        "employee__last_name",
        "reason",
    ]
    ordering_fields = ["created_at", "start_date", "end_date", "status"]
    ordering = ["-created_at"]

    def perform_create(self, serializer):
        with transaction.atomic():
            employee = Employee.objects.select_for_update().filter(
                user=self.request.user, status=Employee.Status.ACTIVE
            ).first()
            if employee is None:
                raise ValidationError(
                    {"detail": "You do not have an active employee record."}
                )
            start = serializer.validated_data["start_date"]
            end = serializer.validated_data["end_date"]
            if LeaveRequest.objects.filter(
                employee=employee,
                status__in=["PENDING", "APPROVED"],
                start_date__lte=end,
                end_date__gte=start,
            ).exists():
                raise ValidationError(
                    {"detail": "You already have a pending or approved leave on some of these dates."}
                )
            serializer.save(employee=employee)

    def get_permissions(self):
        if self.request.method == "POST":
            return [EmployeeOnly()]
        return [IsAdminRole()]


class LeaveDetailView(LeaveQuerysetMixin, generics.RetrieveAPIView):
    serializer_class = LeaveRequestSerializer
    permission_classes = [LeaveOwnerOrAdmin]


class MyLeaveListView(generics.ListAPIView):
    serializer_class = LeaveRequestSerializer
    permission_classes = [EmployeeOnly]
    pagination_class = ApiPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = LeaveDateFilter
    ordering_fields = ["created_at", "start_date", "end_date", "status"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return LeaveRequest.objects.none()
        return LeaveRequest.objects.filter(
            employee__user=self.request.user
        ).select_related("employee__user", "reviewed_by")


# ---------- NEW: leave balance ----------
@extend_schema(
    parameters=[
        OpenApiParameter("year", int, description="Default: this year"),
        OpenApiParameter("employee", str, description="Admin only: the employee UUID"),
    ],
    responses=LeaveBalanceSerializer(many=True),
)
class LeaveBalanceView(generics.GenericAPIView):
    serializer_class = LeaveBalanceSerializer

    def get(self, request):
        # Read ?year=2026 from the URL (default: this year)
        try:
            year = int(request.query_params.get("year", timezone.localdate().year))
        except ValueError:
            return Response({"detail": "year must be a number."}, status=400)

        if request.user.role == "ADMIN":
            # An admin has no leave of their own, so they choose an employee
            employee_id = request.query_params.get("employee")
            if not employee_id:
                return Response(
                    {"detail": "Admins must add ?employee=<id> to the URL."}, status=400
                )
            employee = get_object_or_404(Employee, employee_id=employee_id)
        else:
            employee = Employee.objects.filter(
                user=request.user, status=Employee.Status.ACTIVE
            ).first()
            if employee is None:
                return Response(
                    {"detail": "You do not have an active employee record."}, status=400
                )

        return Response(get_leave_balance(employee, year))


# ---------- Approve / Reject ----------
def create_leave_attendance(leave):
    """Make an ON_LEAVE attendance row for each working day of the leave."""
    for day in working_days(leave.start_date, leave.end_date):
        # get_or_create: if a row already exists for that day, leave it alone
        Attendance.objects.get_or_create(
            employee=leave.employee,
            date=day,
            defaults={"status": "ON_LEAVE"},
        )


class ReviewLeaveBaseView(generics.GenericAPIView):
    queryset = LeaveRequest.objects.all()
    serializer_class = LeaveReviewSerializer
    permission_classes = [IsAdminRole]
    new_status = None

    http_method_names = ["patch", "head", "options"]

    def patch(self, request, pk):
        leave = self.get_object()

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            leave = LeaveRequest.objects.select_for_update().select_related(
                "employee__user", "reviewed_by"
            ).get(pk=leave.pk)
            if leave.status != "PENDING":
                return Response(
                    {"detail": f"This request is already {leave.status.lower()}."},
                    status=400,
                )
            leave.status = self.new_status
            leave.reviewed_by = request.user
            leave.admin_comment = serializer.validated_data["review_comment"]
            leave.reviewed_at = timezone.now()
            leave.save(update_fields=[
                "status", "reviewed_by", "admin_comment", "reviewed_at", "updated_at"
            ])

            if self.new_status == "APPROVED":
                create_leave_attendance(leave)

        return Response(LeaveRequestSerializer(leave).data)


@extend_schema(request=LeaveReviewSerializer, responses=LeaveRequestSerializer)
class ApproveLeaveView(ReviewLeaveBaseView):
    new_status = "APPROVED"


@extend_schema(request=LeaveReviewSerializer, responses=LeaveRequestSerializer)
class RejectLeaveView(ReviewLeaveBaseView):
    new_status = "REJECTED"


class CancelLeaveView(generics.GenericAPIView):
    permission_classes = [EmployeeOnly]
    queryset = LeaveRequest.objects.select_related("employee__user")
    serializer_class = LeaveRequestSerializer

    @extend_schema(request=None, responses=LeaveRequestSerializer)
    def patch(self, request, pk):
        leave = self.get_object()
        if leave.employee.user_id != request.user.id:
            return Response(
                {"detail": "You can only cancel your own leave requests."},
                status=status.HTTP_403_FORBIDDEN,
            )
        with transaction.atomic():
            leave = LeaveRequest.objects.select_for_update().get(pk=leave.pk)
            if leave.employee.user_id != request.user.id:
                return Response(
                    {"detail": "You can only cancel your own leave requests."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if leave.status != "PENDING":
                return Response(
                    {"detail": "Only pending leave requests can be cancelled."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            leave.status = "CANCELLED"
            leave.save(update_fields=["status", "updated_at"])
        return Response(LeaveRequestSerializer(leave).data)