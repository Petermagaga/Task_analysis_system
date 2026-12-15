
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .serializers import (
    WorkforceTokenObtainPairSerializer,
    WorkforceTokenRefreshSerializer,
)


class WorkforceTokenObtainPairView(TokenObtainPairView):
    serializer_class = WorkforceTokenObtainPairSerializer


class WorkforceTokenRefreshView(TokenRefreshView):
    serializer_class = WorkforceTokenRefreshSerializer
