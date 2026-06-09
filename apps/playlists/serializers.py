from django.db.models import Count
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from django.core.files.images import get_image_dimensions
from django.core.cache import cache
from django.conf import settings
import os
from .models import *
from apps.users.models import CustomUser

class PlaylistSerializer(serializers.ModelSerializer):
    owner = serializers.HiddenField(
        default=serializers.CurrentUserDefault(),
        write_only=True
    )
    owner_info = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = Playlist
        fields = [
            'id', 'title', 'description', 'created_at', 'updated_at', 
            'cover_image', 'is_collaborative', 'owner_info', 'owner', 'is_public'
        ]
    
    def validate_title(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError(
                "Название должно содержать минимум 2 символа"
            )
        
        if len(value) > 100:
            raise serializers.ValidationError(
                "Название не должно превышать 100 символов"
            )
        
        return value.strip()
    
    def validate_description(self, value):
        if value and len(value) > 500:
            raise serializers.ValidationError(
                "Описание не должно превышать 500 символов"
            )
        
        return value.strip() if value else value
    
    def validate_cover_image(self, value):
        if not value:
            return value
        
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Размер изображения не должен превышать 5MB"
            )
        
        allowed_formats = ['JPEG', 'JPG', 'PNG', 'WEBP']
        try:
            from PIL import Image
            img = Image.open(value)
            if img.format not in allowed_formats:
                raise serializers.ValidationError(
                    f"Поддерживаемые форматы: {', '.join(allowed_formats)}"
                )
            
            width, height = img.size
            if width < 200 or height < 200:
                raise serializers.ValidationError(
                    "Минимальный размер изображения: 200x200 пикселей"
                )
            
            if width > 2000 or height > 2000:
                raise serializers.ValidationError(
                    "Максимальный размер изображения: 2000x2000 пикселей"
                )
            
        except Exception as e:
            raise serializers.ValidationError(
                "Невозможно обработать изображение. Проверьте формат файла."
            )
        
        return value
    
    def validate(self, attrs):
        request = self.context.get('request')
        
        if not attrs.get('is_public', True) and not request.user.is_authenticated:
            raise serializers.ValidationError({
                'is_public': 'Только авторизованные пользователи могут создавать приватные плейлисты'
            })
        
        title = attrs.get('title')
        if title and request.user.is_authenticated:
            existing = Playlist.objects.filter(
                title__iexact=title,
                owner=request.user
            )
            
            if self.instance:
                existing = existing.exclude(pk=self.instance.pk)
            
            if existing.exists():
                raise serializers.ValidationError({
                    'title': 'У вас уже есть плейлист с таким названием'
                })
        
        tracks = attrs.get('tracks', [])
        if tracks:
            self._validate_duplicate_playlists_by_tracks(tracks)
        
        return attrs
    
    def _validate_duplicate_playlists_by_tracks(self, tracks):
        request = self.context.get('request')
        if not request.user.is_authenticated:
            raise serializers.ValidationError({
                    'title': 'вы не авторизированны'
                })
        
        track_ids = set()
        for track in tracks:
            if hasattr(track, 'id'):
                track_ids.add(track.id)
            elif isinstance(track, dict) and 'id' in track:
                track_ids.add(track['id'])
            else:
                track_ids.add(int(track))
        
        if len(track_ids) == 0:
            return 
        
        user_playlists = Playlist.objects.filter(
            owner=request.user
        ).annotate(
            tracks_count=Count('tracks')
        ).filter(
            tracks_count=len(track_ids)
        )
        
        if self.instance:
            user_playlists = user_playlists.exclude(pk=self.instance.pk)
        
        for playlist in user_playlists:
            playlist_track_ids = set(
                playlist.tracks.values_list('track_id', flat=True)
            )
            
            if playlist_track_ids == track_ids:
                raise serializers.ValidationError({
                    'tracks': f'У вас уже есть плейлист "{playlist.title}" с таким же набором треков'
                })

    def get_owner_info(self,obj):
        request = self.context.get('request')
        if (obj.is_public or 
            (request and obj.owner == request.user) or
            (request and request.user.role == 'admin')):
            return {
                'id': obj.owner.id,
                'username': obj.owner.username,
                'avatar': obj.owner.avatar.url if obj.owner.avatar else None
            }
        return {'private': True}
    
