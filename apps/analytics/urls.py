from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserAnalyticsViewSet, DailyStatsViewSet, 
    PlaybackSessionViewSet, TrackAnalyticsViewSet
)

router = DefaultRouter()
router.register(r'users', UserAnalyticsViewSet, basename='user-analytics')
router.register(r'daily', DailyStatsViewSet, basename='daily-stats')
router.register(r'sessions', PlaybackSessionViewSet, basename='playback-sessions')
router.register(r'tracks', TrackAnalyticsViewSet, basename='track-analytics')

urlpatterns = [
    path('', include(router.urls)),
]
