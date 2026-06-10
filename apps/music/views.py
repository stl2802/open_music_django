from django.db.models import Count, Exists, OuterRef
from .serializers import *
from .models import Genre, Album, Track, TrackFile, TrackLike, TrackDislike, TrackComment, AlbumComment, AlbumRating, TrackRating
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import FileResponse, Http404
from django.views import View
from apps.analytics.models import PlaybackSession

class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        
        return obj.user == request.user

class IsArtistOrOwner(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_artist
    
    def has_object_permission(self, request, view, obj):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        return obj.artist == request.user

# Create your views here.
class TrackViewSet(viewsets.ModelViewSet):
    serializer_class = TrackSerializer
    
    def get_queryset(self):
        queryset = Track.objects.select_related(
            'artist', 'group', 'album', 'genre'
        ).prefetch_related('files')
        return queryset
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [IsAuthenticated(), IsArtistOrOwner()]
        elif self.action in ['like', 'dislike', 'play']:
            return [IsAuthenticated()]
        else:
            return [IsAuthenticated(), IsArtistOrOwner()]

    def create(self, request):
        audio_file = request.FILES.get('audio_file')
        if not audio_file:
            return Response(
                {"error": "Обязательно нужно загрузить аудиофайл"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        track_data = request.data.copy()
        track_data.pop('audio_file', None)
        
        serializer = self.get_serializer(data=track_data)
        serializer.is_valid(raise_exception=True)
        track = serializer.save(artist=request.user)
        
        file_serializer = TrackFileSerializer(data={'audio_file': audio_file})
        file_serializer.is_valid(raise_exception=True)
        track_file = file_serializer.save(track=track, is_primary=True)
        
        return Response(
            {
                "message": "Трек успешно создан с аудиофайлом",
                "track": TrackSerializer(track, context={'request': request}).data,
                "file": TrackFileSerializer(track_file, context={'request': request}).data
            },
            status=status.HTTP_201_CREATED
        )
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        if instance.artist != request.user:
            return Response(
                {"error": "Только автор трека может его редактировать"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        track = serializer.save()
        
        return Response({
            "message": "Трек успешно обновлен",
            "track": TrackSerializer(track, context={'request': request}).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.artist != request.user:
            return Response(
                {"error": "Только автор трека может его удалить"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        track_title = instance.title
        self.perform_destroy(instance)
        
        return Response({
            "message": f"Трек '{track_title}' успешно удален"
        })
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        track = self.get_object()
        
        if track.artist == request.user:
            return Response({"error": "Нельзя лайкнуть свой трек"}, status=400)
        
        like_obj, created = TrackLike.objects.get_or_create(
            user=request.user, track=track
        )
        
        if not created:
            like_obj.delete()
            return Response({"message": "Лайк удален"})
        
        TrackDislike.objects.filter(user=request.user, track=track).delete()
        return Response({"message": "Трек лайкнут"})
    
    @action(detail=True, methods=['post'])
    def dislike(self, request, pk=None):
        track = self.get_object()
        
        if track.artist == request.user:
            return Response({"error": "Нельзя дизлайкнуть свой трек"}, status=400)
        
        dislike_obj, created = TrackDislike.objects.get_or_create(
            user=request.user, track=track
        )
        
        if not created:
            dislike_obj.delete()
            return Response({"message": "Дизлайк удален"})
        
        TrackLike.objects.filter(user=request.user, track=track).delete()
        return Response({"message": "Трек дизлайкнут"})
    
    @action(detail=True, methods=['post'])
    def play(self, request, pk=None):
        track = self.get_object()
        
        from datetime import timedelta
        session = PlaybackSession.objects.create(
            user=request.user,
            track=track,
            duration_listened=timedelta(seconds=0),
            source=request.data.get('source', 'web')
        )
        
        return Response({
            "message": "Воспроизведение зафиксировано",
            "session_id": session.id
        })
    
    @action(detail=True, methods=['post'])
    def switch_primary_file(self, request, pk=None):
        track = self.get_object()
        
        if track.artist != request.user:
            return Response(
                {"error": "Только автор трека может переключать файлы"}, 
                status=403
            )
        
        file_id = request.data.get('file_id')
        if not file_id:
            return Response(
                {"error": "Не указан file_id"}, 
                status=400
            )
        
        try:
            new_primary_file = track.files.get(id=file_id)
        except TrackFile.DoesNotExist:
            return Response(
                {"error": "Файл не найден или не принадлежит этому треку"}, 
                status=404
            )
        
        if new_primary_file.is_primary:
            return Response(
                {"error": "Этот файл уже является основным"}, 
                status=400
            )
        
        track.files.update(is_primary=False)
        new_primary_file.is_primary = True
        new_primary_file.save()
        
        return Response({
            "message": f"Основной файл переключен на {new_primary_file.format}",
            "primary_file": TrackFileSerializer(new_primary_file, context={'request': request}).data
        })
    
    @action(detail=True, methods=['post'])
    def upload_file(self, request, pk=None):
        track = self.get_object()
        
        if track.artist != request.user:
            return Response(
                {"error": "Только автор трека может загружать файлы"}, 
                status=403
            )
        
        serializer = TrackFileSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        track_file = serializer.save(track=track)
        
        if not track.files.filter(is_primary=True).exists():
            track_file.is_primary = True
            track_file.save()
        
        return Response({
            "message": "Файл успешно загружен",
            "file": TrackFileSerializer(track_file, context={'request': request}).data
        })
    
    @action(detail=True, methods=['delete'])
    def delete_file(self, request, pk=None):
        track = self.get_object()
        
        if track.artist != request.user:
            return Response(
                {"error": "Только автор трека может удалять файлы"}, 
                status=403
            )
        
        file_id = request.data.get('file_id')
        if not file_id:
            return Response(
                {"error": "Не указан file_id"}, 
                status=400
            )
        
        try:
            file_to_delete = track.files.get(id=file_id)
        except TrackFile.DoesNotExist:
            return Response(
                {"error": "Файл не найден или не принадлежит этому треку"}, 
                status=404
            )
        
        if track.files.count() <= 1:
            return Response(
                {"error": "Нельзя удалить единственный файл трека"}, 
                status=400
            )
        
        was_primary = file_to_delete.is_primary
        file_format = file_to_delete.format
        file_to_delete.delete()
        
        if was_primary:
            new_primary = track.files.first()
            if new_primary:
                new_primary.is_primary = True
                new_primary.save()
        
        return Response({
            "message": f"Файл {file_format} успешно удален"
        })
class TrackFileViewSet(viewsets.ModelViewSet):
    serializer_class = TrackFileSerializer
    
    def get_queryset(self):
        return TrackFile.objects.select_related('track', 'track__artist')
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [IsAuthenticated(), IsArtistOrOwner()]
        else:
            return [IsAuthenticated(), IsArtistOrOwner()]
    
    def create(self, request):
        track_id = request.data.get('track')
        if not track_id:
            return Response(
                {"error": "Не указан track ID"}, 
                status=400
            )
        
        try:
            track = Track.objects.get(id=track_id)
        except Track.DoesNotExist:
            return Response(
                {"error": "Трек не найден"}, 
                status=404
            )
        
        if track.artist != request.user:
            return Response(
                {"error": "Можно загружать файлы только для своих треков"}, 
                status=403
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        track_file = serializer.save(track=track)
        
        if not track.files.filter(is_primary=True).exists():
            track_file.is_primary = True
            track_file.save()
        
        return Response({
            "message": "Файл трека успешно загружен",
            "file": TrackFileSerializer(track_file, context={'request': request}).data
        })
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.track.artist != request.user:
            return Response(
                {"error": "Можно редактировать только файлы своих треков"}, 
                status=403
            )
        
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        track_file = serializer.save()
        
        return Response({
            "message": "Файл трека успешно обновлен",
            "file": TrackFileSerializer(track_file, context={'request': request}).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.track.artist != request.user:
            return Response(
                {"error": "Можно удалять только файлы своих треков"}, 
                status=403
            )
        
        if instance.track.files.count() <= 1:
            return Response(
                {"error": "Нельзя удалить единственный файл трека"}, 
                status=400
            )
        
        was_primary = instance.is_primary
        track = instance.track
        file_format = instance.format
        
        instance.delete()
        
        if was_primary:
            new_primary = track.files.first()
            if new_primary:
                new_primary.is_primary = True
                new_primary.save()
        
        return Response({
            "message": f"Файл {file_format} успешно удален"
        })
    
    @action(detail=True, methods=['post'])
    def set_primary(self, request, pk=None):
        file_obj = self.get_object()
        
        if file_obj.track.artist != request.user:
            return Response(
                {"error": "Можно управлять только файлами своих треков"}, 
                status=403
            )
        
        if file_obj.is_primary:
            return Response(
                {"error": "Этот файл уже является основным"}, 
                status=400
            )
        
        file_obj.track.files.update(is_primary=False)
        file_obj.is_primary = True
        file_obj.save()
        
        return Response({
            "message": f"Файл {file_obj.format} установлен как основной",
            "file": TrackFileSerializer(file_obj, context={'request': request}).data
        })
    
    @action(detail=False, methods=['get'])
    def by_track(self, request):
        track_id = request.query_params.get('track_id')
        if not track_id:
            return Response(
                {"error": "Не указан track_id"}, 
                status=400
            )
        
        try:
            track = Track.objects.get(id=track_id)
        except Track.DoesNotExist:
            return Response(
                {"error": "Трек не найден"}, 
                status=404
            )
        
        files = self.get_queryset().filter(track=track)
        serializer = self.get_serializer(files, many=True)
        
        return Response({
            "track_title": track.title,
            "files": serializer.data
        })
    
    @action(detail=True, methods=['get'])
    def get_download_url(self, request, pk=None):
        file_obj = self.get_object()
        
        if not file_obj.audio_file:
            return Response(
                {"error": "Файл не найден"}, 
                status=404
            )
        
        import secrets
        from django.core.cache import cache
        
        token = secrets.token_urlsafe(32)
        cache.set(f'download_{token}', {
            'file_id': file_obj.id,
            'user_id': request.user.id if request.user.is_authenticated else None
        }, timeout=300)
        
        return Response({
            "download_url": f"/api/download/{token}/",
            "filename": f"{file_obj.track.title}.{file_obj.format.lower()}",
            "file_size": file_obj.file_size,
            "format": file_obj.format,
            "expires_in": 300
        })


class SecureDownloadView(View):
    def get(self, request, token):
        from django.core.cache import cache
        
        download_data = cache.get(f'download_{token}')
        if not download_data:
            raise Http404("Ссылка устарела или недействительна")
        
        try:
            file_obj = TrackFile.objects.select_related('track').get(id=download_data['file_id'])
        except TrackFile.DoesNotExist:
            raise Http404("Файл не найден")
        
        if not file_obj.audio_file:
            raise Http404("Аудиофайл не найден")
        
        cache.delete(f'download_{token}')
        
        return FileResponse(
            file_obj.audio_file.open('rb'),
            as_attachment=True,
            filename=f"{file_obj.track.title}.{file_obj.format.lower()}"
        )
class TrackCommentViewSet(viewsets.ModelViewSet):
    serializer_class = TrackCommentSerializer
    
    def get_queryset(self):
        queryset = TrackComment.objects.select_related('user', 'track').prefetch_related('likes', 'dislikes')
        
        track_id = self.request.query_params.get('track')
        if track_id:
            queryset = queryset.filter(track_id=track_id)
        
        user_id = self.request.query_params.get('user')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
            
        return queryset.order_by('-pinned', '-created_at')
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [IsAuthenticated()]
        elif self.action in ['like', 'dislike']:
            return [IsAuthenticated()]
        else:
            return [IsAuthenticated(), IsOwnerOrReadOnly()]
    
    def create(self, request):
        track_id = request.data.get('track')
        if not track_id:
            return Response(
                {"error": "Не указан ID трека"}, 
                status=400
            )
        
        try:
            track = Track.objects.get(id=track_id)
        except Track.DoesNotExist:
            return Response(
                {"error": "Трек не найден"}, 
                status=404
            )
            
        if not PlaybackSession.objects.filter(user=request.user, track=track, ended_at__isnull=True).exists():
            return Response(
                {"error": "Вы должны прослушивать трек, чтобы комментировать его"},
                status=400
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(user=request.user, track=track)
        
        return Response({
            "message": "Комментарий успешно создан",
            "comment": TrackCommentSerializer(comment, context={'request': request}).data
        })
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.user != request.user and request.user.role != 'admin':
            return Response(
                {"error": "Можно редактировать только свои комментарии"}, 
                status=403
            )
        
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        
        return Response({
            "message": "Комментарий успешно обновлен",
            "comment": TrackCommentSerializer(comment, context={'request': request}).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.user != request.user:
            return Response(
                {"error": "Можно удалять только свои комментарии"}, 
                status=403
            )
        
        instance.delete()
        return Response({"message": "Комментарий успешно удален"})
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        comment = self.get_object()
        
        if comment.user == request.user:
            return Response({"error": "Нельзя лайкнуть свой комментарий"}, status=400)
        
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            return Response({"message": "Лайк с комментария удален"})
        
        if request.user in comment.dislikes.all():
            comment.dislikes.remove(request.user)
        
        comment.likes.add(request.user)
        return Response({"message": "Комментарий лайкнут"})
    
    @action(detail=True, methods=['post'])
    def dislike(self, request, pk=None):
        comment = self.get_object()
        
        if comment.user == request.user:
            return Response({"error": "Нельзя дизлайкнуть свой комментарий"}, status=400)
        
        if request.user in comment.dislikes.all():
            comment.dislikes.remove(request.user)
            return Response({"message": "Дизлайк с комментария удален"})
        
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
        
        comment.dislikes.add(request.user)
        return Response({"message": "Комментарий дизлайкнут"})
    
    @action(detail=True, methods=['post'])
    def pin(self, request, pk=None):
        comment = self.get_object()
        
        if comment.track.artist != request.user:
            return Response(
                {"error": "Закреплять комментарии может только автор трека"}, 
                status=403
            )
        
        comment.pinned = not comment.pinned
        comment.save()
        
        message = "Комментарий закреплен" if comment.pinned else "Комментарий откреплен"
        return Response({"message": message})
    
    @action(detail=False, methods=['get'])
    def my_comments(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"error": "Требуется авторизация"}, 
                status=401
            )
        
        comments = self.get_queryset().filter(user=request.user)
        page = self.paginate_queryset(comments)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(comments, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        if request.user.role not in ['admin', 'moderator']:
            return Response(
                {"error": "Только админы и модераторы могут одобрять комментарии"}, 
                status=403
            )
        
        comment = self.get_object()
        comment.approved = True
        comment.save()
        
        return Response({
            "message": "Комментарий одобрен",
            "comment": TrackCommentSerializer(comment, context={'request': request}).data
        })
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        if request.user.role not in ['admin', 'moderator']:
            return Response(
                {"error": "Только админы и модераторы могут отклонять комментарии"}, 
                status=403
            )
        
        comment = self.get_object()
        comment.approved = False
        comment.save()
        
        return Response({
            "message": "Комментарий отклонен",
            "comment": TrackCommentSerializer(comment, context={'request': request}).data
        })

class AlbumCommentViewSet(viewsets.ModelViewSet):
    serializer_class = AlbumCommentSerializer
    
    def get_queryset(self):
        queryset = AlbumComment.objects.select_related('user', 'album').prefetch_related('likes', 'dislikes')
        
        album_id = self.request.query_params.get('album')
        if album_id:
            queryset = queryset.filter(album_id=album_id)
        
        user_id = self.request.query_params.get('user')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
            
        return queryset.order_by('-pinned', '-created_at')
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [IsAuthenticated()]
        elif self.action in ['like', 'dislike']:
            return [IsAuthenticated()]
        else:
            return [IsAuthenticated(), IsOwnerOrReadOnly()]
    
    def create(self, request):
        album_id = request.data.get('album')
        if not album_id:
            return Response(
                {"error": "Не указан ID альбома"}, 
                status=400
            )
        
        try:
            from .models import Album
            album = Album.objects.get(id=album_id)
        except Album.DoesNotExist:
            return Response(
                {"error": "Альбом не найден"}, 
                status=404
            )
        
        album_track_ids = set(album.tracks.values_list('id', flat=True))
        if album_track_ids:
            listened_track_ids = set(
                PlaybackSession.objects.filter(
                    user=request.user,
                    track_id__in=album_track_ids,
                    completed=True
                ).values_list('track_id', flat=True).distinct()
            )
            
            unlistened_ids = album_track_ids - listened_track_ids
            if unlistened_ids:
                return Response(
                    {"error": f"Вы должны прослушать все треки альбома до конца. Не прослушано: {len(unlistened_ids)} треков"}, 
                    status=400
                )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(user=request.user, album=album)
        
        return Response({
            "message": "Комментарий успешно создан",
            "comment": AlbumCommentSerializer(comment, context={'request': request}).data
        })
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.user != request.user:
            return Response(
                {"error": "Можно редактировать только свои комментарии"}, 
                status=403
            )
        
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        
        return Response({
            "message": "Комментарий успешно обновлен",
            "comment": AlbumCommentSerializer(comment, context={'request': request}).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.user != request.user and request.user.role not in ['admin', 'moderator']:
            return Response(
                {"error": "Можно удалять только свои комментарии"}, 
                status=403
            )
        
        instance.delete()
        return Response({"message": "Комментарий успешно удален"})
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        comment = self.get_object()
        
        if comment.user == request.user:
            return Response({"error": "Нельзя лайкнуть свой комментарий"}, status=400)
        
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            return Response({"message": "Лайк с комментария удален"})
        
        if request.user in comment.dislikes.all():
            comment.dislikes.remove(request.user)
        
        comment.likes.add(request.user)
        return Response({"message": "Комментарий лайкнут"})
    
    @action(detail=True, methods=['post'])
    def dislike(self, request, pk=None):
        comment = self.get_object()
        
        if comment.user == request.user:
            return Response({"error": "Нельзя дизлайкнуть свой комментарий"}, status=400)
        
        if request.user in comment.dislikes.all():
            comment.dislikes.remove(request.user)
            return Response({"message": "Дизлайк с комментария удален"})
        
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
        
        comment.dislikes.add(request.user)
        return Response({"message": "Комментарий дизлайкнут"})
    
    @action(detail=True, methods=['post'])
    def pin(self, request, pk=None):
        comment = self.get_object()
        
        if comment.album.artist != request.user and request.user.role not in ['admin', 'moderator']:
            return Response(
                {"error": "Закреплять комментарии может только автор альбома или модератор"}, 
                status=403
            )
        
        comment.pinned = not comment.pinned
        comment.save()
        
        message = "Комментарий закреплен" if comment.pinned else "Комментарий откреплен"
        return Response({"message": message})
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        if request.user.role not in ['admin', 'moderator']:
            return Response(
                {"error": "Только админы и модераторы могут одобрять комментарии"}, 
                status=403
            )
        
        comment = self.get_object()
        comment.approved = True
        comment.save()
        
        return Response({
            "message": "Комментарий одобрен",
            "comment": AlbumCommentSerializer(comment, context={'request': request}).data
        })
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        if request.user.role not in ['admin', 'moderator']:
            return Response(
                {"error": "Только админы и модераторы могут отклонять комментарии"}, 
                status=403
            )
        
        comment = self.get_object()
        comment.approved = False
        comment.save()
        
        return Response({
            "message": "Комментарий отклонен",
            "comment": AlbumCommentSerializer(comment, context={'request': request}).data
        })

class AlbumRatingViewSet(viewsets.ModelViewSet):
    serializer_class = AlbumRatingSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'put', 'patch', 'delete']
    
    def get_queryset(self):
        queryset = AlbumRating.objects.select_related('user', 'album')
        
        album_id = self.request.query_params.get('album')
        if album_id:
            queryset = queryset.filter(album_id=album_id)
        
        return queryset.order_by('-created_at')
    
    def create(self, request):
        album_id = request.data.get('album')
        rating_value = request.data.get('rating')
        
        if not album_id:
            return Response({"error": "Не указан ID альбома"}, status=400)
        
        if not rating_value:
            return Response({"error": "Не указана оценка"}, status=400)
        
        try:
            from .models import Album
            album = Album.objects.get(id=album_id)
        except Album.DoesNotExist:
            return Response({"error": "Альбом не найден"}, status=404)
        
        from .models import AlbumRating
        rating, created = AlbumRating.objects.update_or_create(
            user=request.user,
            album=album,
            defaults={'rating': rating_value}
        )
        
        message = "Оценка создана" if created else "Оценка обновлена"
        return Response({
            "message": message,
            "rating": AlbumRatingSerializer(rating).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.user != request.user:
            return Response({"error": "Можно удалять только свои оценки"}, status=403)
        
        instance.delete()
        return Response({"message": "Оценка удалена"})

class TrackRatingViewSet(viewsets.ModelViewSet):
    serializer_class = TrackRatingSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'put', 'patch', 'delete']
    
    def get_queryset(self):
        queryset = TrackRating.objects.select_related('user', 'track')
        
        track_id = self.request.query_params.get('track')
        if track_id:
            queryset = queryset.filter(track_id=track_id)
        
        return queryset.order_by('-created_at')
    
    def create(self, request):
        track_id = request.data.get('track')
        rating_value = request.data.get('rating')
        
        if not track_id:
            return Response({"error": "Не указан ID трека"}, status=400)
        
        if not rating_value:
            return Response({"error": "Не указана оценка"}, status=400)
        
        try:
            track = Track.objects.get(id=track_id)
        except Track.DoesNotExist:
            return Response({"error": "Трек не найден"}, status=404)
        
        from .models import TrackRating
        rating, created = TrackRating.objects.update_or_create(
            user=request.user,
            track=track,
            defaults={'rating': rating_value}
        )
        
        message = "Оценка создана" if created else "Оценка обновлена"
        return Response({
            "message": message,
            "rating": TrackRatingSerializer(rating).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.user != request.user:
            return Response({"error": "Можно удалять только свои оценки"}, status=403)
        
        instance.delete()
        return Response({"message": "Оценка удалена"})


class AlbumViewSet(viewsets.ModelViewSet):
    serializer_class = AlbumSerializer
    
    def get_queryset(self):
        queryset = Album.objects.select_related('artist', 'group', 'genre').prefetch_related('tracks')
        return queryset
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [IsAuthenticated(), IsArtistOrOwner()]
        else:
            return [IsAuthenticated(), IsArtistOrOwner()]
    
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        if request.user.is_artist:
            album = serializer.save(artist=request.user)
        else:
            return Response(
                {"error": "Только артисты могут создавать альбомы"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return Response({
            "message": "Альбом успешно создан",
            "album": AlbumSerializer(album, context={'request': request}).data
        }, status=status.HTTP_201_CREATED)
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.artist != request.user:
            return Response(
                {"error": "Только автор альбома может его редактировать"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(instance, data=request.data, partial=kwargs.get('partial', False))
        serializer.is_valid(raise_exception=True)
        album = serializer.save()
        
        return Response({
            "message": "Альбом успешно обновлен",
            "album": AlbumSerializer(album, context={'request': request}).data
        })
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        if instance.artist != request.user:
            return Response(
                {"error": "Только автор альбома может его удалить"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        album_title = instance.title
        self.perform_destroy(instance)
        
        return Response({
            "message": f"Альбом '{album_title}' успешно удален"
        })
    
    @action(detail=True, methods=['get'])
    def tracks(self, request, pk=None):
        album = self.get_object()
        tracks = album.tracks.all()
        serializer = TrackSerializer(tracks, many=True, context={'request': request})
        
        return Response({
            "album": album.title,
            "tracks_count": tracks.count(),
            "tracks": serializer.data
        })
    
    @action(detail=True, methods=['get'])
    def average_rating(self, request, pk=None):
        album = self.get_object()
        
        ratings = AlbumRating.objects.filter(album=album)
        if ratings.exists():
            from django.db.models import Avg
            avg_rating = ratings.aggregate(Avg('rating'))['rating__avg']
            return Response({
                "album": album.title,
                "average_rating": round(avg_rating, 2),
                "total_ratings": ratings.count()
            })
        
        return Response({
            "album": album.title,
            "average_rating": 0,
            "total_ratings": 0
        })
