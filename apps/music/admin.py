from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.urls import reverse
from .models import (
    Genre, Album, Track, TrackFile, TrackPlay, TrackLike,
    TrackDislike, TrackComment
)


class TrackFileInline(admin.TabularInline):
    """Инлайн для аудиофайлов трека"""
    model = TrackFile
    extra = 1
    fields = ('audio_file', 'quality', 'format', 'file_size', 'bitrate', 'is_primary')
    readonly_fields = ('file_size',)
    

@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    """Админка жанров"""
    
    list_display = ('name', 'get_subgenres_count', 'get_tracks_count', 'slug')
    list_filter = ('parent',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    
    def get_subgenres_count(self, obj):
        """Количество поджанров"""
        return obj.subgenres.count()
    get_subgenres_count.short_description = 'Поджанры'
    
    def get_tracks_count(self, obj):
        """Количество треков в жанре"""
        return obj.tracks.count()
    get_tracks_count.short_description = 'Треков'


class TrackInline(admin.TabularInline):
    """Инлайн для треков в альбоме"""
    model = Track
    extra = 0
    fields = ('title', 'duration', 'genre', 'status', 'is_explicit')
    readonly_fields = ('duration',)


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
    """Админка альбомов"""
    
    list_display = (
        'title', 'get_cover', 'artist', 'group', 'release_date', 
        'genre', 'get_tracks_count', 'created_at'
    )
    list_filter = ('genre', 'release_date', 'created_at')
    search_fields = ('title', 'artist__username', 'group__name')
    date_hierarchy = 'release_date'
    inlines = [TrackInline]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'artist', 'group', 'cover', 'genre')
        }),
        ('Детали', {
            'fields': ('release_date', 'description')
        }),
    )
    
    def get_cover(self, obj):
        """Отображение обложки альбома"""
        if obj.cover:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover;" />',
                obj.cover.url
            )
        return '-'
    get_cover.short_description = 'Обложка'
    
    def get_tracks_count(self, obj):
        """Количество треков в альбоме"""
        return obj.tracks.count()
    get_tracks_count.short_description = 'Треков'
    
    actions = ['mark_as_single', 'mark_as_album']
    
    def mark_as_single(self, request, queryset):
        """Пометить как сингл"""
        for album in queryset:
            album.album_type = 'single'
            album.save()
        self.message_user(request, f'{queryset.count()} альбомов помечены как синглы.')
    mark_as_single.short_description = 'Пометить как сингл'
    
    def mark_as_album(self, request, queryset):
        """Пометить как альбом"""
        for album in queryset:
            album.album_type = 'album'
            album.save()
        self.message_user(request, f'{queryset.count()} альбомов помечены как альбомы.')
    mark_as_album.short_description = 'Пометить как альбом'


@admin.register(Track)
class TrackAdmin(admin.ModelAdmin):
    """Админка треков"""
    
    list_display = (
        'title', 'get_artist_info', 'album', 'get_duration', 
        'genre', 'status', 'is_explicit'
    )
    list_filter = ('genre', 'status', 'is_explicit', 'release_date')
    search_fields = ('title', 'artist__username', 'album__title')
    date_hierarchy = 'release_date'
    inlines = [TrackFileInline]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'artist', 'group', 'album', 'genre')
        }),
        ('Метаданные', {
            'fields': ('duration', 'bitrate', 'file_size', 'file_type')
        }),
        ('Статус и даты', {
            'fields': ('status', 'release_date', 'is_explicit')
        }),
    )
    
    readonly_fields = ('duration', 'bitrate', 'file_size')
    
    def get_artist_info(self, obj):
        """Информация об артисте"""
        if obj.artist:
            return format_html(
                '<strong>{}</strong><br><small>{}</small>',
                obj.artist.username,
                'Артист' if obj.artist.is_artist else 'Пользователь'
            )
        elif obj.group:
            return format_html('<strong>Группа:</strong> {}', obj.group.name)
        return 'Не указан'
    get_artist_info.short_description = 'Исполнитель'
    
    def get_duration(self, obj):
        """Длительность в формате MM:SS"""
        if obj.duration:
            total_seconds = int(obj.duration.total_seconds())
            minutes = total_seconds // 60
            seconds = total_seconds % 60
            return f'{minutes}:{seconds:02d}'
        return '--:--'
    get_duration.short_description = 'Длительность'
    
    actions = ['publish_tracks', 'unpublish_tracks', 'mark_as_explicit']
    
    def publish_tracks(self, request, queryset):
        """Опубликовать треки"""
        updated = queryset.update(status='published')
        self.message_user(request, f'{updated} треков опубликовано.')
    publish_tracks.short_description = 'Опубликовать'
    
    def unpublish_tracks(self, request, queryset):
        """Снять с публикации"""
        updated = queryset.update(status='draft')
        self.message_user(request, f'{updated} треков снято с публикации.')
    unpublish_tracks.short_description = 'Снять с публикации'
    
    def mark_as_explicit(self, request, queryset):
        """Пометить как explicit"""
        updated = queryset.update(is_explicit=True)
        self.message_user(request, f'{updated} треков помечены как explicit.')
    mark_as_explicit.short_description = 'Пометить как explicit'


