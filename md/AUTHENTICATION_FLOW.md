# Как работает аутентификация в проекте

## 1. JWT + ModelBackend - Почему оба нужны?

### Сценарий 1: Обычная регистрация/логин (username + password)
```
Пользователь → POST /api/auth/login/ {username, password}
                ↓
         ModelBackend проверяет username/password в БД
                ↓
         Создается JWT токен (access + refresh)
                ↓
         Возвращается токен клиенту
```

### Сценарий 2: Запросы к API с JWT токеном
```
Клиент → GET /api/tracks/ 
         Header: Authorization: Bearer <jwt_token>
                ↓
         JWTAuthentication проверяет токен
                ↓
         Разрешает доступ к ресурсу
```

### Сценарий 3: OAuth2 авторизация
```
Пользователь → GET /oauth/login/spotify/
                ↓
         Редирект на Spotify
                ↓
         Spotify возвращает данные пользователя
                ↓
         YandexOAuth2/SpotifyOAuth2/etc проверяет данные
                ↓
         ModelBackend связывает OAuth с Django User
                ↓
         Создается JWT токен
                ↓
         Возвращается токен клиенту
```

## Итого: Все 3 backend'а работают вместе!

- **ModelBackend**: username/password логин
- **JWTAuthentication**: проверка токенов в запросах
- **OAuth2 Backends**: логин через соц. сети

---

## 2. Что такое Pipeline в OAuth2?

**Pipeline** = последовательность функций, обрабатывающих данные при OAuth2 входе

### Визуализация процесса:

```
[Пользователь кликает "Войти через Spotify"]
                ↓
         1. social_details()
            ├─ Получает: email, name, picture
            └─ Передает дальше →
                ↓
         2. social_uid()
            ├─ Получает: уникальный ID у Spotify
            └─ Передает дальше →
                ↓
         3. auth_allowed()
            ├─ Проверяет: можно ли авторизовать?
            └─ Передает дальше →
                ↓
         4. social_user()
            ├─ Ищет: есть ли уже юзер с этим Spotify ID?
            └─ Если НЕТ → передает дальше →
                ↓
         5. get_username()
            ├─ Генерирует: username (например: "spotify_user_12345")
            └─ Передает дальше →
                ↓
         6. create_user()
            ├─ Создает: нового пользователя в БД
            └─ Передает дальше →
                ↓
         7. create_user_profile() ← НАША ФУНКЦИЯ!
            ├─ Создает: UserProfile
            ├─ Скачивает: аватар из Spotify
            └─ Передает дальше →
                ↓
         8. associate_user()
            ├─ Связывает: Spotify account с Django User
            └─ Передает дальше →
                ↓
         9. load_extra_data()
            ├─ Сохраняет: дополнительные данные от Spotify
            └─ Передает дальше →
                ↓
         10. user_details()
            ├─ Обновляет: email, first_name, last_name
            └─ ГОТОВО!
                ↓
         [Пользователь залогинен]
```

### Каждая функция в pipeline:
- **Получает** данные от предыдущей
- **Обрабатывает** их
- **Возвращает** результат следующей

### Зачем нужна наша кастомная функция `create_user_profile()`?

По умолчанию social-auth создает только User, но не создает:
- ❌ UserProfile
- ❌ Аватар
- ❌ Bio

Наша функция:
- ✅ Создает UserProfile автоматически
- ✅ Скачивает аватар из соц. сети
- ✅ Заполняет bio

---

## 3. Пример реального процесса

### Пользователь входит через Spotify:

```python
# 1. Spotify возвращает данные
response = {
    'id': 'spotify_user_123',
    'email': 'user@example.com',
    'display_name': 'John Doe',
    'images': [
        {'url': 'https://i.scdn.co/image/ab6775700000ee85...'}
    ]
}

# 2. Pipeline обрабатывает:
# social_details → email="user@example.com", name="John Doe"
# social_uid → uid="spotify_user_123"
# social_user → НЕ НАЙДЕН
# get_username → username="john_doe" или "john_doe_1"
# create_user → создан User(username='john_doe', email='user@example.com')

# 3. Наша функция create_user_profile():
UserProfile.objects.create(
    user=user,
    bio="Пользователь авторизовался через spotify"
)
# Скачивает аватар с https://i.scdn.co/image/ab6775700000ee85...
# Сохраняет как user.avatar

# 4. associate_user → связывает Spotify ID с user
# 5. user_details → обновляет first_name="John", last_name="Doe"

# ИТОГО:
# ✅ User создан
# ✅ UserProfile создан
# ✅ Аватар скачан
# ✅ Spotify account привязан
```

---

## 4. Как добавить свою функцию в pipeline?

### Пример: Автоматически делать пользователя артистом если у него есть треки в Spotify

```python
# apps/users/pipeline.py

def check_spotify_artist(backend, user, response, *args, **kwargs):
    """
    Проверяет, есть ли у пользователя треки в Spotify
    Если есть - делает его артистом
    """
    if backend.name == 'spotify':
        # Получаем access token
        social = user.social_auth.get(provider='spotify')
        access_token = social.extra_data.get('access_token')
        
        # Проверяем треки через Spotify API
        import requests
        headers = {'Authorization': f'Bearer {access_token}'}
        tracks_response = requests.get(
            'https://api.spotify.com/v1/me/tracks',
            headers=headers
        )
        
        if tracks_response.status_code == 200:
            tracks = tracks_response.json().get('items', [])
            if len(tracks) > 10:  # Если больше 10 треков
                user.is_artist = True
                user.save()
    
    return {'user': user}
```

### Добавляем в settings.py:

```python
SOCIAL_AUTH_PIPELINE = (
    'social_core.pipeline.social_auth.social_details',
    'social_core.pipeline.social_auth.social_uid',
    'social_core.pipeline.social_auth.auth_allowed',
    'social_core.pipeline.social_auth.social_user',
    'social_core.pipeline.user.get_username',
    'social_core.pipeline.user.create_user',
    'apps.users.pipeline.create_user_profile',
    'apps.users.pipeline.check_spotify_artist',  # ← НОВАЯ ФУНКЦИЯ!
    'social_core.pipeline.social_auth.associate_user',
    'social_core.pipeline.social_auth.load_extra_data',
    'social_core.pipeline.user.user_details',
)
```

---

## Итого:

1. **ModelBackend + JWT работают ВМЕСТЕ**, не мешая друг другу
2. **Pipeline** = цепочка функций для обработки OAuth2 данных
3. **Можно добавлять свои функции** для кастомной логики
4. **Все автоматически** - создается User, Profile, скачивается аватар
