from django.contrib import admin

from import_export import resources
from import_export.admin import ExportActionMixin

from .models import DailyStats, PlaybackSession, TrackAnalytics, UserAnalytics


class PlaybackSessionResource(resources.ModelResource):
    class Meta:
        model = PlaybackSession
        fields = (
            "id",
            "user__username",
            "track__title",
            "track__artist__username",
            "started_at",
            "ended_at",
            "duration_listened",
            "completed",
            "source",
            "final_volume",
        )
        export_order = (
            "id",
            "user__username",
            "track__title",
            "started_at",
            "duration_listened",
            "completed",
            "source",
        )


@admin.register(UserAnalytics)
class UserAnalyticsAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "total_listening_time",
        "tracks_discovered",
        "playlists_created",
        "get_top_genre",
        "updated_at",
    )
    list_filter = ("updated_at",)
    search_fields = ("user__username", "user__email")
    readonly_fields = ("user", "created_at", "updated_at")

    fieldsets = (
        ("Пользователь", {"fields": ("user",)}),
        ("Статистика", {"fields": ("total_listening_time", "tracks_discovered", "playlists_created")}),
        ("Предпочтения", {"fields": ("favorite_genres", "listening_patterns")}),
        ("Служебная информация", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    def get_top_genre(self, obj):
        if obj.favorite_genres:
            top_genre = max(obj.favorite_genres.items(), key=lambda x: x[1], default=None)
            return f"{top_genre[0]} ({top_genre[1]}%)" if top_genre else "Нет данных"
        return "Нет данных"

    get_top_genre.short_description = "Топ жанр"

    def has_add_permission(self, request):
        return False


@admin.register(DailyStats)
class DailyStatsAdmin(admin.ModelAdmin):
    list_display = (
        "date",
        "total_plays",
        "unique_users",
        "new_registrations",
        "new_tracks_uploaded",
        "total_listening_time",
    )
    list_filter = ("date",)
    date_hierarchy = "date"
    ordering = ("-date",)
    readonly_fields = ("created_at",)

    def has_add_permission(self, request):
        return False


@admin.register(PlaybackSession)
class PlaybackSessionAdmin(ExportActionMixin, admin.ModelAdmin):
    resource_class = PlaybackSessionResource
    list_display = ("user", "track", "started_at", "duration_listened", "completed", "source", "final_volume")
    list_filter = ("completed", "source", "started_at")
    search_fields = ("user__username", "track__title")
    date_hierarchy = "started_at"
    readonly_fields = ("started_at",)

    fieldsets = (
        ("Основная информация", {"fields": ("user", "track", "source")}),
        ("Время", {"fields": ("started_at", "ended_at", "duration_listened")}),
        ("Статус", {"fields": ("completed", "final_volume")}),
    )


@admin.register(TrackAnalytics)
class TrackAnalyticsAdmin(admin.ModelAdmin):
    list_display = ("track", "total_plays", "unique_listeners", "completion_rate", "skip_rate", "updated_at")
    list_filter = ("updated_at",)
    search_fields = ("track__title", "track__artist__username")
    readonly_fields = ("track", "created_at", "updated_at")
    ordering = ("-total_plays",)

    fieldsets = (
        ("Трек", {"fields": ("track",)}),
        ("Статистика прослушиваний", {"fields": ("total_plays", "unique_listeners")}),
        ("Поведенческие метрики", {"fields": ("completion_rate", "skip_rate", "avg_listening_position")}),
        ("Служебная информация", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    def has_add_permission(self, request):
        return False
