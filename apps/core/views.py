from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import SiteSettings
from .serializers import SiteSettingsSerializer


class SiteSettingsViewSet(viewsets.ViewSet):
    serializer_class = SiteSettingsSerializer

    def get_permissions(self):
        if self.action == "retrieve":
            return [AllowAny()]
        return [IsAuthenticated()]

    @extend_schema(responses={200: SiteSettingsSerializer}, description="Get site settings", tags=["Site Settings"])
    def retrieve(self, request):
        settings = SiteSettings.load()
        serializer = SiteSettingsSerializer(settings, context={"request": request})
        return Response(serializer.data)

    @extend_schema(
        request=SiteSettingsSerializer,
        responses={200: SiteSettingsSerializer},
        description="Update site settings",
        tags=["Site Settings"],
    )
    def update(self, request):
        if not request.user.is_authenticated:
            return Response({"error": "Требуется аутентификация"}, status=status.HTTP_401_UNAUTHORIZED)

        if request.user.role != "admin":
            return Response(
                {"error": "Только администраторы могут изменять настройки"}, status=status.HTTP_403_FORBIDDEN
            )

        settings = SiteSettings.load()
        serializer = SiteSettingsSerializer(settings, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({"message": "Настройки успешно обновлены", "settings": serializer.data})

    @extend_schema(
        request=SiteSettingsSerializer,
        responses={200: SiteSettingsSerializer},
        description="Partial update site settings",
        tags=["Site Settings"],
    )
    def partial_update(self, request):
        return self.update(request)
