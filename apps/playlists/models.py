from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

class Playlist(models.Model):
    title = models.CharField(max_length=255,verbose_name='Название плейлиста')
    description = models.TextField(blank=True,verbose_name='Описание плейлиста')
    created_at = models.DateTimeField(auto_now_add=True,verbose_name='Дата создания плейлиста')
    updated_at = models.DateTimeField(auto_now=True,verbose_name='Дата обновления плейлиста')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='playlists',\
                              verbose_name='Владелец плейлиста')
    is_public = models.BooleanField(default=False,verbose_name='Публичный плейлист')
    cover_image = models.ImageField(upload_to='playlist_covers/', blank=True, null=True,\
                                    verbose_name='Обложка плейлиста')
    is_collaborative = models.BooleanField(default=False,verbose_name='Совместный плейлист')
    
    class Meta:
        verbose_name = 'Плейлист'
        verbose_name_plural = 'Плейлисты'

    def __str__(self):
        return self.title
    
class PlaylistTrack(models.Model):
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, related_name='tracks',\
                                 verbose_name='Плейлист')
    track = models.ForeignKey('music.Track', on_delete=models.CASCADE, related_name='playlist_tracks',\
                              verbose_name='Трек')
    added_at = models.DateTimeField(auto_now_add=True,verbose_name='Дата добавления трека в плейлист')
    
    class Meta:
        verbose_name = 'Трек в плейлисте'
        verbose_name_plural = 'Треки в плейлистах'
        unique_together = ('playlist', 'track')

    def __str__(self):
        return f'{self.track.title} в {self.playlist.title}'
    
class PlaylistFollow(models.Model):
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, related_name='followers',\
                                verbose_name='Плейлист')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followed_playlists',\
                             verbose_name='Подписчик')
    followed_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата подписки')

    class Meta:
        verbose_name = 'Подписка на плейлист'
        verbose_name_plural = 'Подписки на плейлисты'
        unique_together = ('playlist', 'user')

    def __str__(self):
        return f'{self.user.username} подписан на {self.playlist.title}'

class PlaylistCategory(models.Model):
    name = models.CharField(max_length=255, unique=True, verbose_name='Название категории')
    description = models.TextField(blank=True, verbose_name='Описание категории')

    class Meta:
        verbose_name = 'Категория плейлистов'
        verbose_name_plural = 'Категории плейлистов'

    def __str__(self):
        return f'название категории: {self.name}'

class FavoriteTrack(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorite_tracks',\
                             verbose_name='Пользователь')
    track = models.ForeignKey('music.Track', on_delete=models.CASCADE, related_name='favorited_by',\
                               verbose_name='Избранный трек')
    added_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления в избранное')

    volume_level = models.FloatField(
        null=True, 
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(2.0)],
        verbose_name='Уровень громкости'
    )

    class Meta:
        verbose_name = 'Избранный трек'
        verbose_name_plural = 'Избранные треки'
        unique_together = ('user', 'track')

    def __str__(self):
        return f'{self.user.username} - {self.track.title}'

class RecentlyPlayed(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recently_played',\
                             verbose_name='Пользователь')
    track = models.ForeignKey('music.Track', on_delete=models.CASCADE, related_name='recently_played_by',\
                               verbose_name='Недавно прослушанный трек')
    played_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата прослушивания')

    class Meta:
        verbose_name = 'Недавно прослушанный трек'
        verbose_name_plural = 'Недавно прослушанные треки'
        ordering = ['-played_at']

    def __str__(self):
        return f'{self.user.username} - {self.track.title} (played at {self.played_at})'