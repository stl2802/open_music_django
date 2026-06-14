"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

from apps.music.views import (
    AlbumCommentViewSet,
    AlbumRatingViewSet,
    AlbumViewSet,
    SecureDownloadView,
    TrackCommentViewSet,
    TrackFileViewSet,
    TrackRatingViewSet,
    TrackViewSet,
)
from apps.playlists.views import FavoriteTrackViewSet, PlaylistCategoryViewSet, PlaylistViewSet
from apps.users.oauth_views import oauth_error, oauth_success
from apps.users.views import BandViewSet, UserViewSet

router = DefaultRouter()

router.register(r"users", UserViewSet, basename="users")
router.register(r"bands", BandViewSet, basename="bands")

router.register(r"tracks", TrackViewSet, basename="tracks")
router.register(r"albums", AlbumViewSet, basename="albums")
router.register(r"track-files", TrackFileViewSet, basename="track-files")
router.register(r"track-comments", TrackCommentViewSet, basename="track-comments")
router.register(r"album-comments", AlbumCommentViewSet, basename="album-comments")
router.register(r"album-ratings", AlbumRatingViewSet, basename="album-ratings")
router.register(r"track-ratings", TrackRatingViewSet, basename="track-ratings")

router.register(r"playlists", PlaylistViewSet, basename="playlists")
router.register(r"playlist-categories", PlaylistCategoryViewSet, basename="playlist-categories")
router.register(r"favorite-tracks", FavoriteTrackViewSet, basename="favorite-tracks")

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "api/auth/",
        include(
            [
                path("login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
                path("refresh/", TokenRefreshView.as_view(), name="token_refresh"),
                path("verify/", TokenVerifyView.as_view(), name="token_verify"),
                path("success/", oauth_success, name="oauth_success"),
                path("error/", oauth_error, name="oauth_error"),
            ]
        ),
    ),
    path("api/", include(router.urls)),
    path("api/settings/", include("apps.core.urls")),
    path("api/analytics/", include("apps.analytics.urls")),
    path("api/music/download/<str:token>/", SecureDownloadView.as_view(), name="secure-download"),
    path("oauth/", include("social_django.urls", namespace="social")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]

# DRF browsable API только в DEBUG режиме
if settings.DEBUG:
    from django.conf import settings

    urlpatterns += [
        path("api-auth/", include("rest_framework.urls")),
        path("silk/", include("silk.urls", namespace="silk")),
    ]
