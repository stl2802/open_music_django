from django.db.models import Avg, Count, Sum

from django_filters.rest_framework.backends import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .filters import PlaybackSessionFilter
from .models import DailyStats, PlaybackSession, TrackAnalytics, UserAnalytics
from .serializers import (
    DailyStatsSerializer,
    PlaybackSessionSerializer,
    TrackAnalyticsSerializer,
    UserAnalyticsSerializer,
)


class IsAdminUser(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == "admin"


@extend_schema_view(
    list=extend_schema(tags=["Analytics"]),
    retrieve=extend_schema(tags=["Analytics"]),
)
class UserAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UserAnalyticsSerializer
    permission_classes = [IsAdminUser]
    queryset = UserAnalytics.objects.select_related("user").all()

    @action(detail=False, methods=["get"])
    def top_listeners(self, request):
        limit = int(request.query_params.get("limit", 10))
        top_users = self.get_queryset().order_by("-total_listening_time")[:limit]
        serializer = self.get_serializer(top_users, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        stats = self.get_queryset().aggregate(
            total_users=Count("id"),
            total_playlists=Sum("playlists_created"),
            total_tracks_discovered=Sum("tracks_discovered"),
        )
        return Response(stats)


@extend_schema_view(
    list=extend_schema(tags=["Analytics"]),
    retrieve=extend_schema(tags=["Analytics"]),
)
class DailyStatsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DailyStatsSerializer
    permission_classes = [IsAdminUser]
    queryset = DailyStats.objects.all()

    @action(detail=False, methods=["get"])
    def last_week(self, request):
        from datetime import datetime, timedelta

        week_ago = datetime.now().date() - timedelta(days=7)
        stats = self.get_queryset().filter(date__gte=week_ago).order_by("date")
        serializer = self.get_serializer(stats, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        stats = self.get_queryset().aggregate(
            total_plays=Sum("total_plays"),
            total_registrations=Sum("new_registrations"),
            total_tracks=Sum("new_tracks_uploaded"),
            avg_daily_users=Avg("unique_users"),
        )
        return Response(stats)


@extend_schema_view(
    list=extend_schema(tags=["Analytics"]),
    retrieve=extend_schema(tags=["Analytics"]),
)
class PlaybackSessionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PlaybackSessionSerializer
    permission_classes = [IsAuthenticated]
    queryset = PlaybackSession.objects.none()
    filter_backends = [DjangoFilterBackend]
    filterset_class = PlaybackSessionFilter

    def get_queryset(self):
        user = self.request.user
        if user.role == "admin":
            return PlaybackSession.objects.select_related("user", "track").all()
        return PlaybackSession.objects.filter(user=user).select_related("track")

    @action(detail=False, methods=["get"])
    def my_history(self, request):
        sessions = self.get_queryset().order_by("-started_at")[:50]
        serializer = self.get_serializer(sessions, many=True)
        return Response(serializer.data)


@extend_schema_view(
    list=extend_schema(tags=["Analytics"]),
    retrieve=extend_schema(tags=["Analytics"]),
)
class TrackAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TrackAnalyticsSerializer
    queryset = TrackAnalytics.objects.select_related("track", "track__artist").all()

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsAuthenticated()]
        return [IsAdminUser()]

    @action(detail=False, methods=["get"])
    def top_tracks(self, request):
        limit = int(request.query_params.get("limit", 10))
        top_tracks = self.get_queryset().order_by("-total_plays")[:limit]
        serializer = self.get_serializer(top_tracks, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def trending(self, request):
        limit = int(request.query_params.get("limit", 10))
        trending = self.get_queryset().filter(total_plays__gte=10).order_by("-completion_rate", "-total_plays")[:limit]
        serializer = self.get_serializer(trending, many=True)
        return Response(serializer.data)
