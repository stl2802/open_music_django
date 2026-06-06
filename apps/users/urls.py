from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, BandViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='users')
router.register(r'bands', BandViewSet, basename='bands')

urlpatterns = [
    path('api/', include(router.urls)),
]
