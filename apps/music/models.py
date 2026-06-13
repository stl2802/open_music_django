from django.db import models

from simple_history.models import HistoricalRecords


# Create your models here.
class Genre(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Название жанра")
    description = models.TextField(null=True, blank=True, verbose_name="Описание жанра")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="Слаг")
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="subgenres",
        verbose_name="Родительский жанр",
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Жанр"
        verbose_name_plural = "Жанры"
        ordering = ["name"]
        indexes = [models.Index(fields=["name"])]

    def __str__(self):
        return self.name

    def clean(self):
        # Проверка на циклическую зависимость
        if self.parent:
            current = self.parent
            visited = {self.id} if self.id else set()

            while current:
                if current.id in visited:
                    from django.core.exceptions import ValidationError

                    raise ValidationError({"parent": "Обнаружена циклическая зависимость в иерархии жанров"})
                visited.add(current.id)
                current = current.parent

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class Album(models.Model):
    title = models.CharField(max_length=200, verbose_name="Название альбома")
    artist = models.ForeignKey(
        "users.CustomUser",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="albums",
        verbose_name="Артист",
    )
    group = models.ForeignKey(
        "users.Band", null=True, blank=True, on_delete=models.CASCADE, related_name="albums", verbose_name="Группа"
    )
    cover = models.ImageField(upload_to="album_covers/", null=True, blank=True, verbose_name="Обложка")
    release_date = models.DateField(null=True, blank=True, verbose_name="Дата релиза")
    genre = models.ForeignKey(
        Genre, on_delete=models.SET_NULL, null=True, blank=True, related_name="albums", verbose_name="Жанр"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Альбом"
        verbose_name_plural = "Альбомы"
        ordering = ["title"]
        indexes = [models.Index(fields=["title"])]

    def __str__(self):
        return self.title


class Track(models.Model):
    title = models.CharField(max_length=200, verbose_name="Название трека")
    artist = models.ForeignKey(
        "users.CustomUser",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="tracks",
        verbose_name="Артист",
    )
    group = models.ForeignKey(
        "users.Band", null=True, blank=True, on_delete=models.CASCADE, related_name="tracks", verbose_name="Группа"
    )
    album = models.ForeignKey(
        Album, on_delete=models.CASCADE, null=True, blank=True, related_name="tracks", verbose_name="Альбом"
    )
    duration = models.DurationField(null=True, blank=True, verbose_name="Длительность")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    bitrate = models.IntegerField(null=True, blank=True, verbose_name="Битрейт")
    genre = models.ForeignKey(
        Genre, on_delete=models.SET_NULL, null=True, blank=True, related_name="tracks", verbose_name="Жанр"
    )
    file_size = models.PositiveIntegerField(null=True, blank=True, verbose_name="Размер файла")
    file_type = models.CharField(max_length=10, null=True, blank=True, verbose_name="Тип файла")
    status = models.CharField(max_length=20, default="draft", verbose_name="Статус публикации")
    release_date = models.DateField(null=True, blank=True, verbose_name="Дата релиза")
    is_explicit = models.BooleanField(default=False, verbose_name="Является ли трек с нецензурной лексикой")
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Трек"
        verbose_name_plural = "Треки"
        ordering = ["title"]
        indexes = [models.Index(fields=["title"])]

    def __str__(self):
        return self.title


class TrackFile(models.Model):
    QUALITY_CHOICES = [
        ("128", "128 kbps"),
        ("320", "320 kbps"),
        ("flac", "FLAC"),
        ("wav", "WAV"),
    ]

    FORMAT_CHOICES = [
        ("mp3", "MP3"),
        ("flac", "FLAC"),
        ("wav", "WAV"),
        ("m4a", "M4A"),
    ]

    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="files")
    audio_file = models.FileField(upload_to="tracks/", verbose_name="Аудиофайл")
    quality = models.CharField(max_length=10, choices=QUALITY_CHOICES)
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES)
    file_size = models.PositiveIntegerField(verbose_name="Размер файла (байты)")
    bitrate = models.PositiveIntegerField(null=True, blank=True)
    file_hash = models.CharField(max_length=32, blank=True, null=True, verbose_name="MD5 хэш файла")
    is_primary = models.BooleanField(default=False, verbose_name="Основной файл")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    def __str__(self):
        return f"{self.track.title} - {self.quality} - {self.format}"

    class Meta:
        unique_together = ["track", "quality", "format"]


