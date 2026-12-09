
from django.urls import path

from .views import CompanyDepartmentListCreateAPIView


urlpatterns = [
    path(
        "departments/",
        CompanyDepartmentListCreateAPIView.as_view(),
        name="company-department-list",
    ),
]
