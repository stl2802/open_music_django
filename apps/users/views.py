from .models import CustomUser, UserProfile
from .serializers import CustomUserSerializer, PublicUserSerializer
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
# from .serializers import UserRegistrationSerializer # Ваш сериализатор

class UserViewSet(viewsets.ViewSet):
    @action(detail=False, methods=['get'], url_path='list', url_name='list')
    def list(self, request):
        users = CustomUser.objects.all()
        serializer = PublicUserSerializer(users, many=True)
        return Response({"message": "Список пользователей", "users": serializer.data})

    @action(detail=False, methods=['post'], url_path='register', url_name='register')
    def register(self, request):
        
        return Response(
            {"message": "Пользователь успешно зарегистрирован"}, 
            status=status.HTTP_201_CREATED
        )
    @action(detail=False, methods=['post'], url_path='login', url_name='login')
    def login(self, request):
        return Response({"message": "Пользователь успешно вошел в систему"})
    
    @action(detail=False, methods=['post'], url_path='logout', url_name='logout')
    def logout(self, request):
        request.user.auth_token.delete()
        return Response({"message": "Пользователь успешно вышел из системы"})