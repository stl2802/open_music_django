from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import random
from apps.users.models import CustomUser
from apps.music.models import Track
from apps.analytics.models import UserAnalytics, DailyStats, PlaybackSession, TrackAnalytics


class Command(BaseCommand):
    help = 'Заполнить базу фейковыми данными аналитики'

    def handle(self, *args, **kwargs):
        self.stdout.write('Создание фейковых данных аналитики...')

        users = list(CustomUser.objects.all()[:20])
        tracks = list(Track.objects.all()[:50])

        if not users or not tracks:
            self.stdout.write(self.style.ERROR('Нет пользователей или треков в базе'))
            return

        # UserAnalytics
        for user in users:
            UserAnalytics.objects.update_or_create(
                user=user,
                defaults={
                    'total_listening_time': timedelta(seconds=random.randint(3600, 360000)),
                    'favorite_genres': {random.choice(['Rock', 'Pop', 'Jazz', 'Electronic', 'Hip-Hop']): random.randint(20, 60)},
                    'listening_patterns': {'peak_hour': random.randint(0, 23), 'active_days': random.randint(1, 7)},
                    'tracks_discovered': random.randint(10, 500),
                    'playlists_created': random.randint(0, 20)
                }
            )

        # DailyStats (last 30 days)
        for i in range(30):
            date = timezone.now().date() - timedelta(days=i)
            DailyStats.objects.update_or_create(
                date=date,
                defaults={
                    'total_plays': random.randint(100, 2000),
                    'unique_users': random.randint(50, 500),
                    'new_registrations': random.randint(0, 50),
                    'new_tracks_uploaded': random.randint(0, 30),
                    'total_listening_time': timedelta(seconds=random.randint(36000, 360000))
                }
            )

        # PlaybackSession
        for _ in range(100):
            user = random.choice(users)
            track = random.choice(tracks)
            started = timezone.now() - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
            duration = timedelta(seconds=random.randint(30, 300))
            PlaybackSession.objects.create(
                user=user,
                track=track,
                started_at=started,
                ended_at=started + duration,
                duration_listened=duration,
                completed=random.choice([True, False]),
                source=random.choice(['web', 'mobile', 'desktop']),
                final_volume=random.uniform(0.5, 1.0)
            )

        # TrackAnalytics
        for track in tracks:
            TrackAnalytics.objects.update_or_create(
                track=track,
                defaults={
                    'total_plays': random.randint(10, 1000),
                    'unique_listeners': random.randint(5, 500),
                    'completion_rate': round(random.uniform(0.5, 1.0), 2),
                    'skip_rate': round(random.uniform(0.0, 0.3), 2),
                    'avg_listening_position': round(random.uniform(0.6, 1.0), 2)
                }
            )

        self.stdout.write(self.style.SUCCESS('Фейковые данные успешно созданы'))
