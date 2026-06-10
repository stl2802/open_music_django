from django.db.models import Count, Exists, OuterRef
from .models import CustomUser, UserProfile, Band, Comment
from .serializers import CustomUserSerializer, PublicUserSerializer, \
    UserProfileSerializer, BandSerializer, CommentSerializer
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response


class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        
        return obj.user == request.user

class IsOwnerBandOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        
        return obj.owner == request.user

class UserViewSet(viewsets.ModelViewSet):
    queryset = CustomUser.objects.all()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CustomUserSerializer
        return PublicUserSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'create']:
            return [AllowAny()]
        return [IsAuthenticated()]
    
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "message": "Пользователь успешно зарегистрирован",
                "user": PublicUserSerializer(user).data
            }, 
            status=status.HTTP_201_CREATED
        )
    def destroy(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return Response(
                {"error": "Требуется аутентификация"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        if request.user.role != 'admin':
            return Response(
                {"error": "Только администраторы могут удалять пользователей"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user = self.get_object()
        
        if user == request.user:
            return Response(
                {"error": "Нельзя удалить самого себя"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if user.role == 'admin':
            return Response(
                {"error": "Нельзя удалить другого администратора"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        username = user.username
        user.delete()
        
        return Response({
            "message": f"Пользователь {username} успешно удален"
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['delete'])
    def delete_me(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"error": "Требуется аутентификация"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        username = request.user.username
        request.user.delete()
        
        return Response({
            "message": f"Ваш аккаунт {username} успешно удален"
        }, status=status.HTTP_200_OK)
        
    
    @action(detail=False, methods=['post'])
    def logout(self, request):
        try:
            from rest_framework_simplejwt.tokens import RefreshToken
            refresh_token = request.data.get('refresh')
            
            if not refresh_token:
                return Response(
                    {"error": "Refresh токен не предоставлен"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            token = RefreshToken(refresh_token)
            token.blacklist()
            
            return Response({"message": "Успешный выход из системы"})
            
        except Exception as e:
            return Response(
                {"error": "Ошибка при выходе из системы"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"error": "Требуется аутентификация"}, 
                status=status.HTTP_401_UNAUTHORIZED
            )
        serializer = CustomUserSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def block(self, request, pk=None):
        if request.user.role not in ['admin', 'moderator']:
            return Response(
                {"error": "Только администраторы и модераторы могут блокировать пользователей"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user = self.get_object()
        
        if user.role == 'admin':
            return Response(
                {"error": "Нельзя заблокировать администратора"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.is_active = False
        user.save()
        return Response({"message": f"Пользователь {user.username} заблокирован"})
    
    @action(detail=True, methods=['post'])
    def unblock(self, request, pk=None):
        if request.user.role not in ['admin', 'moderator']:
            return Response(
                {"error": "Только администраторы и модераторы могут разблокировать пользователей"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user = self.get_object()
        user.is_active = True
        user.save()
        return Response({"message": f"Пользователь {user.username} разблокирован"})
    
    @action(detail=True, methods=['post'])
    def change_role(self, request, pk=None):
        if request.user.role != 'admin':
            return Response(
                {"error": "Только администраторы могут изменять роли"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user = self.get_object()
        new_role = request.data.get('role')
        
        if not new_role:
            return Response(
                {"error": "Не указана новая роль"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        valid_roles = ['user', 'admin', 'moderator', 'guest']
        if new_role not in valid_roles:
            return Response(
                {"error": f"Неверная роль. Доступные: {', '.join(valid_roles)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.role = new_role
        user.save()
        return Response({"message": f"Роль пользователя {user.username} изменена на {new_role}"})
    
    @action(detail=False, methods=['get'])
    def playback_history(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"error": "Требуется аутентификация"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        from apps.analytics.models import PlaybackSession
        from apps.music.serializers import TrackSerializer
        
        sessions = PlaybackSession.objects.filter(
            user=request.user
        ).select_related('track').order_by('-started_at')[:50]
        
        history = []
        for session in sessions:
            history.append({
                'track': TrackSerializer(session.track, context={'request': request}).data,
                'played_at': session.started_at,
                'duration_listened': str(session.duration_listened),
                'completed': session.completed,
                'source': session.source
            })
        
        return Response({"history": history})
    
class UserProfileViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['me', 'update_my_profile','follow', 'unfollow']:
            return [IsAuthenticated()]
        else:
            return [IsAuthenticated(), IsOwnerOrReadOnly()]
    
    def get_queryset(self):
        return UserProfile.objects.select_related('user', 'lovest_track', 'lovest_artist')\
            .prefetch_related('favourite_genres')
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        try:
            profile = request.user.profile
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        except UserProfile.DoesNotExist:
            return Response(
                {"error": "Профиль не найден"}, 
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=False, methods=['put', 'patch'])
    def update_my_profile(self, request):
        try:
            profile = request.user.profile
            serializer = self.get_serializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response({
                "message": "Профиль успешно обновлен",
                "profile": serializer.data
            })
        except UserProfile.DoesNotExist:
            return Response(
                {"error": "Профиль не найден"}, 
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def follow(self, request, pk=None):
        target_profile = self.get_object()
        
        if target_profile.user == request.user:
            return Response({"error": "Нельзя подписаться на себя"}, status=400)
        
        if request.user in target_profile.subscribers.all():
            return Response({"error": "Вы уже подписаны"}, status=400)
        
        target_profile.subscribers.add(request.user)
        return Response({"message": f"Подписка на {target_profile.user.username} успешна"})
    
    @action(detail=True, methods=['post'])
    def unfollow(self, request, pk=None):
        
        target_profile = self.get_object()
        
        if request.user not in target_profile.subscribers.all():
            return Response({"error": "Вы не подписаны на этого пользователя"}, status=400)
        
        target_profile.subscribers.remove(request.user)
        return Response({"message": f"Отписка от {target_profile.user.username} успешна"})
    
class BandViewSet(viewsets.ModelViewSet):
    serializer_class = BandSerializer
    
    def get_queryset(self):
        return Band.objects.select_related('owner').prefetch_related('members')
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [IsAuthenticated()]
        elif self.action in ['join', 'leave']:
            return [IsAuthenticated()]
        else:
            return [IsAuthenticated(), IsOwnerBandOrReadOnly()]
    #сделать по заявкам и по приглашениям, а не по прямому вступлению и удалению из группы, чтобы можно было отправлять уведомления и тд
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        group = serializer.save(owner=request.user)
        members = request.data.get('members', [])
        group.members.add(request.user)
        for member_id in members:
            try:
                member = CustomUser.objects.get(id=member_id)
                group.members.add(member)
            except CustomUser.DoesNotExist:
                pass
        return Response(
            {
                "message": "Группа успешно создана",
                "group": BandSerializer(group).data
            }, 
            status=status.HTTP_201_CREATED
        )
    
    def destroy(self, request, *args, **kwargs):
        group = self.get_object()
        group_name = group.name
        # TODO: Отправить уведомления всем участникам
        response = super().destroy(request, *args, **kwargs)
        return Response({"message": f"Группа '{group_name}' удалена"}, status=response.status_code)
    
    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        group = self.get_object()
        
        if request.user in group.members.all():
            return Response({"error": "Вы уже состоите в этой группе"}, status=400)
        
        group.members.add(request.user)
        return Response({"message": f"Вы вступили в группу '{group.name}'"})
    
    @action(detail=True, methods=['post'])
    def leave(self, request, pk=None):
        group = self.get_object()
        
        if request.user not in group.members.all():
            return Response({"error": "Вы не состоите в этой группе"}, status=400)
        
        if group.owner == request.user:
            return Response({"error": "Владелец не может покинуть группу. Удалите группу или передайте права"}, status=400)
        
        group.members.remove(request.user)
        # TODO: Отправить уведомление владельцу
        return Response({"message": f"Вы покинули группу '{group.name}'"})
    
    @action(detail=True, methods=['post'])
    def kick_member(self, request, pk=None):
        group = self.get_object()
        member_id = request.data.get('member_id')
        
        if not member_id:
            return Response({"error": "Не указан member_id"}, status=400)
        
        try:
            member = CustomUser.objects.get(id=member_id)
        except CustomUser.DoesNotExist:
            return Response({"error": "Пользователь не найден"}, status=404)
        
        if member not in group.members.all():
            return Response({"error": "Пользователь не является участником группы"}, status=400)
        
        if member == group.owner:
            return Response({"error": "Нельзя удалить владельца"}, status=400)
        
        group.members.remove(member)
        # TODO: Отправить уведомление удаленному участнику
        return Response({"message": f"Пользователь {member.username} удален из группы"})
class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        elif self.action in ['create']:
            return [IsAuthenticated()]
        elif self.action in ['like', 'dislike', 'pin']:
            return [IsAuthenticated()] 
        else:
            return [IsAuthenticated(), IsOwnerOrReadOnly()]
    
    def get_queryset(self):
        queryset = Comment.objects.select_related('user').annotate(
            likes_count=Count('likes', distinct=True),
            dislikes_count=Count('dislikes', distinct=True)
        )
        
        if self.request and self.request.user.is_authenticated:
            queryset = queryset.annotate(
                is_liked=Exists(
                    Comment.likes.through.objects.filter(
                        comment_id=OuterRef('pk'), 
                        customuser_id=self.request.user.id
                    )
                ),
                is_disliked=Exists(
                    Comment.dislikes.through.objects.filter(
                        comment_id=OuterRef('pk'), 
                        customuser_id=self.request.user.id
                    )
                )
            )
        else:
            queryset = queryset.extra(
                select={'is_liked': 'FALSE', 'is_disliked': 'FALSE'}
            )
            
        return queryset
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        comment = self.get_object()
        
        if not comment:
            return Response({"error": "Комментарий не найден"}, status=404)
        
        if request.user == comment.user:
            return Response({"error": "самолайк не залог успеха :/)"}, status=400)
        
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            return Response({"message": "Лайк с комментария удален"},status=200)
        
        if request.user in comment.dislikes.all():
            comment.dislikes.remove(request.user)
            comment.likes.add(request.user)
            return Response({"message": "Вы лайкнули этот комментарий"}, status=200)
        
        comment.likes.add(request.user)
        return Response({"message": "Комментарий лайкнут"})
    
    @action(detail=True, methods=['post'])
    def dislike(self, request, pk=None):
        comment = self.get_object()
        
        if not comment:
            return Response({"error": "Комментарий не найден"}, status=404)
        
        if request.user == comment.user:
            return Response({"error": "не дизлайкай себя ты в натуре красавчик"}, status=400)
        
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            comment.dislikes.add(request.user)
            return Response({"error": "Вы дизлайкнули этот комментарий"}, status=200)
        comment.dislikes.add(request.user)
        return Response({"message": "Вы дизлайкнули этот комментарий"}, status=200)
    @action(detail=True, methods=['post'])
    def pin(self, request, pk=None):
        comment = self.get_object()
        
        if comment.user != request.user:
            return Response({"error": "Только автор может закреплять комментарий"}, status=403)
        
        comment.pinned = not comment.pinned
        comment.save(update_fields=['pinned', 'updated_at'])
        
        message = "Комментарий закреплен" if comment.pinned else "Комментарий откреплен"
        return Response({"message": message}, status=200)