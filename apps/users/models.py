from django.conf import settings
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator

class CustomUser(AbstractUser):
    ROLES = [
        ('user', 'Пользователь'),
        ('admin', 'Администратор'),
        ('moderator', 'Модератор'),
        ('guest', 'Гость'),
    ]
    username = models.CharField(max_length=150, unique=True, verbose_name='Имя пользователя')
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name='Аватар')
    birth_date = models.DateField(null=True, blank=True, verbose_name='Дата рождения')
    phone = models.CharField(max_length=20, null=True, blank=True, verbose_name='Телефон')
    is_artist = models.BooleanField(default=False, verbose_name='Является артистом')
    is_verified = models.BooleanField(default=False, verbose_name='Подтвержденный аккаунт')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    email = models.EmailField(unique=True, verbose_name='Электронная почта')
    role = models.CharField(max_length=20, choices=ROLES, default='user', null=True, blank=True, \
                            verbose_name='Роль пользователя')
    
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name='custom_users',
        related_query_name='custom_user',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='custom_users',
        related_query_name='custom_user',
    )

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        get_latest_by = 'created_at'
        ordering = ['username']

    def __str__(self):
        return self.username
    
class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, \
                                related_name='profile', verbose_name='Пользователь')
    bio = models.TextField(null=True, blank=True, verbose_name='Биография')
    location = models.CharField(max_length=255, null=True, blank=True, verbose_name='Местоположение')
    website = models.URLField(null=True, blank=True, verbose_name='Веб-сайт')
    lovest_track= models.ForeignKey('music.Track', null=True, blank=True, on_delete=models.SET_NULL, \
                                     verbose_name='Любимый трек')
    lovest_artist = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, \
                                      related_name='fans', verbose_name='Любимый артист')
    about = models.TextField(null=True, blank=True, verbose_name='Описание профиля')

    favourite_genres = models.ManyToManyField('music.Genre', blank=True, related_name='genre_fans', \
                                              verbose_name='Любимые жанры')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'
        ordering = ['user']
        indexes = [models.Index(fields=['user'])]
    
    def __str__(self):
        return f'Профиль {self.user.username}'

    def clean(self):
        if self.website and not self.user.is_artist:
            raise ValidationError({
                'website': 'Только артисты могут указывать веб-сайт'
            })
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

class UserSubscription(models.Model):
    subscriber = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   related_name='user_subscriptions', verbose_name='Подписчик')
    target_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                    related_name='user_subscribers', verbose_name='Целевой пользователь')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата подписки')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    def __str__(self):
        return f'{self.subscriber.username} -> {self.target_user.username}'
    

class Band(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название группы')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, \
                              related_name='owned_groups', verbose_name='Владелец группы')
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='music_groups',\
                                      verbose_name='Участники группы')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    def __str__(self):
        return f'группа под названием {self.name}'
    
class Comment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, \
                             related_name='comments', verbose_name='Пользователь')
    content = models.TextField(verbose_name='Содержание комментария')
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, \
                                   related_name='liked_comments', verbose_name='Лайки')
    dislikes = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, \
                                      related_name='disliked_comments', verbose_name='Дизлайки')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    pinned = models.BooleanField(default=False, verbose_name='Закрепленный комментарий')
    
    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['created_at'])]