class PlaylistTrackSerializer(serializers.ModelSerializer):
    MAX_TRACKS_LIMIT = 1000 
    track_info = serializers.SerializerMethodField(read_only=True)
    playlist_info = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = PlaylistTrack
        fields = ['id', 'playlist', 'track', 'added_at', 'track_info', 'playlist_info']
        read_only_fields = ['added_at']
    
    def validate_playlist(self, value):
        request = self.context.get('request')
        
        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(
                "Необходима авторизация для добавления треков"
            )
        
        if value.owner != request.user and not value.is_collaborative:
            raise serializers.ValidationError(
                "Вы не можете добавлять треки в этот плейлист"
            )
        
        if value.is_collaborative and not value.is_public:
            # Дополнительные проверки для приватных совместных плейлистов
            pass
            
        return value
    
    def validate_track(self, value):
        if hasattr(value, 'status') and value.status != 'published':
            raise serializers.ValidationError(
                "Можно добавлять только опубликованные треки"
            )
        
        if not value or not hasattr(value, 'id'):
            raise serializers.ValidationError(
                "Недействительный трек"
            )
            
        return value

    def validate(self, attrs):
        playlist = attrs.get('playlist')
        track = attrs.get('track')
        request = self.context.get('request')
        
        if not playlist or not track:
            raise serializers.ValidationError(
                "Необходимо указать плейлист и трек"
            )
        
        if PlaylistTrack.objects.filter(playlist=playlist, track=track).exists():
            raise serializers.ValidationError({
                'track': f'Трек "{track.title}" уже добавлен в плейлист "{playlist.title}"'
            })
        
        current_tracks_count = playlist.tracks.count()
        
        
        if current_tracks_count >= self.MAX_TRACKS_LIMIT:
            raise serializers.ValidationError({
                'playlist': f'Достигнут лимит треков в плейлисте ({self.MAX_TRACKS_LIMIT})'
            })
        
        if request.user.is_authenticated:
            self._check_playlist_duplication_after_add(playlist, track)
        
        return attrs
    
    def _check_playlist_duplication_after_add(self, playlist, new_track):
        request = self.context.get('request')
        
        current_track_ids = set(
            playlist.tracks.values_list('track_id', flat=True)
        )
        current_track_ids.add(new_track.id)
        
        other_playlists = Playlist.objects.filter(
            owner=request.user
        ).exclude(
            pk=playlist.pk
        ).annotate(
            tracks_count=Count('tracks')
        ).filter(
            tracks_count=len(current_track_ids)
        )
        
        for other_playlist in other_playlists:
            other_track_ids = set(
                other_playlist.tracks.values_list('track_id', flat=True)
            )
            
            if other_track_ids == current_track_ids:
                raise serializers.ValidationError({
                    'track': f'После добавления этого трека плейлист будет дублировать "{other_playlist.title}"'
                })
    
    def get_track_info(self, obj):
        if obj.track:
            return {
                'id': obj.track.id,
                'title': obj.track.title,
                'artist': obj.track.artist.username if obj.track.artist else None,
                'duration': str(obj.track.duration) if obj.track.duration else None
            }
        return None
    
    def get_playlist_info(self, obj):
        if obj.playlist:
            return {
                'id': obj.playlist.id,
                'title': obj.playlist.title,
                'owner': obj.playlist.owner.username,
                'is_public': obj.playlist.is_public,
                'is_collaborative': obj.playlist.is_collaborative
            }
        return None

