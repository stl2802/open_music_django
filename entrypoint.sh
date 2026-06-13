#!/bin/bash

# Выходим при ошибке
set -e

echo "Waiting for PostgreSQL..."
while ! nc -z $DB_HOST $DB_PORT; do
  sleep 0.1
done
echo "PostgreSQL started"

echo "Waiting for Redis..."
while ! nc -z $REDIS_HOST $REDIS_PORT; do
  sleep 0.1
done
echo "Redis started"

# Применяем миграции
echo "Applying database migrations..."
python manage.py migrate --noinput

# Собираем статические файлы
echo "Collecting static files..."
python manage.py collectstatic --noinput --clear

# Создаем суперпользователя если нужно (опционально)
# python manage.py shell << END
# from apps.users.models import CustomUser
# if not CustomUser.objects.filter(username='admin').exists():
#     CustomUser.objects.create_superuser('admin', 'admin@example.com', 'admin123')
#     print('Superuser created')
# END

echo "Starting server..."
exec "$@"
