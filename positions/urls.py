from django.urls import path
from .views import PositionListCreateView, PositionDetailView

urlpatterns = [
    path("", PositionListCreateView.as_view()),
    path("<int:pk>/", PositionDetailView.as_view()),
]