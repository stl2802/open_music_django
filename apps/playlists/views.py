from django.db.models import Count, Exists, OuterRef
from .serializers import *
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import FileResponse, Http404
from django.views import View
from .models import Playlist
from apps.music.models import Track

class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        return obj.owner == request.user

class IsAdminOrArtist(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        return request.user.is_artist or request.user.role == 'admin'

# Create your views here.
class PlaylistViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        queryset = Playlist.objects.select_related('owner').prefetch_related('tracks__track')
        return queryset
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [IsAuthenticated()]
        elif self.action in ['destroy', 'update', 'partial_update', 'add_track', 'delete_track']:
            return [IsAuthenticated(), IsOwnerOrReadOnly()]
        elif self.action in ['follow', 'unfollow']:
            return [IsAuthenticated()]
        return [IsAuthenticated()]
    def get_serializer_class(self):
        if self.action == 'add_track':
            return PlaylistTrackSerializer
        elif self.action == 'follow':
            return PlaylistFollowSerializer
        elif self.action == 'category':
            return PlaylistCategorySerializer
        return PlaylistSerializer
    
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response({
            "message": "Список плейлистов",
            "playlists": serializer.data
        })
    @action(detail=False, methods=['get'])
    def my_follow_playlists(self, request, *args, **kwargs):
        queryset = Playlist.objects.filter(is_public=True).annotate(
            track_count=Count('tracks'),
            is_followed=Exists(PlaylistFollow.objects.filter(playlist=OuterRef('pk'),user=self.request.user))
            )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response({
            "message": "Список моих плейлистов",
            "playlists": serializer.data
        })
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        playlist = serializer.save(owner=request.user)
        track_ids = request.data.get('tracks', [])
        if track_ids:
            unique_track_ids = list(track_ids)
            
            playlist_tracks_to_create = [PlaylistTrack(playlist=playlist, track_id=track_id) for track_id in unique_track_ids]
            
            PlaylistTrack.objects.bulk_create(playlist_tracks_to_create, ignore_conflicts=True)
        return Response({
            "message": "Плейлист успешно создан",
            "playlist": PlaylistSerializer(playlist).data
        }, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.owner != request.user:
            return Response(
                {"error": "Можно редактировать только свои плейлисты"}, 
                status=403
            )
        
        track_ids = request.data.get('tracks', [])
        if track_ids:
            unique_track_ids = list(set(track_ids))
            for track_id in unique_track_ids:
                PlaylistTrack.objects.get_or_create(playlist=instance, track_id=track_id)
        
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response({
            "message": "Плейлист успешно обновлен",
            "playlist": PlaylistSerializer(instance, context={'request': request}).data
        })
    @action(detail=True, methods=['post'])
    def add_track(self, request, pk=None):
        playlist = self.get_object()
        
        if playlist.owner != request.user:
            return Response(
                {"error": "Можно добавлять треки только в свои плейлисты"}, 
                status=403
            )
        
        track_id = request.data.get('track')
        if not track_id:
            return Response({"error": "Не указан ID трека"}, status=400)
        
        if PlaylistTrack.objects.filter(playlist=playlist, track_id=track_id).exists():
            return Response({"error": "Трек уже добавлен в плейлист"}, status=400)
        
        try:
            track = Track.objects.get(id=track_id, status='published')
        except Track.DoesNotExist:
            return Response({"error": "Трек не найден или не опубликован"}, status=404)
        
        PlaylistTrack.objects.create(playlist=playlist, track=track)
        return Response({"message": "Трек добавлен в плейлист"})
    @action(detail=True, methods=['post'])
    def follow(self, request, pk=None):
        playlist = self.get_object()
        
        if not playlist.is_public:
            return Response({"error": "Нельзя подписаться на приватный плейлист"}, status=400)
        
        if playlist.owner == request.user:
            return Response({"error": "Нельзя подписаться на свой плейлист"}, status=400)
        
        follow_obj, created = PlaylistFollow.objects.get_or_create(
            user=request.user, 
            playlist=playlist
        )
        
        if not created:
            return Response({"error": "Вы уже подписаны на этот плейлист"}, status=400)
        
        return Response({"message": f"Вы подписались на плейлист '{playlist.title}'"})
    
    @action(detail=True, methods=['post'])
    def unfollow(self, request, pk=None):
        playlist = self.get_object()
        
        try:
            follow_obj = PlaylistFollow.objects.get(user=request.user, playlist=playlist)
            follow_obj.delete()
            return Response({"message": f"Вы отписались от плейлиста '{playlist.title}'"})
        except PlaylistFollow.DoesNotExist:
            return Response({"error": "Вы не подписаны на этот плейлист"}, status=400)
    @action(detail=True, methods=['post'])
    def delete_track(self, request, pk=None):
        playlist = self.get_object()
        
        if playlist.owner != request.user:
            return Response(
                {"error": "Можно удалять треки только из своих плейлистов"}, 
                status=403
            )
        
        track_id = request.data.get('track_id')
        if not track_id:
            return Response({"error": "ID трека не указан"}, status=400)
        
        try:
            playlist_track = PlaylistTrack.objects.get(playlist=playlist, track_id=track_id)
            playlist_track.delete()
            return Response({"message": "Трек удален из плейлиста"})
        except PlaylistTrack.DoesNotExist:
            return Response({"error": "Трек не найден в плейлисте"}, status=404)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.owner != request.user:
            return Response(
                {"error": "Можно удалять только свои плейлисты"}, 
                status=403
            )
        
        playlist_title = instance.title
        self.perform_destroy(instance)
        
        return Response({"message": f"Плейлист '{playlist_title}' успешно удален"})

class PlaylistCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = PlaylistCategorySerializer
    
    def get_queryset(self):
        return PlaylistCategory.objects.prefetch_related('playlists').all()
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        else:
            return [IsAuthenticated(),IsAdminOrArtist()]
    
class FavoriteTrackViewSet(viewsets.ModelViewSet):
    serializer_class = FavoriteTrackSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete']
    
    def get_queryset(self):
        return FavoriteTrack.objects.filter(user=self.request.user).select_related('track')
    
    def create(self, request, *args, **kwargs):
        track_id = request.data.get('track')
        if not track_id:
            return Response({"error": "Не указан ID трека"}, status=400)
        
        try:
            track = Track.objects.get(id=track_id, status='published')
        except Track.DoesNotExist:
            return Response({"error": "Трек не найден или не опубликован"}, status=404)
        
        favorite_track, created = FavoriteTrack.objects.get_or_create(
            user=request.user, 
            track=track,
            defaults={'volume_level': None}
        )
        if not created:
            return Response({"error": "Трек уже в избранном"}, status=400)
        
        return Response({
            "message": "Трек добавлен в избранное",
            "favorite": FavoriteTrackSerializer(favorite_track).data
        }, status=201)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return Response({"message": "Трек удален из избранного"})
    @action(detail=True, methods=['post'])
    def update_volume(self, request, pk=None):
        favorite = self.get_object()
        volume_level = request.data.get('volume_level')
        
        if volume_level is None:
            return Response({"error": "Не указан volume_level"}, status=400)
        
        try:
            volume_level = float(volume_level)
            if not (0.0 <= volume_level <= 2.0):
                return Response({"error": "volume_level должен быть от 0.0 до 2.0"}, status=400)
        except (ValueError, TypeError):
            return Response({"error": "Некорректный формат volume_level"}, status=400)
        
        favorite.volume_level = volume_level
        favorite.save()
        
        return Response({"message": "Громкость сохранена"})
    
    @action(detail=False, methods=['post'])
    def clean_favorities(self, request, *args, **kwargs):
        FavoriteTrack.objects.filter(user=request.user).delete()
        return Response({"message": "Все треки удалены из избранного"})
    @action(detail=False, methods=['post'])
    def add_tracks(self, request, *args, **kwargs):
        track_ids = request.data.get('tracks', [])
        if not track_ids:
            return Response({"error": "Не указаны треки"}, status=400)
        
        published_tracks = Track.objects.filter(id__in=track_ids, status='published')
        favorite_tracks_to_create = [
            FavoriteTrack(user=request.user, track=track) 
            for track in published_tracks
        ]
        FavoriteTrack.objects.bulk_create(favorite_tracks_to_create, ignore_conflicts=True)
        
        return Response({"message": f"Добавлено треков в избранное: {len(favorite_tracks_to_create)}"})