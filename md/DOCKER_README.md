# Open Musik - Docker Quick Start

## 🚀 Запуск за 3 команды

```bash
# 1. Скопируй и настрой .env
copy .env.example .env

# 2. Запусти Docker
docker-compose up -d

# 3. Создай суперпользователя
docker-compose exec web python manage.py createsuperuser
```

**Готово!** Открой http://localhost:8000

---

## 📦 Что запущено

- ✅ Django API - http://localhost:8000/api/
- ✅ Admin - http://localhost:8000/admin/
- ✅ Mailhog - http://localhost:8025
- ✅ PostgreSQL - localhost:5432
- ✅ Redis - localhost:6379
- ✅ Celery Worker + Beat (фоновые задачи)
- ✅ Nginx - http://localhost/

---

## 🔥 Hot Reload

Изменяй код на Windows - сразу видно в Docker! 

```
ты правишь код → Django автоматом перезагружается
```

---

## 📖 Полная документация

- **DOCKER_GUIDE.md** - подробная инструкция по Docker
- **OAUTH2_SETUP.md** - настройка OAuth2 (Яндекс, Spotify, Google, VK)
- **AUTHENTICATION_FLOW.md** - как работает аутентификация

---

## 🛠️ Полезные команды

```bash
# Логи
docker-compose logs -f

# Django shell
docker-compose exec web python manage.py shell

# Миграции
docker-compose exec web python manage.py migrate

# Остановить
docker-compose down

# Пересобрать
docker-compose build

# Или используй Makefile
make logs
make shell
make migrate
make down
```

---

## 📧 Celery + Mailhog

**Celery Worker** - выполняет фоновые задачи
**Celery Beat** - периодические задачи по расписанию
**Mailhog** - перехватывает все email'ы → http://localhost:8025

---

## 🐛 Sentry (мониторинг ошибок)

1. Зарегистрируйся на https://sentry.io
2. Создай проект Django
3. Добавь DSN в `.env`:
```env
SENTRY_DSN=https://xxx@o123.ingest.sentry.io/456
```
4. Все ошибки будут в Sentry Dashboard

---

## 🚢 Деплой на production

```bash
# Используй production конфиг
docker-compose -f docker-compose.prod.yml up -d
```

Читай **DOCKER_GUIDE.md** для деталей!
