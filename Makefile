SHELL := /bin/bash
COMPOSE ?= docker compose

.PHONY: help env db redis up down reset logs psql init index stats search chat api-dev install test chunk

help:
	@echo "make env       — создать .env из .env.example"
	@echo "make db        — поднять PostgreSQL/pgvector"
	@echo "make redis     — поднять Redis"
	@echo "make up        — собрать и запустить db + redis + api"
	@echo "make down      — остановить контейнеры"
	@echo "make reset     — остановить и удалить volumes PostgreSQL и Redis"
	@echo "make init      — создать таблицы и HNSW-индекс"
	@echo "make index     — пересобрать чанки и обновить изменившиеся векторы"
	@echo "make stats     — статистика базы"
	@echo "make search q='...' — поиск из CLI"
	@echo "make chat      — открыть веб-чат"
	@echo "make psql      — psql внутри контейнера"
	@echo "make api-dev   — локальный uvicorn (нужен venv)"
	@echo "make install   — создать .venv и установить зависимости"
	@echo "make test      — запустить pytest"
	@echo "make chunk     — пересобрать build/chunks.jsonl без БД"

env:
	@test -f .env || cp .env.example .env
	@echo "Файл .env готов. Добавьте OPENCODE_API_KEY."

db:
	$(COMPOSE) up -d db

redis:
	$(COMPOSE) up -d redis

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

reset:
	$(COMPOSE) down -v

logs:
	$(COMPOSE) logs -f --tail=100

psql:
	$(COMPOSE) exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

init:
	$(COMPOSE) run --rm api zod-kb init-db

index:
	$(COMPOSE) run --rm api zod-kb index --refresh

stats:
	$(COMPOSE) run --rm api zod-kb stats

search:
	@test -n "$(q)" || (echo "Укажите запрос: make search q='...'" && exit 1)
	$(COMPOSE) run --rm api zod-kb search "$(q)" --limit $(or $(limit),10)

chat:
	@open http://localhost:8000/chat 2>/dev/null || echo "Откройте http://localhost:8000/chat"

chunk:
	python3 scripts/chunk_docs.py --max-chars $(or $(max_chars),1500) --overlap $(or $(overlap),150)

install:
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -e ".[dev]"

test:
	.venv/bin/pytest -q

api-dev:
	.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
