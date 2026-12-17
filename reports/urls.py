from django.urls import path

from .views import (
    AttendanceReportView,
    DashboardView,
    DepartmentSummaryView,
    EmployeeReportView,
    LeaveReportView,
    MonthlyAttendanceView,
)

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("employees/", EmployeeReportView.as_view(), name="employee-report"),
    path("attendance/", AttendanceReportView.as_view(), name="attendance-report"),
    path("leaves/", LeaveReportView.as_view(), name="leave-report"),
    path("departments/", DepartmentSummaryView.as_view(), name="department-summary"),
    path(
        "monthly-attendance/",
        MonthlyAttendanceView.as_view(),
        name="monthly-attendance",
    ),
]
