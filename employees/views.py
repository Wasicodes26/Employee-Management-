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


class EmployeeDetailPermission(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return (
            request.method in ("GET", "HEAD", "OPTIONS")
            or request.user.role == "ADMIN"
        )

    def has_object_permission(self, request, view, obj):
        return request.user.role == "ADMIN" or (
            request.method in ("GET", "HEAD", "OPTIONS")
            and obj.user_id == request.user.id
        )


class EmployeeRolePermission(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "EMPLOYEE"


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


class EmployeeDetailView(EmployeeQuerysetMixin, generics.RetrieveUpdateAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [EmployeeDetailPermission]


class MyProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [EmployeeRolePermission]
    http_method_names = ["get", "patch", "head", "options"]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return EmployeeSelfProfileSerializer
        return EmployeeSerializer

    def get_object(self):
        return get_object_or_404(
            Employee.objects.select_related("user", "department", "position"),
            user=self.request.user,
        )


class EmployeeDeactivateView(generics.GenericAPIView):
    permission_classes = [IsAdminRole]
    queryset = Employee.objects.select_related("user")
    serializer_class = EmployeeSerializer

    def post(self, request, pk):
        employee = get_object_or_404(self.get_queryset(), pk=pk)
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

    def get(self, request, pk):
        employee = get_object_or_404(
            Employee.objects.prefetch_related(
                Prefetch(
                    "attendances",
                    queryset=Attendance.objects.select_related(
                        "employee__user"
                    ).order_by("-date"),
                )
            ),
            pk=pk,
        )
        self.check_object_permissions(request, employee)
        page = self.paginate_queryset(employee.attendances.all())
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
