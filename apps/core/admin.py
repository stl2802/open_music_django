from django.contrib import admin
from .models import SiteSettings


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """Админка настроек сайта"""
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('site_name', 'site_description', 'site_logo')
        }),
        ('Информация о компании', {
            'fields': ('company_name', 'company_description', 'company_address')
        }),
        ('Контактная информация', {
            'fields': ('contact_email', 'support_email', 'contact_phone')
        }),
        ('Социальные сети', {
            'fields': ('facebook_url', 'twitter_url', 'instagram_url', 'youtube_url'),
            'classes': ('collapse',)
        }),
        ('Юридическая информация', {
            'fields': ('privacy_policy_url', 'terms_of_service_url'),
            'classes': ('collapse',)
        }),
        ('Технические настройки', {
            'fields': ('maintenance_mode', 'maintenance_message', 'max_upload_size_mb', 'max_playlist_tracks'),
            'classes': ('collapse',)
        }),
        ('Служебная информация', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')
    
    def has_add_permission(self, request):
        """Запрещаем создание новых записей"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Запрещаем удаление"""
        return False
