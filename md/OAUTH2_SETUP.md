# OAuth2 Setup Guide для Open Musik

## Установка

```bash
pip install social-auth-app-django==5.4.2
python manage.py migrate
```

## 1. Яндекс OAuth2 да ну нафиг покачто там нужно фотку паспорта

### Регистрация приложения:
1. Перейти: https://oauth.yandex.ru/
2. Создать новое приложение
3. Указать Callback URL: `http://localhost:8000/oauth/complete/yandex-oauth2/`
4. Получить Client ID и Client Secret

### Настройка в settings.py:
```python
SOCIAL_AUTH_YANDEX_OAUTH2_KEY = 'ваш_client_id'
SOCIAL_AUTH_YANDEX_OAUTH2_SECRET = 'ваш_client_secret'
```

### URL для авторизации:
```
http://localhost:8000/oauth/login/yandex-oauth2/
```

---

## 2. Spotify OAuth2

### Регистрация приложения:
1. Перейти: https://developer.spotify.com/dashboard
2. Создать новое приложение
3. Добавить Redirect URI: `http://localhost:8000/oauth/complete/spotify/`
4. Получить Client ID и Client Secret

### Настройка в settings.py:
```python
SOCIAL_AUTH_SPOTIFY_KEY = 'ваш_client_id'
SOCIAL_AUTH_SPOTIFY_SECRET = 'ваш_client_secret'
SOCIAL_AUTH_SPOTIFY_SCOPE = ['user-read-email', 'user-library-read', 'playlist-read-private']
```

### URL для авторизации:
```
http://localhost:8000/oauth/login/spotify/
```

---

## 3. Google OAuth2 есть

### Регистрация приложения:
1. Перейти: https://console.cloud.google.com/
2. Создать новый проект
3. API & Services → Credentials → Create Credentials → OAuth 2.0 Client ID
4. Authorized redirect URIs: `http://localhost:8000/oauth/complete/google-oauth2/`
5. Получить Client ID и Client Secret

### Настройка в settings.py:
```python
SOCIAL_AUTH_GOOGLE_OAUTH2_KEY = 'ваш_client_id.apps.googleusercontent.com'
SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET = 'ваш_client_secret'
```

### URL для авторизации:
```
http://localhost:8000/oauth/login/google-oauth2/
```

---

## 4. ВКонтакте OAuth2 мозг выносит просит регнуть ип

### Регистрация приложения:
1. Перейти: https://vk.com/apps?act=manage
2. Создать приложение → Standalone-приложение
3. Настройки → Redirect URI: `http://localhost:8000/oauth/complete/vk-oauth2/`
4. Получить Application ID и Secure key

### Настройка в settings.py:
```python
SOCIAL_AUTH_VK_OAUTH2_KEY = 'ваш_app_id'
SOCIAL_AUTH_VK_OAUTH2_SECRET = 'ваш_secure_key'
SOCIAL_AUTH_VK_OAUTH2_SCOPE = ['email']
```

### URL для авторизации:
```
http://localhost:8000/oauth/login/vk-oauth2/
```

---

## Использование в продакшене

### Обновить Callback URLs на продакшн домен:
- Яндекс: `https://yourdomain.com/oauth/complete/yandex-oauth2/`
- Spotify: `https://yourdomain.com/oauth/complete/spotify/`
- Google: `https://yourdomain.com/oauth/complete/google-oauth2/`
- VK: `https://yourdomain.com/oauth/complete/vk-oauth2/`

### Переместить ключи в переменные окружения (.env):
```bash
YANDEX_OAUTH2_KEY=xxx
YANDEX_OAUTH2_SECRET=xxx
SPOTIFY_KEY=xxx
SPOTIFY_SECRET=xxx
GOOGLE_OAUTH2_KEY=xxx
GOOGLE_OAUTH2_SECRET=xxx
VK_OAUTH2_KEY=xxx
VK_OAUTH2_SECRET=xxx
```

### Обновить settings.py:
```python
import os
from dotenv import load_dotenv

load_dotenv()

SOCIAL_AUTH_YANDEX_OAUTH2_KEY = os.getenv('YANDEX_OAUTH2_KEY')
SOCIAL_AUTH_YANDEX_OAUTH2_SECRET = os.getenv('YANDEX_OAUTH2_SECRET')
# ... и так далее для остальных
```

---

## Процесс авторизации

1. Пользователь переходит на `/oauth/login/<provider>/`
2. Редирект на сайт провайдера для авторизации
3. После успешной авторизации редирект на `/oauth/complete/<provider>/`
4. Автоматическое создание пользователя или логин существующего
5. Редирект на `/api/auth/success/` с JWT токенами

## API Endpoints

- **Авторизация через Яндекс**: `GET /oauth/login/yandex-oauth2/`
- **Авторизация через Spotify**: `GET /oauth/login/spotify/`
- **Авторизация через Google**: `GET /oauth/login/google-oauth2/`
- **Авторизация через VK**: `GET /oauth/login/vk-oauth2/`
- **Успешная авторизация**: `GET /api/auth/success/` (возвращает JWT токены)
- **Ошибка авторизации**: `GET /api/auth/error/`

## Получение информации о пользователе

После авторизации используйте JWT токен для доступа к API:

```bash
curl -H "Authorization: Bearer <access_token>" http://localhost:8000/api/users/me/
```

## Проверка связанных социальных аккаунтов

```python
user = User.objects.get(username='example')
social_accounts = user.social_accounts.all()
for account in social_accounts:
    print(f"{account.provider}: {account.provider_user_id}")
```
