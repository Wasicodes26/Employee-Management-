from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

from accounts.views import (
    ChangePasswordView,
    CurrentUserView,
    LoginView,
    RegisterView,
    UnassignedUserListView,
)


urlpatterns = [
    path("admin/", admin.site.urls),

    path("api/auth/login/", LoginView.as_view(), name="login"),
    path(
        "api/auth/token/refresh/",
        TokenRefreshView.as_view(),
        name="token_refresh",
    ),
    path(
        "api/auth/change-password/",
        ChangePasswordView.as_view(),
        name="change_password",
    ),
    path("api/auth/me/", CurrentUserView.as_view(), name="current_user"),

    path("api/departments/", include("departments.urls")),
    path("api/positions/", include("positions.urls")),

    # --- Swagger / API docs ---
    # The raw schema file (Swagger UI reads this)
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    # The Swagger page you will use
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),

    path("api/employees/", include("employees.urls")),
    path("api/reports/", include("reports.urls")),

    path("api/attendance/", include("attendance.urls")),

    path("api/leaves/", include("leaves.urls")),

    path("api/auth/register/", RegisterView.as_view()),
    path("api/auth/unassigned-users/", UnassignedUserListView.as_view()),


]