from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    CustomUser, UserProfile, UserSubscription, Group, Comment,
    UserAnalytics, DailyStats, PlaybackSession, TrackAnalytics
)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'get_avatar', 'is_artist', \
                    'is_verified', 'is_staff', 'date_joined', 'get_stats')
    list_filter = ('is_artist', 'is_verified', 'is_staff', 'is_superuser', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    
    fieldsets = UserAdmin.fieldsets + (
        ('Дополнительная информация', {
            'fields': ('avatar', 'birth_date', 'phone', 'is_artist', 'is_verified')
        }),
    )
    
    readonly_fields = ('date_joined', 'last_login', 'get_stats')
    
    def get_avatar(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="30" height="30" style="border-radius: 50%;" />',\
                               obj.avatar.url)
        return 'Нет аватара'
    get_avatar.short_description = 'Аватар'
    
    def get_stats(self, obj):
        try:
            analytics = obj.useranalytics
            return format_html(
                                '<strong>Время:</strong> {}<br><strong>Треков найдено:</strong> {}<br><strong>Плейлистов:</strong> {}',\
                               analytics.total_listening_time,analytics.tracks_discovered,analytics.playlists_created)
        except:
            return 'Нет данных'
    get_stats.short_description = 'Статистика'
    
    actions = ['make_artist', 'make_verified', 'remove_artist_status']
    
    def make_artist(self, request, queryset):
        """Сделать артистом"""
        updated = queryset.update(is_artist=True)
        self.message_user(request, f'{updated} пользователей стали артистами.')
    make_artist.short_description = 'Сделать артистом'
    
    def make_verified(self, request, queryset):
        """Верифицировать пользователей"""
        updated = queryset.update(is_verified=True)
        self.message_user(request, f'{updated} пользователей верифицированы.')
    make_verified.short_description = 'Верифицировать'
    
    def remove_artist_status(self, request, queryset):
        """Убрать статус артиста"""
        updated = queryset.update(is_artist=False)
        self.message_user(request, f'У {updated} пользователей убран статус артиста.')
    remove_artist_status.short_description = 'Убрать статус артиста'

class UserProfileInline(admin.StackedInline):
    """Инлайн для профиля пользователя"""
    model = UserProfile
    extra = 0
    fields = ('bio', 'location', 'website', 'about','lovest_track', 'lovest_artist', 'auditioned_time')
    

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Админка профилей пользователей"""
    
    list_display = (
        'user', 'get_user_type', 'location', 'get_listening_time', 
        'get_favorite_genres_count', 'get_subscribers_count'
    )
    list_filter = ('user__is_artist', 'user__is_verified')
    search_fields = ('user__username', 'user__email', 'location', 'bio')
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('user', 'bio', 'about', 'location', 'website')
        }),
        ('Предпочтения', {
            'fields': ('lovest_track', 'lovest_artist', 'favourite_genres')
        }),
        ('Статистика', {
            'fields': ('auditioned_time', 'subscribers', 'playlists')
        }),
    )
    
    filter_horizontal = ('favourite_genres', 'subscribers', 'playlists')
    
    def get_user_type(self, obj):
        """Тип пользователя"""
        if obj.user.is_artist:
            return 'Артист'
        return 'Слушатель'
    get_user_type.short_description = 'Тип'
    
    def get_listening_time(self, obj):
        """Время прослушивания в часах"""
        hours = obj.auditioned_time // 3600
        return f'{hours} ч.'
    get_listening_time.short_description = 'Время прослушивания'
    
    def get_favorite_genres_count(self, obj):
        """Количество любимых жанров"""
        return obj.favourite_genres.count()
    get_favorite_genres_count.short_description = 'Жанров'
    
    def get_subscribers_count(self, obj):
        """Количество подписчиков"""
        return obj.subscribers.count()
    get_subscribers_count.short_description = 'Подписчиков'


@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('subscriber', 'target_user', 'get_target_type', 'created_at')
    list_filter = ('target_user__is_artist', 'created_at')
    search_fields = ('subscriber__username', 'target_user__username')
    date_hierarchy = 'created_at'
    
    def get_target_type(self, obj):
        """На кого подписан"""
        if obj.target_user.is_artist:
            return 'Артист'
        return 'Слушатель'
    get_target_type.short_description = 'Тип цели'


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_members_count', 'created_at')
    search_fields = ('name',)
    filter_horizontal = ('members',)
    date_hierarchy = 'created_at'
    
    def get_members_count(self, obj):
        """Количество участников"""
        return obj.members.count()
    get_members_count.short_description = 'Участников'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('get_short_content', 'user', 'pinned', 'created_at')
    list_filter = ('pinned', 'created_at')
    search_fields = ('content', 'user__username')
    date_hierarchy = 'created_at'
    
    def get_short_content(self, obj):
        """Короткое содержание комментария"""
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    get_short_content.short_description = 'Содержание'
    
    actions = ['pin_comments', 'unpin_comments']
    
    def pin_comments(self, request, queryset):
        """Закрепить комментарии"""
        updated = queryset.update(pinned=True)
        self.message_user(request, f'{updated} комментариев закреплено.')
    pin_comments.short_description = 'Закрепить'
    
    def unpin_comments(self, request, queryset):
        """Открепить комментарии"""
        updated = queryset.update(pinned=False)
        self.message_user(request, f'{updated} комментариев откреплено.')
    unpin_comments.short_description = 'Открепить'


@admin.register(UserAnalytics)
class UserAnalyticsAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'total_listening_time', 'tracks_discovered', 
        'playlists_created', 'get_top_genre'
    )
    list_filter = ('user__is_artist',)
    search_fields = ('user__username',)
    readonly_fields = ('user',)
    
    def get_top_genre(self, obj):
        """Топ жанр пользователя"""
        if obj.favorite_genres:
            top_genre = max(obj.favorite_genres.items(), key=lambda x: x[1], default=None)
            return f'{top_genre[0]} ({top_genre[1]}%)' if top_genre else 'Нет данных'
        return 'Нет данных'
    get_top_genre.short_description = 'Топ жанр'


@admin.register(DailyStats)
class DailyStatsAdmin(admin.ModelAdmin):    
    list_display = (
        'date', 'total_plays', 'unique_users', 'new_registrations', 
        'new_tracks_uploaded', 'total_listening_time'
    )
    date_hierarchy = 'date'
    ordering = ('-date',)
    
    def has_add_permission(self, request):
        """Запрещаем ручное добавление - только через автоматику"""
        return False


@admin.register(PlaybackSession)
class PlaybackSessionAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'track', 'started_at', 'duration_listened', 
        'completed', 'source'
    )
    list_filter = ('completed', 'source', 'started_at')
    search_fields = ('user__username', 'track__title')
    date_hierarchy = 'started_at'
    readonly_fields = ('started_at',)


@admin.register(TrackAnalytics)
class TrackAnalyticsAdmin(admin.ModelAdmin):
    list_display = (
        'track', 'total_plays', 'unique_listeners', 
        'completion_rate', 'skip_rate', 'updated_at'
    )
    search_fields = ('track__title', 'track__artist__username')
    readonly_fields = ('track', 'updated_at')
    
    def has_add_permission(self, request):
        """Запрещаем ручное добавление"""
        return False

admin.site.site_header = 'Open Music - Админ панель'
admin.site.site_title = 'Open Music Admin'
admin.site.index_title = 'Управление музыкальной платформой'