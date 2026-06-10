from rest_framework import serializers
from .models import UserAnalytics, DailyStats, PlaybackSession, TrackAnalytics


class UserAnalyticsSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    class Meta:
        model = UserAnalytics
        fields = [
            'id', 'user', 'username', 'total_listening_time', 
            'favorite_genres', 'listening_patterns', 'tracks_discovered', 
            'playlists_created', 'updated_at'
        ]
        read_only_fields = ['id', 'updated_at']

class DailyStatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyStats
        fields = [
            'id', 'date', 'total_plays', 'unique_users', 
            'new_registrations', 'new_tracks_uploaded', 
            'total_listening_time', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

class PlaybackSessionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    track_title = serializers.CharField(source='track.title', read_only=True)
    
    class Meta:
        model = PlaybackSession
        fields = [
            'id', 'user', 'username', 'track', 'track_title',
            'started_at', 'ended_at', 'duration_listened', 
            'completed', 'source', 'final_volume'
        ]
        read_only_fields = ['id', 'started_at']

class TrackAnalyticsSerializer(serializers.ModelSerializer):
    track_title = serializers.CharField(source='track.title', read_only=True)
    artist_name = serializers.CharField(source='track.artist.username', read_only=True)
    
    class Meta:
        model = TrackAnalytics
        fields = [
            'id', 'track', 'track_title', 'artist_name',
            'total_plays', 'unique_listeners', 'completion_rate', 
            'skip_rate', 'avg_listening_position', 'updated_at'
        ]
        read_only_fields = ['id', 'updated_at']
