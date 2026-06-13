"""
Email утилиты для отправки уведомлений
"""

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, send_mail
from django.template.loader import render_to_string


def send_welcome_email(user):
    """Отправка приветственного письма после регистрации"""
    subject = f"Добро пожаловать в Open Music, {user.username}!"
    message = f"""
    Привет, {user.username}!

    Спасибо за регистрацию в Open Music.

    Теперь вы можете:
    - Загружать свою музыку
    - Создавать плейлисты
    - Слушать треки других артистов
    - Комментировать и оценивать музыку

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_password_reset_email(user, reset_link):
    """Отправка письма для сброса пароля"""
    subject = "Сброс пароля - Open Music"
    message = f"""
    Привет, {user.username}!

    Вы запросили сброс пароля для вашего аккаунта.

    Перейдите по ссылке для сброса пароля:
    {reset_link}

    Если это были не вы, просто проигнорируйте это письмо.

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_new_comment_notification(track_owner, comment, track):
    """Уведомление о новом комментарии к треку"""
    subject = f"Новый комментарий к треку '{track.title}'"
    message = f"""
    Привет, {track_owner.username}!

    Пользователь {comment.user.username} оставил комментарий к вашему треку "{track.title}":

    "{comment.text}"

    Перейдите на сайт, чтобы ответить.

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[track_owner.email],
        fail_silently=False,
    )


def send_new_rating_notification(track_owner, rating, track):
    """Уведомление о новой оценке трека"""
    subject = f"Новая оценка трека '{track.title}'"
    message = f"""
    Привет, {track_owner.username}!

    Пользователь {rating.user.username} оценил ваш трек "{track.title}" на {rating.score}/5.

    Средняя оценка трека: {track.average_rating}

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[track_owner.email],
        fail_silently=False,
    )


def send_track_approved_notification(artist, track):
    """Уведомление об одобрении трека модератором"""
    subject = f"Ваш трек '{track.title}' одобрен!"
    message = f"""
    Привет, {artist.username}!

    Ваш трек "{track.title}" был одобрен модератором и теперь доступен всем пользователям!

    Статистика трека:
    - Прослушиваний: {track.play_count}
    - Оценка: {track.average_rating}/5

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[artist.email],
        fail_silently=False,
    )


def send_html_email(subject, to_email, template_name, context):
    """Отправка HTML письма с шаблоном"""
    html_content = render_to_string(template_name, context)
    text_content = "Пожалуйста, просмотрите это письмо в HTML формате."

    msg = EmailMultiAlternatives(
        subject=subject, body=text_content, from_email=settings.DEFAULT_FROM_EMAIL, to=[to_email]
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()


def send_playlist_follow_notification(owner, follower, playlist):
    """Уведомление о новой подписке на плейлист"""
    subject = f"Новый подписчик на ваш плейлист '{playlist.title}'"
    message = f"""
    Привет, {owner.username}!

    Пользователь {follower.username} подписался на ваш плейлист "{playlist.title}".

    Количество подписчиков: {playlist.followers.count()}

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[owner.email],
        fail_silently=True,
    )


def send_band_deleted_notification(member, band):
    """Уведомление об удалении группы"""
    subject = f"Группа '{band.name}' была удалена"
    message = f"""
    Привет, {member.username}!

    Группа "{band.name}", участником которой вы являлись, была удалена владельцем.

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[member.email],
        fail_silently=True,
    )


def send_band_leave_notification(owner, member, band):
    """Уведомление владельцу о выходе участника из группы"""
    subject = f"Участник покинул группу '{band.name}'"
    message = f"""
    Привет, {owner.username}!

    Пользователь {member.username} покинул вашу группу "{band.name}".

    Текущее количество участников: {band.members.count()}

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[owner.email],
        fail_silently=True,
    )


def send_band_kicked_notification(member, band):
    """Уведомление об исключении из группы"""
    subject = f"Вы были исключены из группы '{band.name}'"
    message = f"""
    Привет, {member.username}!

    Вы были исключены из группы "{band.name}" владельцем {band.owner.username}.

    С уважением,
    Команда Open Music
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[member.email],
        fail_silently=True,
    )
