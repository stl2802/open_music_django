from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import (
    Album,
    AlbumComment,
    AlbumRating,
    Genre,
    Track,
    TrackComment,
    TrackDislike,
    TrackFile,
    TrackLike,
    TrackRating,
)


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ["id", "name", "slug", "description", "parent", "created_at", "updated_at"]

        extra_kwargs = {
            "id": {"read_only": True},
            "name": {"required": True},
            "slug": {"required": True},
            "created_at": {"read_only": True},
            "updated_at": {"read_only": True},
        }


class TrackSerializer(serializers.ModelSerializer):
    files = serializers.SerializerMethodField()
    primary_file = serializers.SerializerMethodField()
    genre_detail = GenreSerializer(source="genre", read_only=True)
    artist_name = serializers.CharField(source="artist.username", read_only=True)
    group_name = serializers.CharField(source="group.name", read_only=True)
    album_title = serializers.CharField(source="album.title", read_only=True)
    likes_count = serializers.SerializerMethodField()
    plays_count = serializers.SerializerMethodField()
    duration_formatted = serializers.SerializerMethodField()

    class Meta:
        model = Track
        fields = [
            "id",
            "title",
            "artist",
            "artist_name",
            "group",
            "group_name",
            "album",
            "album_title",
            "duration",
            "duration_formatted",
            "release_date",
            "status",
            "is_explicit",
            "bitrate",
            "genre",
            "genre_detail",
            "files",
            "primary_file",
            "likes_count",
            "plays_count",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
            "updated_at": {"read_only": True},
        }

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_files(self, obj) -> list:
        files = obj.files.all()
        return TrackFileSerializer(files, many=True, context=self.context).data

    @extend_schema_field(serializers.DictField())
    def get_primary_file(self, obj) -> dict:
        try:
            primary_file = obj.files.filter(is_primary=True).first()
            if primary_file:
                return TrackFileSerializer(primary_file, context=self.context).data
            return None
        except:
            return None

    @extend_schema_field(serializers.IntegerField)
    def get_likes_count(self, obj) -> int:
        return getattr(obj, "likes_count", 0)

    @extend_schema_field(serializers.IntegerField)
    def get_plays_count(self, obj) -> int:
        return getattr(obj, "plays_count", 0)

    @extend_schema_field(serializers.CharField)
    def get_duration_formatted(self, obj) -> str:
        if obj.duration:
            total_seconds = int(obj.duration.total_seconds())
            minutes = total_seconds // 60
            seconds = total_seconds % 60
            return f"{minutes}:{seconds:02d}"
        return "0:00"

    def validate_title(self, value):
        if self.instance:
            if Track.objects.filter(title=value, artist=self.instance.artist).exclude(pk=self.instance.pk).exists():
                raise serializers.ValidationError("У этого артиста уже есть трек с таким названием")
        return value


class TrackFileSerializer(serializers.ModelSerializer):
    audio_file = serializers.FileField(
        write_only=True,
        required=True,
    )

    class Meta:
        model = TrackFile
        fields = [
            "id",
            "audio_file",
            "quality",
            "format",
            "file_size",
            "bitrate",
            "is_primary",
            "created_at",
            "updated_at",
            "file_hash",
        ]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
            "updated_at": {"read_only": True},
            "file_hash": {"read_only": True},
        }

    def validate_audio_file(self, value):
        import hashlib

        value.seek(0)
        file_hash = hashlib.md5(value.read()).hexdigest()
        value.seek(0)

        if TrackFile.objects.filter(file_hash=file_hash).exists():
            raise serializers.ValidationError("Такой аудиофайл уже загружен")

        allowed_extensions = [".mp3", ".wav", ".flac", ".aac", ".midi"]
        if not any(value.name.lower().endswith(ext) for ext in allowed_extensions):
            raise serializers.ValidationError("Поддерживаются только аудио форматы: MP3, WAV, FLAC, AAC, MIDI")
        if value.size > 50 * 1024 * 1024:
            raise serializers.ValidationError("Размер файла не должен превышать 50MB")

        return value

    def create(self, validated_data):
        import hashlib
        import os

        audio_file = validated_data["audio_file"]

        try:
            audio_file.seek(0)
            file_hash = hashlib.md5(audio_file.read()).hexdigest()
            audio_file.seek(0)
            validated_data["file_hash"] = file_hash

            validated_data["format"] = os.path.splitext(audio_file.name)[1][1:].upper()
            validated_data["file_size"] = audio_file.size

            try:
                from mutagen import File

                audio_info = File(audio_file)
                validated_data["bitrate"] = getattr(audio_info.info, "bitrate", 0) if audio_info else 0
            except ImportError:
                validated_data["bitrate"] = 0
            except Exception:
                validated_data["bitrate"] = 0

        except Exception as e:
            raise serializers.ValidationError(f"Ошибка обработки файла: {str(e)}")

        return super().create(validated_data)


