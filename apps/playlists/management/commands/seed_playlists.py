from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
import random


class Command(BaseCommand):
    help = 'Заполняет базу данных плейлистами и связанными данными'
    
    def __init__(self):
        super().__init__()
        self.fake = Faker('ru_RU')
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--playlists',
            type=int,
            default=30,
            help='Количество плейлистов для создания'
        )
        parser.add_argument(
            '--tracks',
            action='store_true',
            help='Добавить треки в плейлисты'
        )
        parser.add_argument(
            '--follows',
            action='store_true',
            help='Создать подписки на плейлисты'
        )
        parser.add_argument(
            '--favorites',
            action='store_true',
            help='Создать избранные треки'
        )
        parser.add_argument(
            '--recent',
            action='store_true',
            help='Создать историю прослушиваний'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Создать всё (плейлисты, треки, подписки, избранное, историю)'
        )
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Очистить существующие данные перед заполнением'
        )
    
    def handle(self, *args, **options):
        if options['flush']:
            self.flush_data()
        
        playlists_count = options['playlists']
        
        try:
            with transaction.atomic():
                if not self.check_dependencies():
                    return
                
                playlists = self.create_playlists(playlists_count)
                
                if options['all'] or options['tracks']:
                    self.add_tracks_to_playlists(playlists)
                
                if options['all'] or options['follows']:
                    self.create_playlist_follows(playlists)
                
                if options['all'] or options['favorites']:
                    self.create_favorite_tracks()
                
                if options['all'] or options['recent']:
                    self.create_recent_plays()
                
            self.stdout.write(
                self.style.SUCCESS(f'Успешно создано данных для {len(playlists)} плейлистов')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Ошибка: {str(e)}')
            )
            raise
    
    def check_dependencies(self):
        from apps.users.models import CustomUser
        from apps.music.models import Track
        
        users_count = CustomUser.objects.count()
        tracks_count = Track.objects.count()
        
        if users_count == 0:
            self.stdout.write(
                self.style.ERROR('Нет пользователей! Сначала запустите: python manage.py seed_users')
            )
            return False
        
        if tracks_count == 0:
            self.stdout.write(
                self.style.WARNING('Нет треков! Рекомендуется запустить: python manage.py seed_music')
            )
        
        self.stdout.write(f'Найдено: {users_count} пользователей, {tracks_count} треков')
        return True
    
    def flush_data(self):
        from apps.playlists.models import (
            Playlist, PlaylistTrack, PlaylistFollow, 
            FavoriteTrack, RecentlyPlayed, PlaylistCategory
        )
        
        self.stdout.write('Очищаются существующие данные плейлистов...')
        
        RecentlyPlayed.objects.all().delete()
        FavoriteTrack.objects.all().delete()
        PlaylistFollow.objects.all().delete()
        PlaylistTrack.objects.all().delete()
        Playlist.objects.all().delete()
        PlaylistCategory.objects.all().delete()
        
        self.stdout.write('Данные плейлистов очищены')
    
    def create_playlists(self, count):
        from apps.playlists.models import Playlist, PlaylistCategory
        from apps.users.models import CustomUser
        
        self.stdout.write(f'Создем {count} плейлистов...')
        
        categories = self.create_categories()
        
        users = list(CustomUser.objects.all())
        if not users:
            raise ValueError("Нет пользователей для создания плейлистов")
        
        playlists = []
        playlist_names = set()
        
        playlist_name_templates = [
            "Моя музыка",
            "Любимые треки",
            "Для работы", 
            "Для тренировок",
            "Релакс",
            "Вечерняя музыка",
            "Утренний плейлист",
            "Дорожная музыка",
            "Танцевальная",
            "Рок коллекция",
            "Джаз вечер",
            "Поп хиты",
            "Инди музыка",
            "Электронная",
            "Классика",
            "Новинки",
            "Старые хиты",
            "Грустная музыка",
            "Веселая музыка",
            "Концентрация"
        ]
        
        for i in range(count):
            if i < len(playlist_name_templates):
                base_name = playlist_name_templates[i]
            else:
                base_name = f"{self.fake.word().title()} {random.choice(['Mix', 'Collection', 'Playlist', 'Hits'])}"
            
            name = base_name
            counter = 1
            while name in playlist_names:
                name = f"{base_name} {counter}"
                counter += 1
            playlist_names.add(name)
            
            playlist = Playlist(
                title=name,
                description=self.fake.paragraph() if self.fake.boolean(chance_of_getting_true=60) else "",
                owner=random.choice(users),
                is_public=self.fake.boolean(chance_of_getting_true=70),
                is_collaborative=self.fake.boolean(chance_of_getting_true=15),
            )
            
            if self.fake.boolean(chance_of_getting_true=40):
                playlist.cover_image = f'playlist_covers/fake_cover_{random.randint(1, 10)}.jpg'
            
            playlists.append(playlist)
            
            if (i + 1) % 10 == 0:
                self.stdout.write(f'Подготовлено {i + 1}/{count} плейлистов')
        
        created_playlists = Playlist.objects.bulk_create(playlists)
        self.stdout.write(f'Созданем {len(created_playlists)} плейлистов')
        
        return Playlist.objects.all().order_by('-id')[:count]
    
    def create_categories(self):
        from apps.playlists.models import PlaylistCategory
        
        categories_data = [
            ("Рок", "Рок музыка всех направлений"),
            ("Поп", "Популярная музыка"),
            ("Джаз", "Джазовые композиции"),
            ("Электронная", "Электронная и танцевальная музыка"),
            ("Классическая", "Классическая музыка"),
            ("Хип-хоп", "Хип-хоп и рэп"),
            ("Инди", "Независимая музыка"),
            ("Фолк", "Народная и фолк музыка"),
        ]
        
        categories = []
        for name, description in categories_data:
            if not PlaylistCategory.objects.filter(name=name).exists():
                categories.append(PlaylistCategory(name=name, description=description))
        
        if categories:
            PlaylistCategory.objects.bulk_create(categories)
            self.stdout.write(f'Создано {len(categories)} категорий плейлистов')
        
        return PlaylistCategory.objects.all()
    
    def add_tracks_to_playlists(self, playlists):
        from apps.playlists.models import PlaylistTrack
        from apps.music.models import Track
        
        tracks = list(Track.objects.all())
        if not tracks:
            self.stdout.write('Нет треков для добавления в плейлисты')
            return
        
        self.stdout.write(f'Добавляем треки в {len(playlists)} плейлистов')
        
        playlist_tracks = []
        
        for playlist in playlists:
            tracks_count = random.randint(5, min(50, len(tracks)))
            selected_tracks = random.sample(tracks, tracks_count)
            
            for track in selected_tracks:
                playlist_tracks.append(
                    PlaylistTrack(
                        playlist=playlist,
                        track=track
                    )
                )
        
        PlaylistTrack.objects.bulk_create(playlist_tracks)
        self.stdout.write(f'Добавлено {len(playlist_tracks)} треков в плейлисты')
    
    def create_playlist_follows(self, playlists):
        from apps.playlists.models import PlaylistFollow
        from apps.users.models import CustomUser
        
        users = list(CustomUser.objects.all())
        public_playlists = [p for p in playlists if p.is_public]
        
        if not public_playlists:
            self.stdout.write('Нет публичных плейлистов для подписок')
            return
        
        self.stdout.write('Создем подписки на плейлисты')
        
        follows = []
        created_pairs = set()
        
        for user in users:
            follow_count = random.randint(0, min(15, len(public_playlists)))
            
            available_playlists = [p for p in public_playlists if p.owner != user]
            if not available_playlists:
                continue
            
            follow_count = min(follow_count, len(available_playlists))
            selected_playlists = random.sample(available_playlists, follow_count)
            
            for playlist in selected_playlists:
                pair = (user.id, playlist.id)
                if pair not in created_pairs:
                    created_pairs.add(pair)
                    follows.append(
                        PlaylistFollow(
                            user=user,
                            playlist=playlist
                        )
                    )
        
        PlaylistFollow.objects.bulk_create(follows)
        self.stdout.write(f'Создано {len(follows)} подписок на плейлисты')
    
    def create_favorite_tracks(self):
        from apps.playlists.models import FavoriteTrack
        from apps.users.models import CustomUser
        from apps.music.models import Track
        
        users = list(CustomUser.objects.all())
        tracks = list(Track.objects.all())
        
        if not tracks:
            self.stdout.write('Нет треков для избранного')
            return
        
        self.stdout.write('Создем избранные треки')
        
        favorites = []
        created_pairs = set()
        
        for user in users:
            favorites_count = random.randint(0, min(30, len(tracks)))
            selected_tracks = random.sample(tracks, favorites_count)
            
            for track in selected_tracks:
                pair = (user.id, track.id)
                if pair not in created_pairs:
                    created_pairs.add(pair)
                    favorites.append(
                        FavoriteTrack(
                            user=user,
                            track=track,
                            volume_level=round(random.uniform(0.5, 1.5), 2)
                        )
                    )
        
        FavoriteTrack.objects.bulk_create(favorites)
        self.stdout.write(f'Создано {len(favorites)} избранных треков')
    
    def create_recent_plays(self):
        from apps.playlists.models import RecentlyPlayed
        from apps.users.models import CustomUser
        from apps.music.models import Track
        from django.utils import timezone
        from datetime import timedelta
        
        users = list(CustomUser.objects.all())
        tracks = list(Track.objects.all())
        
        if not tracks:
            self.stdout.write('Нет треков для истории прослушиваний')
            return
        
        self.stdout.write('Создаю историю прослушиваний...')
        
        recent_plays = []
        
        for user in users:
            plays_count = random.randint(10, min(100, len(tracks) * 3))
            
            for _ in range(plays_count):
                track = random.choice(tracks)
                
                days_ago = random.randint(0, 30)
                hours_ago = random.randint(0, 23)
                minutes_ago = random.randint(0, 59)
                
                played_at = timezone.now() - timedelta(
                    days=days_ago, 
                    hours=hours_ago, 
                    minutes=minutes_ago
                )
                
                recent_plays.append(
                    RecentlyPlayed(
                        user=user,
                        track=track,
                        played_at=played_at
                    )
                )
        
        batch_size = 1000
        for i in range(0, len(recent_plays), batch_size):
            batch = recent_plays[i:i + batch_size]
            RecentlyPlayed.objects.bulk_create(batch)
            
            if (i + batch_size) % 5000 == 0:
                self.stdout.write(f'  Создано {i + batch_size}/{len(recent_plays)} записей истории')
        
        self.stdout.write(f'Создано {len(recent_plays)} записей истории прослушиваний')