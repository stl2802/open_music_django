#!/bin/sh

# Скрипт для автоматического обновления SSL сертификатов

trap exit TERM

while :; do
  # Обновляем сертификаты
  certbot renew
  
  # Перезагружаем Nginx если сертификат обновился
  if [ $? -eq 0 ]; then
    echo "Certificates renewed, reloading Nginx..."
    docker exec open_musik_nginx_prod nginx -s reload
  fi
  
  # Спим 12 часов
  sleep 12h & wait ${!}
done
