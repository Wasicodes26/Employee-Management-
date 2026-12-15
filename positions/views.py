from django.shortcuts import render
from rest_framework import generics
from config.permissions import IsAdminOrReadOnly
from .models import Position
from .serializers import PositionSerializer


class PositionListCreateView(generics.ListCreateAPIView):
    queryset = Position.objects.all()
    serializer_class = PositionSerializer
    permission_classes = [IsAdminOrReadOnly]


class PositionDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Position.objects.all()
    serializer_class = PositionSerializer
    permission_classes = [IsAdminOrReadOnly]

# Create your views here.
