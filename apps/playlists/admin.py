from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Playlist, PlaylistTrack, PlaylistFollow, 
    PlaylistCategory, FavoriteTrack, RecentlyPlayed
)


class PlaylistTrackInline(admin.TabularInline):
    """Инлайн для треков в плейлисте"""
    model = PlaylistTrack
    extra = 1
    fields = ('track', 'added_at')
    readonly_fields = ('added_at',)


class PlaylistFollowInline(admin.TabularInline):
    """Инлайн для подписчиков плейлиста"""
    model = PlaylistFollow
    extra = 0
    fields = ('user', 'followed_at')
    readonly_fields = ('followed_at',)


@admin.register(Playlist)
class PlaylistAdmin(admin.ModelAdmin):
    """Админка плейлистов"""
    
    list_display = (
        'title', 'owner', 'get_cover', 'get_tracks_count', 
        'get_followers_count', 'is_public', 'is_collaborative', 'created_at'
    )
    list_filter = ('is_public', 'is_collaborative', 'created_at')
    search_fields = ('title', 'owner__username', 'description')
    date_hierarchy = 'created_at'
    inlines = [PlaylistTrackInline, PlaylistFollowInline]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'owner', 'description', 'cover_image')
        }),
        ('Настройки', {
            'fields': ('is_public', 'is_collaborative')
        }),
    )
    
    def get_cover(self, obj):
        """Отображение обложки плейлиста"""
        if obj.cover_image:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover;" />',
                obj.cover_image.url
            )
        return '-'
    get_cover.short_description = 'Обложка'
    
    def get_tracks_count(self, obj):
        """Количество треков в плейлисте"""
        return obj.tracks.count()
    get_tracks_count.short_description = 'Треков'
    
    def get_followers_count(self, obj):
        """Количество подписчиков"""
        return obj.followers.count()
    get_followers_count.short_description = 'Подписчиков'
    
    actions = ['make_public', 'make_private', 'make_collaborative']
    
    def make_public(self, request, queryset):
        """Сделать публичными"""
        updated = queryset.update(is_public=True)
        self.message_user(request, f'{updated} плейлистов сделано публичными.')
    make_public.short_description = 'Сделать публичными'
    
    def make_private(self, request, queryset):
        """Сделать приватными"""
        updated = queryset.update(is_public=False)
        self.message_user(request, f'{updated} плейлистов сделано приватными.')
    make_private.short_description = 'Сделать приватными'
    
    def make_collaborative(self, request, queryset):
        """Сделать совместными"""
        updated = queryset.update(is_collaborative=True)
        self.message_user(request, f'{updated} плейлистов сделано совместными.')
    make_collaborative.short_description = 'Сделать совместными'


@admin.register(PlaylistTrack)
class PlaylistTrackAdmin(admin.ModelAdmin):
    """Админка треков в плейлистах"""
    
    list_display = ('playlist', 'track', 'get_track_info', 'added_at')
    list_filter = ('added_at', 'playlist__is_public')
    search_fields = ('playlist__title', 'track__title', 'track__artist__username')
    date_hierarchy = 'added_at'
    
    def get_track_info(self, obj):
        """Информация о треке"""
        return format_html(
            '<strong>{}</strong><br><small>👤 {}</small>',
            obj.track.title,
            obj.track.artist.username if obj.track.artist else 'Неизвестен'
        )
    get_track_info.short_description = 'Трек'


@admin.register(PlaylistFollow)
class PlaylistFollowAdmin(admin.ModelAdmin):
    """Админка подписок на плейлисты"""
    
    list_display = ('user', 'playlist', 'get_playlist_info', 'followed_at')
    list_filter = ('followed_at', 'playlist__is_public')
    search_fields = ('user__username', 'playlist__title', 'playlist__owner__username')
    date_hierarchy = 'followed_at'
    
    def get_playlist_info(self, obj):
        """Информация о плейлисте"""
        return format_html(
            '<strong>{}</strong><br><small>👤 {} | 🎵 {} треков</small>',
            obj.playlist.title,
            obj.playlist.owner.username,
            obj.playlist.tracks.count()
        )
    get_playlist_info.short_description = 'Плейлист'


@admin.register(PlaylistCategory)
class PlaylistCategoryAdmin(admin.ModelAdmin):
    """Админка категорий плейлистов"""
    
    list_display = ('name', 'get_playlists_count', 'description')
    search_fields = ('name', 'description')
    
    def get_playlists_count(self, obj):
        """Количество плейлистов в категории"""
        # Если есть связь с плейлистами через ForeignKey
        return getattr(obj, 'playlists', {}).count() if hasattr(obj, 'playlists') else 0
    get_playlists_count.short_description = 'Плейлистов'


@admin.register(FavoriteTrack)
class FavoriteTrackAdmin(admin.ModelAdmin):
    """Админка избранных треков"""
    
    list_display = ('user', 'track', 'get_track_info', 'volume_level', 'added_at')
    list_filter = ('added_at', 'volume_level')
    search_fields = ('user__username', 'track__title', 'track__artist__username')
    date_hierarchy = 'added_at'
    
    def get_track_info(self, obj):
        """Информация о треке"""
        return format_html(
            '<strong>{}</strong><br><small>👤 {} | 🔊 {}%</small>',
            obj.track.title,
            obj.track.artist.username if obj.track.artist else 'Неизвестен',
            int(obj.volume_level * 100)
        )
    get_track_info.short_description = 'Трек'
    
    actions = ['reset_volume']
    
    def reset_volume(self, request, queryset):
        """Сбросить громкость до 100%"""
        updated = queryset.update(volume_level=1.0)
        self.message_user(request, f'Громкость сброшена для {updated} треков.')
    reset_volume.short_description = 'Сбросить громкость'


@admin.register(RecentlyPlayed)
class RecentlyPlayedAdmin(admin.ModelAdmin):
    """Админка недавно прослушанных треков"""
    
    list_display = ('user', 'track', 'get_track_info', 'played_at')
    list_filter = ('played_at',)
    search_fields = ('user__username', 'track__title', 'track__artist__username')
    date_hierarchy = 'played_at'
    
    def get_track_info(self, obj):
        """Информация о треке"""
        return format_html(
            '<strong>{}</strong><br><small>👤 {}</small>',
            obj.track.title,
            obj.track.artist.username if obj.track.artist else 'Неизвестен'
        )
    get_track_info.short_description = 'Трек'
    
    actions = ['clear_history']
    
    def clear_history(self, request, queryset):
        """Очистить историю"""
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f'Удалено {count} записей из истории.')
    clear_history.short_description = 'Очистить историю'
    
    def has_add_permission(self, request):
        """Запрещаем ручное добавление"""
        return False