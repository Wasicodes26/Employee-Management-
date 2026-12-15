from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.exceptions import APIException
from django.db.models.deletion import ProtectedError

from config.pagination import ApiPagination
from config.permissions import IsAdminOrReadOnly
from .models import Position
from .serializers import PositionSerializer


class PositionListCreateView(generics.ListCreateAPIView):
    queryset = Position.objects.all()
    serializer_class = PositionSerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = ApiPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["department"]
    search_fields = ["title", "description"]
    ordering_fields = ["title", "department", "id"]
    ordering = ["title"]


class PositionDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Position.objects.all()
    serializer_class = PositionSerializer
    permission_classes = [IsAdminOrReadOnly]

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise PositionInUse from exc


class PositionInUse(APIException):
    status_code = 409
    default_detail = "Position cannot be deleted while employees are assigned to it."
    default_code = "position_in_use"

# Create your views here.
