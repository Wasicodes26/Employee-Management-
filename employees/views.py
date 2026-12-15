from django.shortcuts import render
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics
from rest_framework.filters import SearchFilter

from config.permissions import IsAdminOrReadOnly
from .models import Employee
from .serializers import EmployeeSerializer, EmployeeCreateSerializer


class EmployeeQuerysetMixin:
    """Shared rule: ADMIN sees everyone, EMPLOYEE sees only themselves."""

    def get_queryset(self):
        # Swagger builds its docs without a real user. Skip the role check then.
        if getattr(self, "swagger_fake_view", False):
            return Employee.objects.none()

        # select_related loads the linked tables in one go (faster)
        employees = Employee.objects.select_related("user", "department", "position")
        if self.request.user.role == "ADMIN":
            return employees
        return employees.filter(user=self.request.user)


# GET = list employees, POST = create an employee (admin only)
class EmployeeListCreateView(EmployeeQuerysetMixin, generics.ListCreateAPIView):
    permission_classes = [IsAdminOrReadOnly]

    # Search and filter, for example:
    #   /api/employees/?search=ali
    #   /api/employees/?department=1&is_active=true
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ["department", "position", "is_active"]
    search_fields = ["employee_id", "user__username", "user__first_name", "user__last_name"]

    # Use a different serializer for POST (creating)
    def get_serializer_class(self):
        if self.request.method == "POST":
            return EmployeeCreateSerializer
        return EmployeeSerializer


# GET = one employee, PUT/PATCH = edit (admin only), DELETE = remove (admin only)
class EmployeeDetailView(EmployeeQuerysetMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminOrReadOnly]


# GET = "my own record". Any logged-in employee can use it.
class MyProfileView(generics.RetrieveAPIView):
    serializer_class = EmployeeSerializer

    def get_object(self):
        # 404 if this user has no employee record (for example, a pure admin account)
        return get_object_or_404(Employee, user=self.request.user)

# Create your views here.
