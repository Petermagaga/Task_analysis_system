
from django.urls import path

from .views import (
    CompanyUserListCreateAPIView,
    CompanyUserDetailAPIView,
    CompanyUserDeactivateAPIView,
    CompanyUserReactivateAPIView,
)


urlpatterns = [
    path(
        "users/",
        CompanyUserListCreateAPIView.as_view(),
        name="company-user-list",
    ),
    path(
        "users/<int:user_id>/",
        CompanyUserDetailAPIView.as_view(),
        name="company-user-detail",
    ),
    path(
        "users/<int:user_id>/deactivate/",
        CompanyUserDeactivateAPIView.as_view(),
        name="company-user-deactivate",
    ),
    path(
        "users/<int:user_id>/reactivate/",
        CompanyUserReactivateAPIView.as_view(),
        name="company-user-reactivate",
    ),
]
