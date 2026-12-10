from django.urls import path
from .views import CompanyUserListCreateAPIView

urlpatterns = [
    path("users/",CompanyUserListCreateAPIView.as_view(), name="company-user-list",),
]
