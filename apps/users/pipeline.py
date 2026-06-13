from django.core.files.base import ContentFile

import requests

from .models import UserProfile


def create_user_profile(backend, user, response, *args, **kwargs):
    if user and not hasattr(user, "profile"):
        UserProfile.objects.get_or_create(
            user=user,
            defaults={
                "bio": f"Пользователь авторизовался через {backend.name}",
            },
        )

    if user and hasattr(user, "profile"):
        profile = user.profile
        avatar_url = None

        if backend.name == "yandex-oauth2" and "default_avatar_id" in response:
            avatar_url = f"https://avatars.yandex.net/get-yapic/{response['default_avatar_id']}/islands-200"

        elif backend.name == "spotify" and "images" in response and response["images"]:
            avatar_url = response["images"][0]["url"]

        elif backend.name == "google-oauth2" and "picture" in response:
            avatar_url = response["picture"]

        elif backend.name == "vk-oauth2" and "photo_200" in response:
            avatar_url = response["photo_200"]

        if avatar_url and not user.avatar:
            try:
                response_img = requests.get(avatar_url, timeout=5)
                if response_img.status_code == 200:
                    img_name = f"{user.username}_{backend.name}_avatar.jpg"
                    user.avatar.save(img_name, ContentFile(response_img.content), save=True)
            except Exception as e:
                print(f"Ошибка загрузки аватара: {e}")

        profile.save()

    return {"user": user}
