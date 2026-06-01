from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Очищает всю базу данных кроме суперпользователей'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-confirmation',
            action='store_true',
            help='Пропустить подтверждение'
        )

    def handle(self, *args, **options):
        skip_confirmation = options['skip_confirmation']

        if not skip_confirmation:
            self.stdout.write(
                self.style.WARNING(
                    'ВНИМАНИЕ! Это удалит ВСЕ данные из базы кроме суперпользователей!\n'
                    'Продолжить? (y/N): '
                ),
                ending=''
            )
            
            if input().lower() != 'y':
                self.stdout.write(self.style.ERROR('Отменено'))
                return

        try:
            with transaction.atomic():
                self.stdout.write(self.style.SUCCESS('Начинаем очистку базы данных...'))
                
                User = get_user_model()
                superusers = list(User.objects.filter(is_superuser=True))
                
                self.stdout.write(f'Найдено {len(superusers)} суперпользователей (будут сохранены)')
                
                self.clear_playlists_data()
                self.clear_music_data()
                self.clear_users_data()
                
                if superusers:
                    self.stdout.write('Восстанавливаем суперпользователей...')
                    for superuser in superusers:
                        superuser.pk = None 
                        superuser.save()
                
                self.stdout.write(
                    self.style.SUCCESS('База данных успешно очищена!')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Ошибка при очистке базы: {e}')
            )
            raise

    def clear_playlists_data(self):
        from apps.playlists.models import (
            PlaylistTrack, PlaylistFollow, FavoriteTrack, 
            RecentlyPlayed, Playlist, PlaylistCategory
        )
        
        self.stdout.write('Очищаем данные плейлистов...')
        
        PlaylistTrack.objects.all().delete()
        PlaylistFollow.objects.all().delete()
        FavoriteTrack.objects.all().delete()
        RecentlyPlayed.objects.all().delete()
        Playlist.objects.all().delete()
        PlaylistCategory.objects.all().delete()
        
        self.stdout.write('Данные плейлистов очищены')

    def clear_music_data(self):
        from apps.music.models import (
            TrackComment, TrackDislike, TrackLike, TrackPlay,
            TrackFile, Track, Album, Genre
        )
        
        self.stdout.write('Очищаем музыкальные данные...')
        
        TrackComment.objects.all().delete()
        TrackDislike.objects.all().delete()
        TrackLike.objects.all().delete()
        TrackPlay.objects.all().delete()
        TrackFile.objects.all().delete()
        Track.objects.all().delete()
        Album.objects.all().delete()
        Genre.objects.all().delete()
        
        self.stdout.write('Музыкальные данные очищены')

    def clear_users_data(self):
        from apps.users.models import (
            Comment, UserSubscription, Group, UserProfile, CustomUser
        )
        
        self.stdout.write('Очищаем данные пользователей...')
        
        Comment.objects.all().delete()
        UserSubscription.objects.all().delete()
        Group.objects.all().delete()
        UserProfile.objects.all().delete()
        CustomUser.objects.all().delete()
        
        self.stdout.write('Данные пользователей очищены')