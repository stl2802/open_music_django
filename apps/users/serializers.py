from rest_framework import serializers
from .models import CustomUser, UserProfile, Group, Comment


class CustomUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True, 
        required=True, 
        style={'input_type': 'password'},
        min_length=8
    )
    email = serializers.EmailField(
        required=True,
        style={'input_type': 'email', 'placeholder': 'example@mail.com'}
    )
    birth_date = serializers.DateField(
        required=False,
        style={'input_type': 'date'}
    )
    
    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 
            'password', 'birth_date', 'avatar', 
            'phone','role'
        ]
        
        extra_kwargs = {
            'id': {'read_only': True},
            'password': {'write_only': True},
            'email': {'required': True},
            'username': {'required': True},
        }
    def validate_username(self, value):
        request = self.context.get('request')
        
        if request:
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            
            bot_keywords = ['bot']
            
            if any(keyword.lower() in user_agent.lower() for keyword in bot_keywords):
                raise serializers.ValidationError(
                    "Регистрация через боты запрещена. Используйте браузер."
                )
            
            if not user_agent.strip():
                raise serializers.ValidationError(
                    "Некорректный браузер. Попробуйте другой."
                )
        
        if CustomUser.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                "Пользователь с таким именем уже существует."
            )
        
        return value
    
    def validate_email(self, value):
        if CustomUser.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "Пользователь с таким email уже существует."
            )
        
        return value
    
    def create(self, validated_data):

        password = validated_data.pop('password')
        
        user = CustomUser.objects.create(**validated_data)
        user.set_password(password)
        user.save()
        
        return user
    
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        return instance

class PublicUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'avatar', 'role']
        read_only_fields = ['id', 'username', 'avatar', 'role']

class UserProfileSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = UserProfile
        fields = [
            'id','bio', 'location', 'website', 'about', 'auditioned_time',
            'user_username','lovest_track', 'lovest_artist','created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at','user_username']

class GroupSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    members_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Group
        fields = ['id', 'name', 'owner', 'owner_username', 'members_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'owner', 'owner_username', 'created_at', 'updated_at']
    
    def get_members_count(self, obj):
        return obj.members.count()

class CommentSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    likes_count = serializers.SerializerMethodField()
    dislikes_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    is_disliked = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'user', 'user_username', 'content', 'pinned', 
                  'likes_count', 'dislikes_count', 'is_liked', 'is_disliked',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'user_username', 'created_at', 'updated_at']
    
    def get_likes_count(self, obj):
        return obj.likes.count()
    
    def get_dislikes_count(self, obj):
        return obj.dislikes.count()
    
    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return request.user in obj.likes.all()
        return False
    
    def get_is_disliked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return request.user in obj.dislikes.all()
        return False