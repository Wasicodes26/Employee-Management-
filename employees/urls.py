from django.urls import path
from .views import (
    EmployeeDeactivateView,
    EmployeeDetailView,
    EmployeeListCreateView,
    EmployeeAttendanceHistoryView,
)

urlpatterns = [
    path("", EmployeeListCreateView.as_view()),
    path("<str:employee_id>/deactivate/", EmployeeDeactivateView.as_view()),
    path("<str:employee_id>/attendance/", EmployeeAttendanceHistoryView.as_view()),
    path("<str:employee_id>/", EmployeeDetailView.as_view()),
]