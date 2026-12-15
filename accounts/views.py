from django.shortcuts import render
from django.contrib.auth import get_user_model
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle

from config.permissions import IsAdminRole
from .serializers import RegisterSerializer, UserSerializer

User = get_user_model()


# POST = register a new account. Anyone can use it, no login needed.
class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []        # ignore any token, this page is public
    throttle_classes = [AnonRateThrottle]   # limit spam (rate is set in settings.py)


# GET = registered people who don't have an employee profile yet (admin only)
class UnassignedUserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAdminRole]
    # "employee" is the related_name we gave in the Employee model.
    # employee__isnull=True means: "has no employee record yet"
    queryset = User.objects.filter(
        role="EMPLOYEE", is_active=True, employee__isnull=True
    ).order_by("date_joined")

# Create your views here.
