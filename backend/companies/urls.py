from django.urls import path

from .views import PlatformCompanyProvisioningAPIView

urlpatterns = [
    path(
        "companies/",PlatformCompanyProvisioningAPIView.as_view(),name="platform-company-provisioning"
    ),
]


