from django.urls import path

from .test_views import test_sentry
from .views import SiteSettingsViewSet

urlpatterns = [
    path(
        "",
        SiteSettingsViewSet.as_view({"get": "retrieve", "put": "update", "patch": "partial_update"}),
        name="site-settings",
    ),
    path("test-sentry/", test_sentry, name="test-sentry"),
]
