# Docker Setup Guide для Open Musik

## 📦 Что включено

- **Django** - основное приложение (с hot reload через volume)
- **PostgreSQL** - база данных
- **Redis** - кэш и брокер для Celery
- **Celery Worker** - фоновые задачи
- **Celery Beat** - периодические задачи
- **Mailhog** - тестирование email (http://localhost:8025)
- **Nginx** - реверс-прокси для фронтенда и статики
- **Sentry** - мониторинг ошибок (внешний сервис)

---

## 🚀 Быстрый старт

### 1. Первая установка

```bash
# Копируем файл окружения
copy .env.example .env

# Редактируем .env (заполняем нужные переменные)

# Собираем и запускаем
docker-compose build
docker-compose up -d

# Применяем миграции
docker-compose exec web python manage.py migrate

# Собираем статику
docker-compose exec web python manage.py collectstatic --noinput

# Создаем суперпользователя
docker-compose exec web python manage.py createsuperuser
```

### 2. Или используй Makefile (удобнее!)

```bash
# Установка с нуля
make install

# Создать суперпользователя
make createsuperuser
```

---

## 📝 Основные команды

### Управление контейнерами

```bash
# Запустить все сервисы
docker-compose up -d

# Остановить
docker-compose down

# Перезапустить
docker-compose restart

# Показать статус
docker-compose ps

# Показать логи
docker-compose logs -f

# Логи конкретного сервиса
docker-compose logs -f web
docker-compose logs -f celery_worker
```

### Django команды

```bash
# Миграции
docker-compose exec web python manage.py makemigrations
docker-compose exec web python manage.py migrate

# Shell
docker-compose exec web python manage.py shell

# Bash в контейнере
docker-compose exec web bash

# Тесты
docker-compose exec web pytest
```

### Или через Makefile

```bash
make up              # Запустить
make down            # Остановить
make logs            # Логи
make shell           # Django shell
make migrate         # Миграции
make test            # Тесты
```

---

## 🔥 Hot Reload (разработка)

Благодаря volume в `docker-compose.yml`:
```yaml
volumes:
  - .:/app  # Весь проект прокинут
```

**Изменения в коде на хосте сразу видны в контейнере!**

1. Редактируешь файл в VSCode/PyCharm на Windows
2. Django автоматически перезагружается
3. Изменения сразу видны

---

## 🌐 Доступные URL

- **Django API**: http://localhost:8000/api/
- **Django Admin**: http://localhost:8000/admin/
- **Django Silk**: http://localhost:8000/silk/
- **Mailhog UI**: http://localhost:8025
- **Nginx (Frontend)**: http://localhost/
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

---

## 📧 Mailhog - Тестирование Email

Mailhog перехватывает все email'ы, отправленные Django:

1. Django отправляет email на `mailhog:1025`
2. Письмо не улетает в интернет
3. Смотришь его в UI: http://localhost:8025

**Настройки в .env:**
```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=mailhog
EMAIL_PORT=1025
```

---

## 🔄 Celery - Фоновые задачи

### Celery Worker
Выполняет асинхронные задачи:
- Обработка аудио файлов
- Отправка email
- Генерация отчетов

### Celery Beat
Выполняет периодические задачи по расписанию:
- Очистка старых файлов
- Обновление статистики
- Отправка уведомлений

**Пример использования:**

```python
# apps/music/tasks.py
from celery import shared_task

@shared_task
def process_audio_file(track_id):
    # Обработка аудио файла
    pass

# Вызов задачи
process_audio_file.delay(track_id=123)
```

**Логи Celery:**
```bash
docker-compose logs -f celery_worker
docker-compose logs -f celery_beat
```

---

## 🐛 Sentry - Мониторинг ошибок

### 1. Регистрация в Sentry

1. Перейди на https://sentry.io/signup/
2. Создай новый проект (Django)
3. Получи DSN (например: `https://xxx@o123.ingest.sentry.io/456`)

### 2. Добавь в .env

```env
SENTRY_DSN=https://xxx@o123.ingest.sentry.io/456
SENTRY_ENVIRONMENT=development
```

### 3. Sentry уже настроен в проекте!

Все ошибки будут автоматически отправляться в Sentry.

**Тестирование:**
```python
# В Django shell
docker-compose exec web python manage.py shell

# Вызвать тестовую ошибку
raise Exception("Test Sentry!")

# Проверь в Sentry Dashboard - ошибка должна появиться
```

---

## 🏗️ Структура проекта

```
open_musik_two/
├── apps/                    # Django приложения
├── config/                  # Настройки Django
├── nginx/                   # Конфигурация Nginx
│   ├── nginx.conf
│   └── conf.d/
│       └── default.conf
├── frontend/                # Фронтенд (React/Vue)
│   └── build/              # Собранный фронтенд
├── media/                   # Загруженные файлы
├── staticfiles/             # Статика Django
├── .env                     # Переменные окружения (НЕ коммитить!)
├── .env.example             # Пример .env
├── docker-compose.yml       # Development
├── docker-compose.prod.yml  # Production
├── Dockerfile               # Образ Django
├── entrypoint.sh            # Скрипт запуска
├── Makefile                 # Удобные команды
└── requirements.txt         # Python зависимости
```

---

## 🚢 Деплой на Production

### 1. Подготовка

```bash
# Создай .env.production
cp .env.example .env.production

# Заполни продакшн настройки
nano .env.production
```

**Важные настройки для продакшена:**
```env
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
SECRET_KEY=генерируй-новый-сложный-ключ
DB_PASSWORD=сложный-пароль
REDIS_PASSWORD=сложный-пароль
SENTRY_ENVIRONMENT=production
```

### 2. Запуск на сервере

```bash
# Используй production конфигурацию
docker-compose -f docker-compose.prod.yml build
docker-compose -f docker-compose.prod.yml up -d

# Миграции
docker-compose -f docker-compose.prod.yml exec web python manage.py migrate

# Статика
docker-compose -f docker-compose.prod.yml exec web python manage.py collectstatic --noinput

# Суперпользователь
docker-compose -f docker-compose.prod.yml exec web python manage.py createsuperuser
```

### 3. SSL сертификат (Let's Encrypt)

```bash
# Получить сертификат
docker-compose -f docker-compose.prod.yml run --rm certbot certonly \
  --webroot \
  --webroot-path=/var/www/certbot \
  -d yourdomain.com \
  -d www.yourdomain.com \
  --email your@email.com \
  --agree-tos \
  --no-eff-email

# Certbot автоматически обновляет сертификаты каждые 12 часов
```

---

## 🔧 Troubleshooting

### Проблема: контейнеры не стартуют

```bash
# Проверь логи
docker-compose logs

# Пересобери образы
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Проблема: База данных не доступна

```bash
# Проверь статус
docker-compose ps

# Проверь логи PostgreSQL
docker-compose logs db

# Подключись к PostgreSQL
docker-compose exec db psql -U open_musik_user -d open_musik_db
```

### Проблема: Celery задачи не выполняются

```bash
# Проверь логи
docker-compose logs celery_worker

# Проверь Redis
docker-compose exec redis redis-cli ping
# Ответ: PONG

# Перезапусти Celery
docker-compose restart celery_worker celery_beat
```

### Проблема: статика не загружается

```bash
# Собери статику заново
docker-compose exec web python manage.py collectstatic --noinput

# Проверь права на файлы
docker-compose exec web ls -la /app/staticfiles
```

---

## 🧹 Очистка

```bash
# Остановить и удалить контейнеры
docker-compose down

# Удалить volumes (БД, Redis, media)
docker-compose down -v

# Удалить все неиспользуемые образы
docker system prune -f

# Или через Makefile
make clean
```

---

## 📊 Monitoring

### Проверка здоровья сервисов

```bash
# Все сервисы
docker-compose ps

# Использование ресурсов
docker stats
```

### Backup БД

```bash
# Создать backup
docker-compose exec db pg_dump -U open_musik_user open_musik_db > backup.sql

# Или через Makefile
make db-backup

# Восстановить
cat backup.sql | docker-compose exec -T db psql -U open_musik_user open_musik_db

# Или
make db-restore FILE=backup.sql
```

---

## 📚 Полезные ссылки

- **Docker Compose**: https://docs.docker.com/compose/
- **Django + Docker**: https://docs.docker.com/samples/django/
- **Celery**: https://docs.celeryq.dev/
- **Sentry**: https://docs.sentry.io/platforms/python/guides/django/
- **Nginx**: https://nginx.org/en/docs/
- **Let's Encrypt**: https://letsencrypt.org/getting-started/

---

## 💡 Tips

1. **Используй Makefile** - намного удобнее чем длинные docker-compose команды
2. **Смотри логи** - `make logs` или `make logs-web`
3. **Hot reload работает** - меняй код, не перезапускай контейнеры
4. **Mailhog** - все email'ы на http://localhost:8025
5. **Sentry** - настрой сразу, чтобы ловить ошибки
6. **Backup БД** - делай регулярно на проде

---

## 🎯 Следующие шаги

1. ✅ Настроить Docker
2. ⬜ Создать Celery задачи
3. ⬜ Настроить Sentry
4. ⬜ Разработать фронтенд
5. ⬜ Деплой на сервер
