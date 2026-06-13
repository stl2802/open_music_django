from django.contrib import admin
from django.utils.html import format_html

from import_export import resources
from import_export.admin import ExportActionMixin
from simple_history.admin import SimpleHistoryAdmin

from .models import (
    Album,
    AlbumComment,
    AlbumRating,
    Genre,
    Track,
    TrackComment,
    TrackDislike,
    TrackFile,
    TrackLike,
    TrackRating,
)


class TrackResource(resources.ModelResource):
    class Meta:
        model = Track
        fields = (
            "id",
            "title",
            "artist__username",
            "group__name",
            "album__title",
            "duration",
            "genre__name",
            "status",
            "release_date",
            "is_explicit",
            "bitrate",
            "file_size",
            "file_type",
            "created_at",
        )
        export_order = (
            "id",
            "title",
            "artist__username",
            "album__title",
            "duration",
            "genre__name",
            "status",
            "release_date",
        )


class TrackFileInline(admin.TabularInline):
    model = TrackFile
    extra = 1
    fields = ("audio_file", "quality", "format", "file_size", "bitrate", "is_primary")
    readonly_fields = ("file_size",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):

    list_display = ("name", "get_subgenres_count", "get_tracks_count", "slug")
    list_filter = ("parent",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}

    def get_subgenres_count(self, obj):
        """Количество поджанров"""
        return obj.subgenres.count()

    get_subgenres_count.short_description = "Поджанры"

    def get_tracks_count(self, obj):
        """Количество треков в жанре"""
        return obj.tracks.count()

    get_tracks_count.short_description = "Треков"


class TrackInline(admin.TabularInline):
    """Инлайн для треков в альбоме"""

    model = Track
    extra = 0
    fields = ("title", "duration", "genre", "status", "is_explicit")
    readonly_fields = ("duration",)


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):

    list_display = ("title", "get_cover", "artist", "group", "release_date", "genre", "get_tracks_count", "created_at")
    list_filter = ("genre", "release_date", "created_at")
    search_fields = ("title", "artist__username", "group__name")
    date_hierarchy = "release_date"
    inlines = [TrackInline]

    fieldsets = (
        ("Основная информация", {"fields": ("title", "artist", "group", "cover", "genre")}),
        ("Детали", {"fields": ("release_date",)}),
    )

    def get_cover(self, obj):
        """Отображение обложки альбома"""
        if obj.cover:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.cover.url)
        return "-"

    get_cover.short_description = "Обложка"

    def get_tracks_count(self, obj):
        """Количество треков в альбоме"""
        return obj.tracks.count()

    get_tracks_count.short_description = "Треков"


@admin.register(Track)
class TrackAdmin(ExportActionMixin, SimpleHistoryAdmin):
    resource_class = TrackResource

    list_display = ("title", "get_artist_info", "album", "get_duration", "genre", "status", "is_explicit")
    list_filter = ("genre", "status", "is_explicit", "release_date")
    search_fields = ("title", "artist__username", "album__title")
    date_hierarchy = "release_date"
    inlines = [TrackFileInline]

    fieldsets = (
        ("Основная информация", {"fields": ("title", "artist", "group", "album", "genre")}),
        ("Метаданные", {"fields": ("duration", "bitrate", "file_size", "file_type")}),
        ("Статус и даты", {"fields": ("status", "release_date", "is_explicit")}),
    )

    readonly_fields = ("duration", "bitrate", "file_size")

    def get_artist_info(self, obj):
        """Информация об артисте"""
        if obj.artist:
            return format_html(
                "<strong>{}</strong><br><small>{}</small>",
                obj.artist.username,
                "Артист" if obj.artist.is_artist else "Пользователь",
            )
        elif obj.group:
            return format_html("<strong>Группа:</strong> {}", obj.group.name)
        return "Не указан"

    get_artist_info.short_description = "Исполнитель"

    def get_duration(self, obj):
        """Длительность в формате MM:SS"""
        if obj.duration:
            total_seconds = int(obj.duration.total_seconds())
            minutes = total_seconds // 60
            seconds = total_seconds % 60
            return f"{minutes}:{seconds:02d}"
        return "--:--"

    get_duration.short_description = "Длительность"

    actions = ["publish_tracks", "unpublish_tracks", "mark_as_explicit"]

    def publish_tracks(self, request, queryset):
        """Опубликовать треки"""
        updated = queryset.update(status="published")
        self.message_user(request, f"{updated} треков опубликовано.")

    publish_tracks.short_description = "Опубликовать"

    def unpublish_tracks(self, request, queryset):
        """Снять с публикации"""
        updated = queryset.update(status="draft")
        self.message_user(request, f"{updated} треков снято с публикации.")

    unpublish_tracks.short_description = "Снять с публикации"

    def mark_as_explicit(self, request, queryset):
        """Пометить как explicit"""
        updated = queryset.update(is_explicit=True)
        self.message_user(request, f"{updated} треков помечены как explicit.")

    mark_as_explicit.short_description = "Пометить как explicit"


