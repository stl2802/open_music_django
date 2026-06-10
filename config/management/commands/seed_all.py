from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.db import transaction
import time


class Command(BaseCommand):
    help = 'Заполняет всю базу данных тестовыми данными'

    def add_arguments(self, parser):
        parser.add_argument(
            '--users',
            type=int,
            default=50,
            help='Количество пользователей (по умолчанию: 50)'
        )
        parser.add_argument(
            '--playlists',
            type=int,
            default=100,
            help='Количество плейлистов (по умолчанию: 100)'
        )
        parser.add_argument(
            '--tracks',
            type=int,
            default=500,
            help='Количество треков (по умолчанию: 500)'
        )
        parser.add_argument(
            '--skip-confirmation',
            action='store_true',
            help='Пропустить подтверждение'
        )

    def handle(self, *args, **options):
        users_count = options['users']
        playlists_count = options['playlists']
        tracks_count = options['tracks']
        skip_confirmation = options['skip_confirmation']

        if not skip_confirmation:
            self.stdout.write(
                self.style.WARNING(
                    f'Будет создано:\n'
                    f'- {users_count} пользователей\n'
                    f'- {playlists_count} плейлистов\n'
                    f'- {tracks_count} треков\n'
                    f'Продолжить? (y/N): '
                ),
                ending=''
            )
            
            if input().lower() != 'y':
                self.stdout.write(self.style.ERROR('Отменено'))
                return

        start_time = time.time()
        
        try:
            with transaction.atomic():
                self.stdout.write(self.style.SUCCESS('Начинаем заполнение базы данных...'))
                
                self.stdout.write('\n👥 Создаем пользователей...')
                call_command('seed_users', '--users', users_count, '--all')
                
                self.stdout.write('\n🎵 Создаем музыку...')
                call_command('seed_music', '--tracks', tracks_count, '--all')
                
                self.stdout.write('\n📋 Создаем плейлисты...')
                call_command('seed_playlists', '--playlists', playlists_count, '--all')
                
                self.stdout.write('\n📊 Создаем аналитику...')
                call_command('seed_analytics')
                
                elapsed_time = time.time() - start_time
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'\nБаза данных успешно заполнена за {elapsed_time:.2f} секунд!'
                    )
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Ошибка при заполнении базы: {e}')
            )
            raise