from django.urls import path
from .views import (
    CheckInView, CheckOutView,
    AttendanceListView, AttendanceDetailView, MyAttendanceView,
)

urlpatterns = [
    path("check-in/", CheckInView.as_view()),
    path("check-out/", CheckOutView.as_view()),
    path("my/", MyAttendanceView.as_view()),
    path("", AttendanceListView.as_view()),
    path("<int:pk>/", AttendanceDetailView.as_view()),
]