from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
import random
from datetime import timedelta
from django.utils import timezone


class Command(BaseCommand):
    help = 'Заполняет базу данных музыкальными данными (жанры, альбомы, треки)'
    
    def __init__(self):
        super().__init__()
        self.fake = Faker('ru_RU')
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--genres',
            type=int,
            default=20,
            help='Количество жанров для создания'
        )
        parser.add_argument(
            '--albums',
            type=int,
            default=50,
            help='Количество альбомов для создания'
        )
        parser.add_argument(
            '--tracks',
            type=int,
            default=200,
            help='Количество треков для создания'
        )
        parser.add_argument(
            '--interactions',
            action='store_true',
            help='Создать взаимодействия (лайки, дизлайки, комментарии, прослушивания)'
        )
        parser.add_argument(
            '--files',
            action='store_true',
            help='Создать файлы треков'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Создать всё (жанры, альбомы, треки, взаимодействия, файлы)'
        )
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Очистить существующие музыкальные данные перед заполнением'
        )
    
    def handle(self, *args, **options):
        if options['flush']:
            self.flush_data()
        
        try:
            with transaction.atomic():
                if not self.check_dependencies():
                    return
                
                genres = self.create_genres(options['genres'])
                albums = self.create_albums(options['albums'], genres)
                tracks = self.create_tracks(options['tracks'], albums, genres)
                
                if options['all'] or options['files']:
                    self.create_track_files(tracks)
                
                if options['all'] or options['interactions']:
                    self.create_interactions(tracks)
                
            self.stdout.write(
                self.style.SUCCESS(
                    f'Успешно создано: {len(genres)} жанров, {len(albums)} альбомов, {len(tracks)} треков'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Ошибка: {str(e)}')
            )
            raise
    
    def check_dependencies(self):
        from apps.users.models import CustomUser
        
        users_count = CustomUser.objects.count()
        
        if users_count == 0:
            self.stdout.write(
                self.style.ERROR('Нет пользователей! Сначала запустите: python manage.py seed_users')
            )
            return False
        
        self.stdout.write(f'Найдено: {users_count} пользователей')
        return True
    
    def flush_data(self):
        from apps.music.models import (
            Genre, Album, Track, TrackFile, 
            TrackLike, TrackDislike, TrackComment
        )
        
        self.stdout.write('Очищаем существующие музыкальные данные')
        
        TrackComment.objects.all().delete()
        TrackDislike.objects.all().delete()
        TrackLike.objects.all().delete()
        TrackFile.objects.all().delete()
        Track.objects.all().delete()
        Album.objects.all().delete()
        Genre.objects.all().delete()
        
        self.stdout.write('Музыкальные данные очищены')
    
    def create_genres(self, count):
        from apps.music.models import Genre
        
        self.stdout.write(f'Создаем {count} жанров...')
        
        base_genres = [
            ('Рок', 'Рок музыка во всех её проявлениях', 'rock'),
            ('Поп', 'Популярная музыка', 'pop'),
            ('Джаз', 'Джазовые композиции', 'jazz'),
            ('Блюз', 'Блюзовая музыка', 'blues'),
            ('Классическая', 'Классическая музыка', 'classical'),
            ('Электронная', 'Электронная музыка', 'electronic'),
            ('Хип-хоп', 'Хип-хоп и рэп', 'hip-hop'),
            ('Регги', 'Регги музыка', 'reggae'),
            ('Кантри', 'Кантри музыка', 'country'),
            ('Фолк', 'Народная музыка', 'folk'),
            ('Метал', 'Металлическая музыка', 'metal'),
            ('Панк', 'Панк рок', 'punk'),
            ('Инди', 'Независимая музыка', 'indie'),
            ('Альтернатива', 'Альтернативная музыка', 'alternative'),
            ('Фанк', 'Фанк музыка', 'funk'),
            ('Соул', 'Соул музыка', 'soul'),
            ('R&B', 'Ритм и блюз', 'rnb'),
            ('Диско', 'Диско музыка', 'disco'),
            ('Техно', 'Техно музыка', 'techno'),
            ('Хаус', 'Хаус музыка', 'house'),
        ]
        
        genres = []
        used_names = set()
        
        for i, (name, description, slug) in enumerate(base_genres[:count]):
            if name not in used_names:
                used_names.add(name)
                genres.append(Genre(
                    name=name,
                    description=description,
                    slug=slug
                ))

        while len(genres) < count:
            name = f"{self.fake.word().title()} {random.choice(['Rock', 'Pop', 'Jazz', 'Music'])}"
            if name not in used_names:
                used_names.add(name)
                slug = name.lower().replace(' ', '-')
                genres.append(Genre(
                    name=name,
                    description=self.fake.paragraph(),
                    slug=slug
                ))
        
        created_genres = Genre.objects.bulk_create(genres)
        
        self.create_subgenres(created_genres)
        
        self.stdout.write(f'Создано {len(created_genres)} жанров')
        return Genre.objects.all()
    
    def create_subgenres(self, parent_genres):
        from apps.music.models import Genre
        
        subgenres_data = {
            'Рок': ['Хард-рок', 'Софт-рок', 'Прогрессивный рок'],
            'Электронная': ['Транс', 'Дабстеп', 'Эмбиент'],
            'Джаз': ['Свинг', 'Бибоп', 'Фьюжн'],
            'Метал': ['Хеви-метал', 'Дэт-метал', 'Блэк-метал'],
        }
        
        subgenres = []
        for parent in parent_genres:
            if parent.name in subgenres_data:
                for subgenre_name in subgenres_data[parent.name]:
                    subgenres.append(Genre(
                        name=subgenre_name,
                        description=f'Поджанр {parent.name.lower()}',
                        slug=subgenre_name.lower().replace('-', '').replace(' ', '-'),
                        parent=parent
                    ))
        
        if subgenres:
            Genre.objects.bulk_create(subgenres)
            self.stdout.write(f'Создано {len(subgenres)} поджанров')
    
    def create_albums(self, count, genres):
        from apps.music.models import Album
        from apps.users.models import CustomUser, Band
        
        self.stdout.write(f'Создаю {count} альбомов...')
        
        artists = list(CustomUser.objects.filter(is_artist=True))
        bands = list(Band.objects.all())
        
        if not artists and not bands:
            self.stdout.write('Нет артистов или групп для создания альбомов')
            return []
        
        albums = []
        album_names = set()

        album_templates = [
            "Greatest Hits", "The Best Of", "Live Concert", "Unplugged",
            "Acoustic Sessions", "Studio Album", "Compilation", "Anthology",
            "The Collection", "Essential", "Platinum Edition", "Deluxe Edition"
        ]
        
        for i in range(count):
            if i < len(album_templates):
                base_name = album_templates[i]
            else:
                base_name = f"{self.fake.word().title()} {random.choice(['Album', 'Collection', 'Sessions', 'Records'])}"
            
            name = base_name
            counter = 1
            while name in album_names:
                name = f"{base_name} {counter}"
                counter += 1
            album_names.add(name)

            if artists and bands:
                if random.choice([True, False]):
                    artist = random.choice(artists)
                    group = None
                else:
                    artist = None
                    group = random.choice(bands)
            elif artists:
                artist = random.choice(artists)
                group = None
            else:
                artist = None
                group = random.choice(bands)
            
            album = Album(
                title=name,
                artist=artist,
                group=group,
                genre=random.choice(genres) if genres else None,
                release_date=self.fake.date_between(start_date='-20y', end_date='today'),
            )
            
            if self.fake.boolean(chance_of_getting_true=60):
                album.cover = f'album_covers/fake_cover_{random.randint(1, 10)}.jpg'
            
            albums.append(album)

            if (i + 1) % 10 == 0:
                self.stdout.write(f'  Подготовлено {i + 1}/{count} альбомов')

        created_albums = Album.objects.bulk_create(albums)
        self.stdout.write(f'Создано {len(created_albums)} альбомов')
        
        return Album.objects.all().order_by('-id')[:count]
    
    def create_tracks(self, count, albums, genres):
        from apps.music.models import Track
        from apps.users.models import CustomUser, Band
        
        self.stdout.write(f'Создаем {count} треков')
        
        artists = list(CustomUser.objects.filter(is_artist=True))
        bands = list(Band.objects.all())
        albums_list = list(albums)
        
        tracks = []
        track_names = set()
        
        track_templates = [
            "Intro", "Outro", "Interlude", "Main Theme", "Variation",
            "Prelude", "Finale", "Overture", "Coda", "Bridge"
        ]
        
        statuses = ['draft', 'published', 'archived']
        
        for i in range(count):
            if i < len(track_templates):
                base_name = track_templates[i]
            else:
                base_name = f"{self.fake.word().title()} {random.choice(['Song', 'Track', 'Melody', 'Tune', 'Beat'])}"

            name = base_name
            counter = 1
            while name in track_names:
                name = f"{base_name} {counter}"
                counter += 1
            track_names.add(name)
            
            if artists and bands:
                if random.choice([True, False]):
                    artist = random.choice(artists)
                    group = None
                else:
                    artist = None
                    group = random.choice(bands)
            elif artists:
                artist = random.choice(artists)
                group = None
            elif bands:
                artist = None
                group = random.choice(bands)
            else:
                artist = None
                group = None
            
            track = Track(
                title=name,
                artist=artist,
                group=group,
                album=random.choice(albums_list) if albums_list and self.fake.boolean(chance_of_getting_true=70) else None,
                genre=random.choice(genres) if genres else None,
                duration=timedelta(
                    minutes=random.randint(1, 8),
                    seconds=random.randint(0, 59)
                ),
                bitrate=random.choice([128, 192, 256, 320]),
                file_size=random.randint(3000000, 15000000),
                file_type=random.choice(['mp3', 'flac', 'wav', 'm4a']),
                status=random.choices(statuses, weights=[20, 70, 10])[0], 
                release_date=self.fake.date_between(start_date='-10y', end_date='today'),
                is_explicit=self.fake.boolean(chance_of_getting_true=15)
            )
            
            tracks.append(track)
            
            if (i + 1) % 25 == 0:
                self.stdout.write(f' Подготовлено {i + 1}/{count} треков')
        
        created_tracks = Track.objects.bulk_create(tracks)
        self.stdout.write(f'Создано {len(created_tracks)} треков')
        
        return Track.objects.all().order_by('-id')[:count]
    
    def create_track_files(self, tracks):
        from apps.music.models import TrackFile
        
        self.stdout.write('Создаю файлы треков...')
        
        track_files = []
        qualities = ['128', '320', 'flac', 'wav']
        formats = ['mp3', 'flac', 'wav', 'm4a']
        
        for track in tracks:
            files_count = random.randint(1, 3)
            used_combinations = set()
            
            for _ in range(files_count):
                while True:
                    quality = random.choice(qualities)
                    format_type = random.choice(formats)
                    combination = (quality, format_type)
                    
                    if combination not in used_combinations:
                        used_combinations.add(combination)
                        break
                
                if quality == 'flac':
                    file_size = random.randint(25000000, 60000000)
                elif quality == 'wav':
                    file_size = random.randint(40000000, 80000000)
                elif quality == '320':
                    file_size = random.randint(8000000, 15000000)
                else:  # 128
                    file_size = random.randint(3000000, 8000000)
                
                track_file = TrackFile(
                    track=track,
                    audio_file=f'tracks/{track.id}_{quality}_{format_type}.{format_type}',
                    quality=quality,
                    format=format_type,
                    file_size=file_size,
                    bitrate=int(quality) if quality.isdigit() else None,
                    is_primary=(len(used_combinations) == 1) 
                )
                
                track_files.append(track_file)
        
        batch_size = 1000
        for i in range(0, len(track_files), batch_size):
            batch = track_files[i:i + batch_size]
            TrackFile.objects.bulk_create(batch)
            
            if (i + batch_size) % 5000 == 0:
                self.stdout.write(f'Создано {i + batch_size}/{len(track_files)} файлов')
        
        self.stdout.write(f'Создано {len(track_files)} файлов треков')
    
    def create_interactions(self, tracks):
        self.create_playback_sessions(tracks)
        self.create_track_likes(tracks)
        self.create_track_dislikes(tracks)
        self.create_track_comments(tracks)
    
    def create_playback_sessions(self, tracks):
        from apps.analytics.models import PlaybackSession
        from apps.users.models import CustomUser
        from datetime import timedelta
        
        users = list(CustomUser.objects.all())
        if not users:
            return
        
        self.stdout.write('Создаем сессии прослушивания')
        
        sessions = []
        
        for track in tracks:
            plays_count = random.randint(0, 100)
            
            for _ in range(plays_count):
                user = random.choice(users)
                duration_seconds = random.randint(30, int(track.duration.total_seconds()) if track.duration else 180)
                
                session = PlaybackSession(
                    track=track,
                    user=user,
                    started_at=self.fake.date_time_between(start_date='-1y', end_date='now', tzinfo=timezone.get_current_timezone()),
                    duration_listened=timedelta(seconds=duration_seconds),
                    completed=self.fake.boolean(chance_of_getting_true=60),
                    source=random.choice(['web', 'mobile', 'desktop'])
                )
                sessions.append(session)
        
        batch_size = 2000
        for i in range(0, len(sessions), batch_size):
            batch = sessions[i:i + batch_size]
            PlaybackSession.objects.bulk_create(batch)
            
            if (i + batch_size) % 10000 == 0:
                self.stdout.write(f'Создано {i + batch_size}/{len(sessions)} сессий')
        
        self.stdout.write(f'Создано {len(sessions)} сессий прослушивания')
    
    def create_track_likes(self, tracks):
        from apps.music.models import TrackLike
        from apps.users.models import CustomUser
        
        users = list(CustomUser.objects.all())
        tracks_list = list(tracks)
        if not users:
            return
        
        self.stdout.write('Создаю лайки треков')
        
        likes = []
        created_pairs = set()
        
        for user in users:
            likes_count = random.randint(0, min(50, len(tracks_list)))
            selected_tracks = random.sample(tracks_list, likes_count)
            
            for track in selected_tracks:
                pair = (user.id, track.id)
                if pair not in created_pairs:
                    created_pairs.add(pair)
                    likes.append(TrackLike(
                        track=track,
                        user=user,
                        liked_at=self.fake.date_time_between(start_date='-1y', end_date='now', tzinfo=timezone.get_current_timezone())
                    ))
        
        TrackLike.objects.bulk_create(likes)
        self.stdout.write(f'Создано {len(likes)} лайков')
    
    def create_track_dislikes(self, tracks):
        from apps.music.models import TrackDislike
        from apps.users.models import CustomUser
        
        users = list(CustomUser.objects.all())
        tracks_list = list(tracks)
        if not users:
            return
        
        self.stdout.write('Создаю дизлайки треков...')
        
        dislikes = []
        created_pairs = set()
        
        for user in users:
            dislikes_count = random.randint(0, min(10, len(tracks_list)))
            selected_tracks = random.sample(tracks_list, dislikes_count)
            
            for track in selected_tracks:
                pair = (user.id, track.id)
                if pair not in created_pairs:
                    created_pairs.add(pair)
                    dislikes.append(TrackDislike(
                        track=track,
                        user=user,
                        disliked_at=self.fake.date_time_between(start_date='-1y', end_date='now', tzinfo=timezone.get_current_timezone())
                    ))
        
        TrackDislike.objects.bulk_create(dislikes)
        self.stdout.write(f'Создано {len(dislikes)} дизлайков')
    
    def create_track_comments(self, tracks):
        from apps.music.models import TrackComment
        from apps.users.models import CustomUser
        
        users = list(CustomUser.objects.all())
        tracks_list = list(tracks)
        if not users:
            return
        
        self.stdout.write('Создаю комментарии к трекам...')
        
        track_comments = []
        for _ in range(random.randint(100, 500)):
            track = random.choice(tracks_list)
            user = random.choice(users)
            
            track_comments.append(TrackComment(
                track=track,
                user=user,
                content=self.fake.paragraph(),
                pinned=self.fake.boolean(chance_of_getting_true=5)
            ))
        
        TrackComment.objects.bulk_create(track_comments)
        self.stdout.write(f'Создано {len(track_comments)} комментариев к трекам')