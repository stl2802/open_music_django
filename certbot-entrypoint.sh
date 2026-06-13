#!/bin/sh


trap exit TERM

while :; do
  certbot renew
  
  if [ $? -eq 0 ]; then
    echo "Certificates renewed, reloading Nginx..."
    docker exec open_musik_nginx_prod nginx -s reload
  fi
  
  sleep 12h & wait ${!}
done