class AlbumSerializer(serializers.ModelSerializer):
    tracks = serializers.PrimaryKeyRelatedField(many=True, queryset=Track.objects.all(), write_only=True)
    tracks_detail = TrackSerializer(source="tracks", many=True, read_only=True)
    genre = GenreSerializer(many=False, read_only=True, required=False)
    title = serializers.CharField(
        required=True,
        validators=[UniqueValidator(queryset=Album.objects.all(), message="Альбом с таким названием уже существует.")],
    )

    class Meta:
        model = Album
        fields = [
            "id",
            "title",
            "artist",
            "release_date",
            "genre",
            "created_at",
            "updated_at",
            "tracks",
            "tracks_detail",
        ]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
            "updated_at": {"read_only": True},
        }

    def update(self, instance, validated_data):
        tracks_data = validated_data.pop("tracks", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if tracks_data is not None:
            instance.tracks.set(tracks_data)

        return instance

    def create(self, validated_data):
        tracks_ids = validated_data.pop("tracks")
        album = Album.objects.create(**validated_data)
        album.tracks.set(tracks_ids)
        return album

    def add_track(self, album, track_id):
        if self.instance:
            if self.instance.tracks.filter(id=track_id).exists():
                raise serializers.ValidationError(
                    f'Трек  c id"{track_id}" уже добавлен в альбом "{self.instance.title}". Дублирование треков не разрешено.'
                )
            if album.tracks.filter(id=track_id).exists():
                raise serializers.ValidationError(
                    f'Трек с id "{track_id}" уже добавлен в альбом "{album.title}". Дублирование треков не разрешено.'
                )
        album.tracks.add(track_id)

    def remove_track(self, album, track_id):
        if not album.tracks.filter(id=track_id).exists():
            raise serializers.ValidationError(
                f'Трек с id "{track_id}" не найден в альбоме "{album.title}". Невозможно удалить несуществующий трек.'
            )
        album.tracks.remove(track_id)

    def validate_tracks(self, value):
        if len(value) == 0:
            raise serializers.ValidationError("Альбом должен содержать хотя бы один трек")

        track_ids = set(track.id for track in value)

        albums_query = Album.objects.prefetch_related("tracks")
        if self.instance:
            albums_query = albums_query.exclude(pk=self.instance.pk)

        for album in albums_query:
            existing_track_ids = set(album.tracks.values_list("id", flat=True))

            if track_ids == existing_track_ids and len(track_ids) > 0:
                raise serializers.ValidationError(
                    f'Альбом "{album.title}" уже содержит идентичный набор треков. '
                    f"Создание дубликатов не разрешено."
                )

        return value


class TrackLikeSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    user_name = serializers.CharField(source="user.username", read_only=True)
    track_id = serializers.IntegerField(source="track.id", read_only=True)
    track_title = serializers.CharField(source="track.title", read_only=True)
    track_artist = serializers.CharField(source="track.artist.username", read_only=True)

    class Meta:
        model = TrackLike
        fields = ["id", "user_id", "user_name", "track_id", "track_title", "track_artist", "created_at"]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
        }

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class TrackDislikeSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    user_name = serializers.CharField(source="user.username", read_only=True)
    track_id = serializers.IntegerField(source="track.id", read_only=True)
    track_title = serializers.CharField(source="track.title", read_only=True)
    track_artist = serializers.CharField(source="track.artist.username", read_only=True)

    class Meta:
        model = TrackDislike
        fields = ["id", "user_id", "user_name", "track_id", "track_title", "track_artist", "created_at"]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
        }

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class TrackCommentSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    user_name = serializers.CharField(source="user.username", read_only=True)
    user_avatar = serializers.ImageField(source="user.avatar", read_only=True)
    track_id = serializers.IntegerField(source="track.id", read_only=True)
    track_title = serializers.CharField(source="track.title", read_only=True)
    track_artist = serializers.CharField(source="track.artist.username", read_only=True)
    likes_count = serializers.SerializerMethodField()
    dislikes_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    is_disliked = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = TrackComment
        fields = [
            "id",
            "user_id",
            "user_name",
            "user_avatar",
            "track_id",
            "track_title",
            "track_artist",
            "content",
            "likes_count",
            "dislikes_count",
            "is_liked",
            "is_disliked",
            "is_owner",
            "pinned",
            "created_at",
            "updated_at",
            "approved",
        ]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
            "updated_at": {"read_only": True},
            "approved": {"read_only": True},
            "pinned": {"read_only": True},
        }

    @extend_schema_field(serializers.IntegerField)
    def get_likes_count(self, obj) -> int:
        return obj.likes.count()

    @extend_schema_field(serializers.IntegerField)
    def get_dislikes_count(self, obj) -> int:
        return obj.dislikes.count()

    @extend_schema_field(serializers.BooleanField)
    def get_is_liked(self, obj) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.likes.filter(id=request.user.id).exists()
        return False

    @extend_schema_field(serializers.BooleanField)
    def get_is_disliked(self, obj) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.dislikes.filter(id=request.user.id).exists()
        return False

    @extend_schema_field(serializers.BooleanField)
    def get_is_owner(self, obj) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.user == request.user
        return False

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class AlbumCommentSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    user_name = serializers.CharField(source="user.username", read_only=True)
    user_avatar = serializers.ImageField(source="user.avatar", read_only=True)
    album_id = serializers.IntegerField(source="album.id", read_only=True)
    album_title = serializers.CharField(source="album.title", read_only=True)
    likes_count = serializers.SerializerMethodField()
    dislikes_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    is_disliked = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = AlbumComment
        fields = [
            "id",
            "user_id",
            "user_name",
            "user_avatar",
            "album_id",
            "album_title",
            "content",
            "likes_count",
            "dislikes_count",
            "is_liked",
            "is_disliked",
            "is_owner",
            "pinned",
            "approved",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
            "updated_at": {"read_only": True},
            "approved": {"read_only": True},
            "pinned": {"read_only": True},
        }

    @extend_schema_field(serializers.IntegerField)
    def get_likes_count(self, obj) -> int:
        return obj.likes.count()

    @extend_schema_field(serializers.IntegerField)
    def get_dislikes_count(self, obj) -> int:
        return obj.dislikes.count()

    @extend_schema_field(serializers.BooleanField)
    def get_is_liked(self, obj) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.likes.filter(id=request.user.id).exists()
        return False

    @extend_schema_field(serializers.BooleanField)
    def get_is_disliked(self, obj) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.dislikes.filter(id=request.user.id).exists()
        return False

    @extend_schema_field(serializers.BooleanField)
    def get_is_owner(self, obj) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.user == request.user
        return False


class AlbumRatingSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.username", read_only=True)
    album_title = serializers.CharField(source="album.title", read_only=True)

    class Meta:
        model = AlbumRating
        fields = ["id", "album", "album_title", "user_name", "rating", "created_at", "updated_at"]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
            "updated_at": {"read_only": True},
        }

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Оценка должна быть от 1 до 5")
        return value


class TrackRatingSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.username", read_only=True)
    track_title = serializers.CharField(source="track.title", read_only=True)

    class Meta:
        model = TrackRating
        fields = ["id", "track", "track_title", "user_name", "rating", "created_at", "updated_at"]
        extra_kwargs = {
            "id": {"read_only": True},
            "created_at": {"read_only": True},
            "updated_at": {"read_only": True},
        }

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Оценка должна быть от 1 до 5")
        return value