@admin.register(TrackFile)
class TrackFileAdmin(admin.ModelAdmin):
    """Админка аудиофайлов"""
    
    list_display = (
        'track', 'get_file_info', 'quality', 'format', 
        'get_file_size_mb', 'bitrate', 'is_primary'
    )
    list_filter = ('quality', 'format', 'is_primary')
    search_fields = ('track__title',)
    
    def get_file_info(self, obj):
        """Информация о файле"""
        return format_html(
            '<strong>{}</strong><br><small>{}</small>',
            obj.track.title,
            f'{obj.quality} {obj.format}'
        )
    get_file_info.short_description = 'Файл'
    
    def get_file_size_mb(self, obj):
        """Размер файла в МБ"""
        return f'{obj.file_size / (1024*1024):.2f} MB'
    get_file_size_mb.short_description = 'Размер'
    
    actions = ['set_as_primary', 'remove_primary']
    
    def set_as_primary(self, request, queryset):
        """Установить как основной файл"""
        track_ids = queryset.values_list('track_id', flat=True).distinct()
        TrackFile.objects.filter(track_id__in=track_ids).update(is_primary=False)
        
        updated = queryset.update(is_primary=True)
        self.message_user(request, f'{updated} файлов установлены как основные.')
    set_as_primary.short_description = 'Сделать основным'
    
    def remove_primary(self, request, queryset):
        """Убрать статус primary"""
        updated = queryset.update(is_primary=False)
        self.message_user(request, f'У {updated} файлов убран статус primary.')
    remove_primary.short_description = 'Убрать primary'


@admin.register(TrackPlay)
class TrackPlayAdmin(admin.ModelAdmin):
    """Админка прослушиваний"""
    
    list_display = ('user', 'track', 'played_at', 'get_volume')
    list_filter = ('played_at',)
    search_fields = ('user__username', 'track__title')
    date_hierarchy = 'played_at'
    
    def get_volume(self, obj):
        """Отображение громкости"""
        if obj.volume:
            volume_percent = int(obj.volume * 100)
            return f'{volume_percent}%'
        return '--'
    get_volume.short_description = 'Громкость'


@admin.register(TrackLike)
class TrackLikeAdmin(admin.ModelAdmin):
    """Админка лайков"""
    
    list_display = ('user', 'track', 'liked_at')
    list_filter = ('liked_at',)
    search_fields = ('user__username', 'track__title')
    date_hierarchy = 'liked_at'


@admin.register(TrackDislike)
class TrackDislikeAdmin(admin.ModelAdmin):
    """Админка дизлайков"""
    
    list_display = ('user', 'track', 'disliked_at')
    list_filter = ('disliked_at',)
    search_fields = ('user__username', 'track__title')
    date_hierarchy = 'disliked_at'


@admin.register(TrackComment)
class TrackCommentAdmin(admin.ModelAdmin):
    """Админка комментариев к трекам"""
    
    list_display = ('track', 'comment', 'get_comment_content', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('track__title', 'comment__content')
    date_hierarchy = 'created_at'
    
    def get_comment_content(self, obj):
        """Содержание комментария"""
        return obj.comment.content[:100] + '...' if len(obj.comment.content) > 100 else obj.comment.content
    get_comment_content.short_description = 'Комментарий'