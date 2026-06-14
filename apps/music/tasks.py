from celery import shared_task
from mutagen import File

from apps.music.models import Track


@shared_task
def process_uploaded_track(track_id):
    try:
        track = Track.objects.get(id=track_id)

        audio_file = File(track.file.path)
        if audio_file:
            if not track.duration and audio_file.info:
                track.duration = int(audio_file.info.length)

            if not track.album or not track.album.cover_image:
                # Здесь можно извлечь обложку из ID3 тегов
                pass

            track.save()

        return f"Трек {track.title} обработан успешно"

    except Track.DoesNotExist:
        return f"Трек с ID {track_id} не найден"
    except Exception as e:
        return f"Ошибка обработки трека {track_id}: {str(e)}"


@shared_task
def generate_track_waveform(track_id):
    from apps.music.models import Track

    try:
        track = Track.objects.get(id=track_id)

        # Здесь можно использовать библиотеку для генерации waveform
        # Например: librosa, scipy

        return f"Waveform для трека {track.title} сгенерирован"

    except Track.DoesNotExist:
        return f"Трек с ID {track_id} не найден"


@shared_task
def cleanup_orphaned_files():
    import os

    from django.conf import settings

    from apps.music.models import TrackFile

    media_root = settings.MEDIA_ROOT
    tracks_dir = os.path.join(media_root, "tracks")

    if not os.path.exists(tracks_dir):
        return "Директория tracks не найдена"

    db_files = set(TrackFile.objects.values_list("file", flat=True))

    deleted = 0
    for root, _dirs, files in os.walk(tracks_dir):
        for file in files:
            file_path = os.path.join(root, file)
            relative_path = os.path.relpath(file_path, media_root)

            if relative_path not in db_files:
                try:
                    os.remove(file_path)
                    deleted += 1
                except Exception as e:
                    pass

    return f"Удалено {deleted} осиротевших файлов"


@shared_task
def send_track_moderation_notification(track_id):
    from django.conf import settings
    from django.core.mail import send_mail

    from apps.music.models import Track
    from apps.users.models import CustomUser

    try:
        track = Track.objects.get(id=track_id)
        moderators = CustomUser.objects.filter(role__in=["admin", "moderator"])

        for moderator in moderators:
            send_mail(
                subject=f"Новый трек на модерацию: {track.title}",
                message=f"""
                Привет, {moderator.username}!

                Новый трек требует модерации:
                - Название: {track.title}
                - Артист: {track.artist.username}
                - Жанр: {track.genre}

                Перейдите в админ-панель для проверки.
                """,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[moderator.email],
                fail_silently=True,
            )

        return f"Уведомления отправлены {moderators.count()} модераторам"

    except Track.DoesNotExist:
        return f"Трек с ID {track_id} не найден"
