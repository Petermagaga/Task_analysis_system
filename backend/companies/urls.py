from django.urls import path

from .views import (
    PlatformCompanyProvisioningAPIView,
    PlatformCompanyAdminProvisioningAPIView,
)

urlpatterns = [
    path(
        "companies/",
        PlatformCompanyProvisioningAPIView.as_view(),
        name="platform-company-provisioning",
    ),
    path(
        "company-admins/",
        PlatformCompanyAdminProvisioningAPIView.as_view(),
        name="platform-company-admin-provisioning",
    ),
]