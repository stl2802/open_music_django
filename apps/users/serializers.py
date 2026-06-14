from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import Band, Comment, CustomUser, UserProfile


class CustomUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={"input_type": "password"}, min_length=8)
    username = serializers.CharField(
        max_length=150,
        validators=[
            UniqueValidator(queryset=CustomUser.objects.all(), message="Пользователь с таким именем уже существует.")
        ],
    )
    email = serializers.EmailField(
        required=True,
        style={"input_type": "email", "placeholder": "example@mail.com"},
        validators=[
            UniqueValidator(queryset=CustomUser.objects.all(), message="Пользователь с таким email уже существует.")
        ],
    )
    birth_date = serializers.DateField(required=False, style={"input_type": "date"})

    class Meta:
        model = CustomUser
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "password",
            "birth_date",
            "avatar",
            "phone",
            "role",
        ]

        extra_kwargs = {
            "id": {"read_only": True},
            "password": {"write_only": True},
            "email": {"required": True},
            "username": {"required": True},
        }

    def create(self, validated_data):

        password = validated_data.pop("password")

        user = CustomUser.objects.create(**validated_data)
        user.set_password(password)
        user.save()

        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password:
            instance.set_password(password)

        instance.save()
        return instance


class PublicUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ["id", "username", "avatar", "role"]
        read_only_fields = ["id", "username", "avatar", "role"]


class UserProfileSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "bio",
            "location",
            "website",
            "about",
            "auditioned_time",
            "user_username",
            "lovest_track",
            "lovest_artist",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "user_username"]


class BandSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source="owner.username", read_only=True)
    members_count = serializers.SerializerMethodField()

    class Meta:
        model = Band
        fields = ["id", "name", "owner", "owner_username", "members_count", "created_at", "updated_at"]
        read_only_fields = ["id", "owner", "owner_username", "created_at", "updated_at"]

    @extend_schema_field(serializers.IntegerField)
    def get_members_count(self, obj) -> int:
        return obj.members.count()


class CommentSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source="user.username", read_only=True)
    likes_count = serializers.IntegerField(read_only=True)
    dislikes_count = serializers.IntegerField(read_only=True)
    is_liked = serializers.BooleanField(read_only=True)
    is_disliked = serializers.BooleanField(read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "user",
            "user_username",
            "content",
            "pinned",
            "likes_count",
            "dislikes_count",
            "is_liked",
            "is_disliked",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "user_username", "created_at", "updated_at"]
