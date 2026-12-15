from rest_framework import generics
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.exceptions import APIException
from django.db.models.deletion import ProtectedError

from config.pagination import ApiPagination
from config.permissions import IsAdminOrReadOnly
from .models import Department
from .serializers import DepartmentSerializer


# GET = list all departments, POST = create a new one
class DepartmentListCreateView(generics.ListCreateAPIView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = ApiPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]


# GET = one department, PUT/PATCH = edit it, DELETE = remove it
class DepartmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise DepartmentInUse from exc


class DepartmentInUse(APIException):
    status_code = 409
    default_detail = "Department cannot be deleted while positions or employees reference it."
    default_code = "department_in_use"

# Create your views here.