class TrackLike(models.Model):
    track = models.ForeignKey(Track, on_delete=models.CASCADE, verbose_name="Трек")
    user = models.ForeignKey("users.CustomUser", on_delete=models.CASCADE, verbose_name="Пользователь")
    liked_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата лайка")

    class Meta:
        verbose_name = "Лайк трека"
        verbose_name_plural = "Лайки треков"
        ordering = ["-liked_at"]
        indexes = [models.Index(fields=["liked_at"])]

    def __str__(self):
        return f"{self.user.username} лайкнул трек {self.track.title}"


class TrackDislike(models.Model):
    track = models.ForeignKey(Track, on_delete=models.CASCADE, verbose_name="Трек")
    user = models.ForeignKey("users.CustomUser", on_delete=models.CASCADE, verbose_name="Пользователь")
    disliked_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата дизлайка")

    class Meta:
        verbose_name = "Дизлайк трека"
        verbose_name_plural = "Дизлайки треков"
        ordering = ["-disliked_at"]
        indexes = [models.Index(fields=["disliked_at"])]

    def __str__(self):
        return f"{self.user.username} дизлайкнул трек {self.track.title}"


class TrackComment(models.Model):
    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="comments", verbose_name="Трек")
    user = models.ForeignKey(
        "users.CustomUser", on_delete=models.CASCADE, related_name="track_comments", verbose_name="Пользователь"
    )
    content = models.TextField(verbose_name="Содержание комментария")
    likes = models.ManyToManyField(
        "users.CustomUser", blank=True, related_name="liked_track_comments", verbose_name="Лайки"
    )
    dislikes = models.ManyToManyField(
        "users.CustomUser", blank=True, related_name="disliked_track_comments", verbose_name="Дизлайки"
    )
    pinned = models.BooleanField(default=False, verbose_name="Закрепленный комментарий")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    approved = models.BooleanField(default=False, verbose_name="Одобрено модератором")

    class Meta:
        verbose_name = "Комментарий к треку"
        verbose_name_plural = "Комментарии к трекам"
        ordering = ["-pinned", "-created_at"]
        indexes = [models.Index(fields=["created_at"])]

    def __str__(self):
        return f"Комментарий к {self.track.title} от {self.user.username}"


class AlbumComment(models.Model):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name="comments", verbose_name="Альбом")
    user = models.ForeignKey(
        "users.CustomUser", on_delete=models.CASCADE, related_name="album_comments", verbose_name="Пользователь"
    )
    content = models.TextField(verbose_name="Содержание комментария")
    likes = models.ManyToManyField(
        "users.CustomUser", blank=True, related_name="liked_album_comments", verbose_name="Лайки"
    )
    dislikes = models.ManyToManyField(
        "users.CustomUser", blank=True, related_name="disliked_album_comments", verbose_name="Дизлайки"
    )
    pinned = models.BooleanField(default=False, verbose_name="Закрепленный комментарий")
    approved = models.BooleanField(default=False, verbose_name="Одобрено модератором")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Комментарий к альбому"
        verbose_name_plural = "Комментарии к альбомам"
        ordering = ["-pinned", "-created_at"]
        indexes = [models.Index(fields=["created_at"])]

    def __str__(self):
        return f"Комментарий к {self.album.title} от {self.user.username}"


class AlbumRating(models.Model):
    from django.core.validators import MaxValueValidator, MinValueValidator

    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name="ratings", verbose_name="Альбом")
    user = models.ForeignKey(
        "users.CustomUser", on_delete=models.CASCADE, related_name="album_ratings", verbose_name="Пользователь"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="Оценка"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Оценка альбома"
        verbose_name_plural = "Оценки альбомов"
        unique_together = ["album", "user"]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.album.title}: {self.rating}/5"


class TrackRating(models.Model):
    from django.core.validators import MaxValueValidator, MinValueValidator

    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="ratings", verbose_name="Трек")
    user = models.ForeignKey(
        "users.CustomUser", on_delete=models.CASCADE, related_name="track_ratings", verbose_name="Пользователь"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="Оценка"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Оценка трека"
        verbose_name_plural = "Оценки треков"
        unique_together = ["track", "user"]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.track.title}: {self.rating}/5"
