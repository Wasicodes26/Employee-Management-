from django.shortcuts import get_object_or_404
from django.db import transaction
from django.contrib.auth import get_user_model
from django.db.models import Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from drf_spectacular.utils import (
    PolymorphicProxySerializer,
    extend_schema,
    extend_schema_view,
)

from config.pagination import ApiPagination
from config.permissions import IsAdminRole
from attendance.models import Attendance
from attendance.serializers import AttendanceSerializer
from .models import Employee
from .serializers import (
    EmployeeCreateSerializer,
    EmployeeSelfProfileSerializer,
    EmployeeSerializer,
)

User = get_user_model()

EMPLOYEE_UPDATE_REQUEST_SCHEMA = PolymorphicProxySerializer(
    component_name="EmployeeUpdateRequest",
    serializers=[EmployeeSerializer, EmployeeSelfProfileSerializer],
    resource_type_field_name=None,
)


class EmployeeDetailPermission(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.user.role == "ADMIN":
            return True
        return (
            obj.user_id == request.user.id
            and request.method in ("GET", "HEAD", "OPTIONS", "PUT", "PATCH")
        )


class EmployeeQuerysetMixin:
    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Employee.objects.none()

        employees = Employee.objects.all().select_related(
            "user", "department", "position"
        )
        if self.request.user.role == "ADMIN":
            return employees
        return employees.filter(user=self.request.user)


class EmployeeListCreateView(EmployeeQuerysetMixin, generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    pagination_class = ApiPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["department", "position", "status"]
    search_fields = [
        "employee_id", "user__username", "user__email", "first_name", "last_name"
    ]
    ordering_fields = [
        "employee_id", "first_name", "last_name", "joining_date", "salary",
        "status", "created_at",
    ]
    ordering = ["employee_id"]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return EmployeeCreateSerializer
        return EmployeeSerializer


@extend_schema_view(
    put=extend_schema(
        request=EMPLOYEE_UPDATE_REQUEST_SCHEMA,
        description=(
            "Admins can update employee fields. Employees can update only their "
            "own profile fields."
        ),
    ),
    patch=extend_schema(
        request=EMPLOYEE_UPDATE_REQUEST_SCHEMA,
        description=(
            "Admins can update employee fields. Employees can update only their "
            "own profile fields."
        ),
    ),
)
class EmployeeDetailView(EmployeeQuerysetMixin, generics.RetrieveUpdateAPIView):
    permission_classes = [EmployeeDetailPermission]
    lookup_field = "employee_id"

    def get_serializer_class(self):
        if (
            getattr(self.request.user, "role", None) != "ADMIN"
            and self.request.method in ("PUT", "PATCH")
        ):
            return EmployeeSelfProfileSerializer
        return EmployeeSerializer


class EmployeeDeactivateView(generics.GenericAPIView):
    permission_classes = [IsAdminRole]
    queryset = Employee.objects.select_related("user")
    serializer_class = EmployeeSerializer

    def post(self, request, employee_id):
        employee = get_object_or_404(
            self.get_queryset(), employee_id=employee_id
        )
        with transaction.atomic():
            Employee.objects.filter(pk=employee.pk).update(
                status=Employee.Status.INACTIVE,
                updated_at=timezone.now(),
            )
            User.objects.filter(pk=employee.user_id).update(is_active=False)
        return Response(status=status.HTTP_204_NO_CONTENT)


class EmployeeAttendanceHistoryView(generics.GenericAPIView):
    permission_classes = [EmployeeDetailPermission]
    serializer_class = AttendanceSerializer
    pagination_class = ApiPagination

    def get(self, request, employee_id):
        employee = get_object_or_404(
            Employee.objects.prefetch_related(
                Prefetch(
                    "attendances",
                    queryset=Attendance.objects.select_related(
                        "employee__user"
                    ).order_by("-date"),
                )
            ),
            employee_id=employee_id,
        )
        self.check_object_permissions(request, employee)
        page = self.paginate_queryset(employee.attendances.all())
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
