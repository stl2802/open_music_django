from django.urls import path

from rest_framework.routers import DefaultRouter

from .views import SecureDownloadView, TrackCommentViewSet, TrackFileViewSet, TrackViewSet

router = DefaultRouter()
router.register(r"tracks", TrackViewSet, basename="tracks")
router.register(r"track-files", TrackFileViewSet, basename="track-files")
router.register(r"track-comments", TrackCommentViewSet, basename="track-comments")

urlpatterns = router.urls + [
    path("download/<str:token>/", SecureDownloadView.as_view(), name="secure-download"),
]
