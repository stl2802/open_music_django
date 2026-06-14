from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from celery import shared_task

from apps.users.models import UserProfile


@shared_task
def send_email_async(subject, message, recipient_list):
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            fail_silently=False,
        )
        return f"Email отправлен {len(recipient_list)} получателям"
    except Exception as e:
        return f"Ошибка отправки email: {str(e)}"


@shared_task
def send_birthday_greetings():
    today = timezone.now().date()

    birthday_users = UserProfile.objects.filter(
        birth_date__month=today.month, birth_date__day=today.day
    ).select_related("user")

    for profile in birthday_users:
        send_mail(
            subject="С Днем Рождения! 🎉",
            message=f"""
            Привет, {profile.user.username}!

            Команда Open Music поздравляет вас с Днем Рождения! 🎂🎉

            Желаем вам вдохновения, новых треков и много музыки!

            С наилучшими пожеланиями,
            Команда Open Music
            """,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[profile.user.email],
            fail_silently=True,
        )

    return f"Поздравления отправлены {birthday_users.count()} пользователям"
