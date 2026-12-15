from django.urls import path
from .views import EmployeeListCreateView, EmployeeDetailView, MyProfileView

urlpatterns = [
    path("", EmployeeListCreateView.as_view()),
    path("me/", MyProfileView.as_view()),
    path("<int:pk>/", EmployeeDetailView.as_view()),
]