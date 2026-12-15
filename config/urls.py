from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

from accounts.views import RegisterView, UnassignedUserListView


urlpatterns = [
    path("admin/", admin.site.urls),

    # Login: send username + password, get tokens back
    path("api/auth/login/", TokenObtainPairView.as_view()),
    # Refresh: send the refresh token, get a new access token
    path("api/auth/refresh/", TokenRefreshView.as_view()),

    path("api/departments/", include("departments.urls")),
    path("api/positions/", include("positions.urls")),

    # --- Swagger / API docs ---
    # The raw schema file (Swagger UI reads this)
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    # The Swagger page you will use
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),

    path("api/employees/", include("employees.urls")),

    path("api/attendance/", include("attendance.urls")),

    path("api/leaves/", include("leaves.urls")),

    path("api/auth/register/", RegisterView.as_view()),
    path("api/auth/unassigned-users/", UnassignedUserListView.as_view()),


]