@admin.register(TrackFile)
class TrackFileAdmin(admin.ModelAdmin):

    list_display = ("track", "get_file_info", "quality", "format", "get_file_size_mb", "bitrate", "is_primary")
    list_filter = ("quality", "format", "is_primary")
    search_fields = ("track__title",)

    def get_file_info(self, obj):
        """Информация о файле"""
        return format_html("<strong>{}</strong><br><small>{}</small>", obj.track.title, f"{obj.quality} {obj.format}")

    get_file_info.short_description = "Файл"

    def get_file_size_mb(self, obj):
        """Размер файла в МБ"""
        return f"{obj.file_size / (1024*1024):.2f} MB"

    get_file_size_mb.short_description = "Размер"

    actions = ["set_as_primary", "remove_primary"]

    def set_as_primary(self, request, queryset):
        """Установить как основной файл"""
        track_ids = queryset.values_list("track_id", flat=True).distinct()
        TrackFile.objects.filter(track_id__in=track_ids).update(is_primary=False)

        updated = queryset.update(is_primary=True)
        self.message_user(request, f"{updated} файлов установлены как основные.")

    set_as_primary.short_description = "Сделать основным"

    def remove_primary(self, request, queryset):
        """Убрать статус primary"""
        updated = queryset.update(is_primary=False)
        self.message_user(request, f"У {updated} файлов убран статус primary.")

    remove_primary.short_description = "Убрать primary"


@admin.register(TrackLike)
class TrackLikeAdmin(admin.ModelAdmin):

    list_display = ("user", "track", "liked_at")
    list_filter = ("liked_at",)
    search_fields = ("user__username", "track__title")
    date_hierarchy = "liked_at"


@admin.register(TrackDislike)
class TrackDislikeAdmin(admin.ModelAdmin):

    list_display = ("user", "track", "disliked_at")
    list_filter = ("disliked_at",)
    search_fields = ("user__username", "track__title")
    date_hierarchy = "disliked_at"


@admin.register(TrackComment)
class TrackCommentAdmin(admin.ModelAdmin):

    list_display = ("track", "user", "get_content_preview", "pinned", "created_at")
    list_filter = ("created_at", "pinned")
    search_fields = ("track__title", "user__username", "content")
    date_hierarchy = "created_at"

    def get_content_preview(self, obj):
        """Предпросмотр комментария"""
        return obj.content[:100] + "..." if len(obj.content) > 100 else obj.content

    get_content_preview.short_description = "Комментарий"


@admin.register(AlbumComment)
class AlbumCommentAdmin(admin.ModelAdmin):

    list_display = ("album", "user", "get_content_preview", "pinned", "created_at")
    list_filter = ("created_at", "pinned")
    search_fields = ("album__title", "user__username", "content")
    date_hierarchy = "created_at"

    def get_content_preview(self, obj):
        """Предпросмотр комментария"""
        return obj.content[:100] + "..." if len(obj.content) > 100 else obj.content

    get_content_preview.short_description = "Комментарий"


@admin.register(AlbumRating)
class AlbumRatingAdmin(admin.ModelAdmin):

    list_display = ("album", "user", "rating", "created_at", "updated_at")
    list_filter = ("rating", "created_at")
    search_fields = ("album__title", "user__username")
    date_hierarchy = "created_at"


@admin.register(TrackRating)
class TrackRatingAdmin(admin.ModelAdmin):

    list_display = ("track", "user", "rating", "created_at", "updated_at")
    list_filter = ("rating", "created_at")
    search_fields = ("track__title", "user__username")
    date_hierarchy = "created_at"
