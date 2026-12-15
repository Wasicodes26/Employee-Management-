from django.db import transaction
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework import generics
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from attendance.models import Attendance
from config.permissions import IsAdminRole
from employees.models import Employee
from .models import LeaveRequest
from .serializers import (
    LeaveRequestSerializer, LeaveReviewSerializer, LeaveBalanceSerializer,
)
from .utils import working_days, get_leave_balance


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
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["employee", "status", "leave_type"]

    def perform_create(self, serializer):
        employee = Employee.objects.get(user=self.request.user)
        serializer.save(employee=employee)


class LeaveDetailView(LeaveQuerysetMixin, generics.RetrieveAPIView):
    serializer_class = LeaveRequestSerializer


# ---------- NEW: leave balance ----------
@extend_schema(
    parameters=[
        OpenApiParameter("year", int, description="Default: this year"),
        OpenApiParameter("employee", int, description="Admin only: the employee id"),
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
            employee = get_object_or_404(Employee, pk=employee_id)
        else:
            employee = Employee.objects.filter(user=request.user, is_active=True).first()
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

    def post(self, request, pk):
        leave = self.get_object()

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if leave.status != "PENDING":
            return Response(
                {"detail": f"This request is already {leave.status.lower()}."},
                status=400,
            )

        with transaction.atomic():
            leave.status = self.new_status
            leave.reviewed_by = request.user
            leave.admin_comment = serializer.validated_data["admin_comment"]
            leave.save()

            if self.new_status == "APPROVED":
                create_leave_attendance(leave)

        return Response(LeaveRequestSerializer(leave).data)


@extend_schema(request=LeaveReviewSerializer, responses=LeaveRequestSerializer)
class ApproveLeaveView(ReviewLeaveBaseView):
    new_status = "APPROVED"


@extend_schema(request=LeaveReviewSerializer, responses=LeaveRequestSerializer)
class RejectLeaveView(ReviewLeaveBaseView):
    new_status = "REJECTED"