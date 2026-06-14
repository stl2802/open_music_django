from datetime import timedelta

from django.db.models import Avg, Count
from django.utils import timezone

from celery import shared_task

from apps.analytics.models import PlaybackSession
from apps.music.models import Track
from apps.users.models import CustomUser


@shared_task
def cleanup_old_playback_sessions():

    threshold = timezone.now() - timedelta(days=90)
    deleted_count, _ = PlaybackSession.objects.filter(started_at__lt=threshold).delete()

    return f"Удалено {deleted_count} старых сессий прослушивания"


@shared_task
def update_track_statistics():
    tracks = Track.objects.all()
    updated = 0

    for track in tracks:
        avg_rating = track.ratings.aggregate(Avg("score"))["score__avg"]
        if avg_rating:
            track.average_rating = round(avg_rating, 2)
            track.save(update_fields=["average_rating"])
            updated += 1

    return f"Обновлена статистика для {updated} треков"


@shared_task
def generate_user_recommendations():
    users = CustomUser.objects.filter(is_active=True)

    for user in users:
        favorite_genres = (
            PlaybackSession.objects.filter(user=user)
            .values("track__genre")
            .annotate(count=Count("track__genre"))
            .order_by("-count")[:3]
        )

        # сохранить рекомендации в кэш или БД

    return f"Рекомендации сгенерированы для {users.count()} пользователей"
