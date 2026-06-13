#!/bin/bash

# Скрипт для первичной настройки SSL сертификата с Let's Encrypt

set -e

DOMAIN="yourdomain.com"  # Замените на ваш домен
EMAIL="your-email@example.com"  # Замените на вашу почту

echo "=== Получение SSL сертификата для $DOMAIN ==="

mkdir -p certbot/conf certbot/www

docker-compose -f docker-compose.prod.yml down

docker-compose -f docker-compose.prod.yml up -d nginx

docker-compose -f docker-compose.prod.yml run --rm certbot certonly \
  --webroot \
  --webroot-path=/var/www/certbot \
  --email $EMAIL \
  --agree-tos \
  --no-eff-email \
  -d $DOMAIN

echo "=== Сертификат успешно получен! ==="
echo "Теперь запустите: docker-compose -f docker-compose.prod.yml up -d"

echo "Добавляем задачу в cron для автообновления..."
(crontab -l 2>/dev/null; echo "0 3 * * * docker-compose -f $(pwd)/docker-compose.prod.yml exec nginx nginx -s reload") | crontab -

echo "=== Готово! ==="
