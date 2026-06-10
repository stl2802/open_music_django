from rest_framework import serializers
from .models import SiteSettings


class SiteSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteSettings
        fields = [
            'id', 'site_name', 'site_description', 'site_logo',
            'company_name', 'company_description', 'company_address',
            'contact_email', 'support_email', 'contact_phone',
            'facebook_url', 'twitter_url', 'instagram_url', 'youtube_url',
            'privacy_policy_url', 'terms_of_service_url',
            'maintenance_mode', 'maintenance_message',
            'max_upload_size_mb', 'max_playlist_tracks',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
