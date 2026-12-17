from django.urls import path
from .views import (
    LeaveListCreateView, LeaveDetailView, MyLeaveListView,
    ApproveLeaveView, RejectLeaveView, CancelLeaveView,
)

urlpatterns = [
    path("", LeaveListCreateView.as_view()),
    path("my/", MyLeaveListView.as_view()),
    path("<int:pk>/", LeaveDetailView.as_view()),
    path("<int:pk>/approve/", ApproveLeaveView.as_view()),
    path("<int:pk>/reject/", RejectLeaveView.as_view()),
    path("<int:pk>/cancel/", CancelLeaveView.as_view()),
]