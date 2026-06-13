.PHONY: help build up down restart logs ps shell migrate makemigrations createsuperuser test clean

help: ## Показать справку по командам
	@echo "Доступные команды:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Собрать Docker образы
	docker-compose build

up: ## Запустить все сервисы
	docker-compose up -d

down: ## Остановить все сервисы
	docker-compose down

restart: ## Перезапустить все сервисы
	docker-compose restart

logs: ## Показать логи всех сервисов
	docker-compose logs -f

logs-web: ## Показать логи Django
	docker-compose logs -f web

logs-celery: ## Показать логи Celery worker
	docker-compose logs -f celery_worker

logs-beat: ## Показать логи Celery beat
	docker-compose logs -f celery_beat

ps: ## Показать статус контейнеров
	docker-compose ps

shell: ## Открыть Django shell
	docker-compose exec web python manage.py shell

bash: ## Открыть bash в контейнере Django
	docker-compose exec web bash

migrate: ## Применить миграции
	docker-compose exec web python manage.py migrate

makemigrations: ## Создать миграции
	docker-compose exec web python manage.py makemigrations

createsuperuser: ## Создать суперпользователя
	docker-compose exec web python manage.py createsuperuser

collectstatic: ## Собрать статические файлы
	docker-compose exec web python manage.py collectstatic --noinput

test: ## Запустить тесты
	docker-compose exec web pytest

flake8: ## Проверить код с flake8
	docker-compose exec web flake8 apps/ config/

black: ## Отформатировать код с black
	docker-compose exec web black apps/ config/

isort: ## Сортировать импорты с isort
	docker-compose exec web isort apps/ config/

clean: ## Удалить все контейнеры и volumes
	docker-compose down -v
	docker system prune -f

rebuild: down build up ## Пересобрать и запустить

db-backup: ## Создать backup базы данных
	docker-compose exec db pg_dump -U open_musik_user open_musik_db > backup_$(shell date +%Y%m%d_%H%M%S).sql

db-restore: ## Восстановить базу данных из backup (использование: make db-restore FILE=backup.sql)
	cat $(FILE) | docker-compose exec -T db psql -U open_musik_user open_musik_db

redis-cli: ## Открыть Redis CLI
	docker-compose exec redis redis-cli

mailhog: ## Открыть Mailhog UI в браузере
	@echo "Opening Mailhog at http://localhost:8025"
	@start http://localhost:8025 2>/dev/null || xdg-open http://localhost:8025 2>/dev/null || open http://localhost:8025 2>/dev/null

silk: ## Открыть Django Silk в браузере
	@echo "Opening Django Silk at http://localhost:8000/silk/"
	@start http://localhost:8000/silk/ 2>/dev/null || xdg-open http://localhost:8000/silk/ 2>/dev/null || open http://localhost:8000/silk/ 2>/dev/null

install: ## Установить зависимости (первый запуск)
	cp .env.example .env
	docker-compose build
	docker-compose up -d
	docker-compose exec web python manage.py migrate
	docker-compose exec web python manage.py collectstatic --noinput
	@echo "Installation complete! Create superuser with: make createsuperuser"
