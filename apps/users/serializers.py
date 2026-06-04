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
    class Meta:
        model = Group
        fields = ['name', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

class CommentSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Comment
        fields = ['id','user', 'content', 'pinned', 'created_at', 'updated_at','user_username']
        read_only_fields = ['id', 'created_at', 'updated_at','user_username']