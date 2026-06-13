from rest_framework.routers import DefaultRouter

from .views import FavoriteTrackViewSet, PlaylistCategoryViewSet, PlaylistViewSet

router = DefaultRouter()
router.register(r"playlists", PlaylistViewSet, basename="playlists")
router.register(r"playlist-categories", PlaylistCategoryViewSet, basename="playlist-categories")
router.register(r"favorite-tracks", FavoriteTrackViewSet, basename="favorite-tracks")

urlpatterns = router.urls
