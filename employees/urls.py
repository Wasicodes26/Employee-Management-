from django.urls import path
from .views import (
    EmployeeDeactivateView,
    EmployeeDetailView,
    EmployeeListCreateView,
    EmployeeAttendanceHistoryView,
    MyProfileView,
)

urlpatterns = [
    path("", EmployeeListCreateView.as_view()),
    path("me/", MyProfileView.as_view()),
    path("<int:pk>/deactivate/", EmployeeDeactivateView.as_view()),
    path("<int:pk>/attendance/", EmployeeAttendanceHistoryView.as_view()),
    path("<int:pk>/", EmployeeDetailView.as_view()),
]