class PlaylistFollowSerializer(serializers.ModelSerializer):
    user_info = serializers.SerializerMethodField(read_only=True)
    playlist_info = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = PlaylistFollow
        fields = ['id', 'playlist', 'user', 'followed_at', 'user_info', 'playlist_info']
        read_only_fields = ['user', 'followed_at']
    
    def validate_playlist(self, value):
        request = self.context.get('request')
        
        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(
                "Необходима авторизация"
            )
        
        if value.owner == request.user:
            raise serializers.ValidationError(
                "Нельзя подписаться на свой плейлист"
            )
        
        if not value.is_public:
            if request.user.role != 'admin' and not value.is_collaborative:
                raise serializers.ValidationError(
                    "Нельзя подписаться на приватный плейлист"
                )
        
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(
                "Необходима авторизация для подписки"
            )

        playlist = attrs.get('playlist')
        if not playlist:
            raise serializers.ValidationError(
                "Не указан плейлист для подписки"
            )

        if PlaylistFollow.objects.filter(
            playlist=playlist,
            user=request.user
        ).exists():
            raise serializers.ValidationError({
                'playlist': f'Вы уже подписаны на плейлист "{playlist.title}"'
            })

        return attrs
    
    def get_user_info(self, obj):
        if obj.user:
            return {
                'id': obj.user.id,
                'username': obj.user.username,
                'avatar': obj.user.avatar.url if obj.user.avatar else None,
                'is_verified': obj.user.is_verified
            }
        return None
    
    def get_playlist_info(self, obj):
        if obj.playlist:
            return {
                'id': obj.playlist.id,
                'title': obj.playlist.title,
                'owner': obj.playlist.owner.username,
                'is_public': obj.playlist.is_public,
                'tracks_count': obj.playlist.tracks.count(),
                'cover_image': obj.playlist.cover_image.url if obj.playlist.cover_image else None
            }
        return None

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['user'] = request.user
        
        follow = super().create(validated_data)
        
        # TODO: Отправить уведомление владельцу плейлиста
        
        return follow

class PlaylistCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PlaylistCategory
        fields = ['id', 'name', 'description', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_name(self, value):
        if len(value) > 100:
            raise serializers.ValidationError(
                "Название не должно превышать 100 символов"
            )
        return value.strip()

    def validate_description(self, value):
        if value and len(value) > 500:
            raise serializers.ValidationError(
                "Описание не должно превышать 500 символов"
            )
        return value.strip() if value else value


class FavoriteTrackSerializer(serializers.ModelSerializer):
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    track_info = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = FavoriteTrack
        fields = ['id', 'user', 'track', 'added_at', 'volume_level', 'track_info']
        read_only_fields = ['added_at', 'volume_level']
    
    def validate_track(self, value):
        if hasattr(value, 'status') and value.status != 'published':
            raise serializers.ValidationError(
                "Можно добавлять только опубликованные треки"
            )
        return value
    
    def validate(self, attrs):
        request = self.context.get('request')
        user = attrs.get('user') or request.user
        track = attrs.get('track')
        
        if FavoriteTrack.objects.filter(user=user, track=track).exists():
            raise serializers.ValidationError({
                'track': 'Трек уже добавлен в избранное'
            })
        
        return attrs
    
    def get_track_info(self, obj):
        if obj.track:
            return {
                'id': obj.track.id,
                'title': obj.track.title,
                'artist': obj.track.artist.username if obj.track.artist else None,
                'duration': str(obj.track.duration) if obj.track.duration else None,
                'has_volume_setting': obj.volume_level is not None
            }
        return None

class RecentlyPlayedSerializer(serializers.ModelSerializer):
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    track_info = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = RecentlyPlayed
        fields = ['id', 'user', 'track', 'played_at', 'track_info']
        read_only_fields = ['played_at']
    
    def validate_track(self, value):
        if hasattr(value, 'status') and value.status != 'published':
            raise serializers.ValidationError(
                "Можно добавлять только опубликованные треки"
            )
        return value
    
    def get_track_info(self, obj):
        if obj.track:
            return {
                'id': obj.track.id,
                'title': obj.track.title,
                'artist': obj.track.artist.username if obj.track.artist else None,
                'duration': str(obj.track.duration) if obj.track.duration else None
            }
        return None