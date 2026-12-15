from django.shortcuts import render
from rest_framework import generics
from config.permissions import IsAdminOrReadOnly
from .models import Department
from .serializers import DepartmentSerializer


# GET = list all departments, POST = create a new one
class DepartmentListCreateView(generics.ListCreateAPIView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]


# GET = one department, PUT/PATCH = edit it, DELETE = remove it
class DepartmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]

# Create your views here.
