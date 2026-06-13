from rest_framework.routers import DefaultRouter

from .views import BandViewSet, UserViewSet

router = DefaultRouter()
router.register(r"users", UserViewSet, basename="users")
router.register(r"bands", BandViewSet, basename="bands")

urlpatterns = router.urls
