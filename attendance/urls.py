from django.urls import path
from .views import (
    CheckInView, CheckOutView,
    AttendanceListCreateView, AttendanceDetailView,
)

urlpatterns = [
    path("check-in/", CheckInView.as_view()),
    path("check-out/", CheckOutView.as_view()),
    path("", AttendanceListCreateView.as_view()),
    path("<int:pk>/", AttendanceDetailView.as_view()),
]