from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class UserAnalytics(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,related_name='analytics',\
        verbose_name='Пользователь')
    total_listening_time = models.DurationField(default='00:00:00',verbose_name='Общее время прослушивания')
    favorite_genres = models.JSONField(default=dict,verbose_name='Любимые жанры',help_text='Словарь: {genre_name: percentage}')
    listening_patterns = models.JSONField(default=dict,verbose_name='Паттерны прослушивания',help_text='Время дня, дни недели и т.д.')
    tracks_discovered = models.PositiveIntegerField(default=0,verbose_name='Треков открыто')
    playlists_created = models.PositiveIntegerField(default=0,verbose_name='Плейлистов создано')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        verbose_name = 'Аналитика пользователя'
        verbose_name_plural = 'Аналитика пользователей'
        ordering = ['-updated_at']
    
    def __str__(self):
        return f'Аналитика: {self.user.username}'


class DailyStats(models.Model):
    date = models.DateField(unique=True, verbose_name='Дата')
    total_plays = models.PositiveIntegerField(default=0, verbose_name='Всего прослушиваний')
    unique_users = models.PositiveIntegerField(default=0, verbose_name='Уникальных пользователей')
    new_registrations = models.PositiveIntegerField(default=0, verbose_name='Новых регистраций')
    new_tracks_uploaded = models.PositiveIntegerField(default=0, verbose_name='Загружено треков')
    total_listening_time = models.DurationField(default='00:00:00', verbose_name='Общее время прослушивания')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    
    class Meta:
        verbose_name = 'Ежедневная статистика'
        verbose_name_plural = 'Ежедневная статистика'
        ordering = ['-date']
        indexes = [models.Index(fields=['-date'])]
    
    def __str__(self):
        return f'Статистика за {self.date}'


class PlaybackSession(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,related_name='playback_sessions',\
        verbose_name='Пользователь')
    track = models.ForeignKey('music.Track', on_delete=models.CASCADE,related_name='playback_sessions',verbose_name='Трек')
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='Начало прослушивания')
    ended_at = models.DateTimeField(null=True, blank=True, verbose_name='Конец прослушивания')
    duration_listened = models.DurationField(verbose_name='Длительность прослушивания')
    completed = models.BooleanField(default=False, verbose_name='Прослушан полностью')
    source = models.CharField(max_length=50, verbose_name='Источник', help_text='web, mobile, desktop')
    final_volume = models.FloatField(
        null=True, 
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(2.0)],
        verbose_name='Финальная громкость'
    )
    
    class Meta:
        verbose_name = 'Сессия прослушивания'
        verbose_name_plural = 'Сессии прослушивания'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['-started_at']),
            models.Index(fields=['user', '-started_at']),
            models.Index(fields=['track', '-started_at']),
        ]
    
    def __str__(self):
        return f'{self.user.username} - {self.track.title} ({self.started_at})'


class TrackAnalytics(models.Model):
    track = models.OneToOneField('music.Track', on_delete=models.CASCADE,related_name='analytics', verbose_name='Трек')
    total_plays = models.PositiveIntegerField(default=0, verbose_name='Всего прослушиваний')
    unique_listeners = models.PositiveIntegerField(default=0, verbose_name='Уникальных слушателей')
    completion_rate = models.FloatField(default=0.0,verbose_name='Процент завершения',help_text='Процент пользователей, прослушавших до конца')
    skip_rate = models.FloatField( default=0.0,verbose_name='Процент пропусков',help_text='Процент пропущенных прослушиваний')
    avg_listening_position = models.FloatField(default=0.0,verbose_name='Средняя позиция прослушивания', help_text='До какого момента в среднем слушают (в процентах)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')
    
    class Meta:
        verbose_name = 'Аналитика трека'
        verbose_name_plural = 'Аналитика треков'
        ordering = ['-total_plays']
    
    def __str__(self):
        return f'Аналитика: {self.track.title}'
