# zod-ai-llm

Русскоязычная база знаний по [Zod 4](https://zod.dev) для Agentic-RAG: переведённая документация, нарезка на чанки, PostgreSQL + pgvector, FastAPI и CLI для инкрементальной индексации.

## Архитектура

```text
knowledge/*.md
      │  app.chunking
      ▼
build/chunks.jsonl
      │  app.indexer + OpenCode Go (qwen3-embedding-8b)
      ▼
PostgreSQL 17 + pgvector (halfvec 1024, HNSW cosine)
      │  SQLAlchemy async
      ▼
FastAPI  /api/search  /api/stats  /api/documents
```

- **БД:** PostgreSQL с расширением `vector`, контейнер `pgvector/pgvector:pg17`.
- **Векторы:** `qwen3-embedding-8b`, 1024 измерения (MRL), тип `halfvec`, HNSW-индекс по косинусному расстоянию.
- **API:** FastAPI + SQLAlchemy 2 (async, asyncpg).
- **Индексация:** CLI `zod-kb index`; повторно отправляет в embedding API только новые или изменившиеся чанки.

## Что внутри

```text
knowledge/            # 39 Markdown-документов на русском
├── 01-getting-started/
├── 02-api/            # API-справочник, 15 тематических файлов
├── 03-errors/
├── 04-integrations/
├── 05-v4/
├── 06-packages/
├── 07-blog/
├── README.md
└── manifest.json

sources/               # оригинальные MDX и правила перевода
scripts/               # fetch_sources.sh, build_manifest.py, chunk_docs.py
app/                   # FastAPI, SQLAlchemy-модели, индексатор, CLI
docker/initdb/         # CREATE EXTENSION vector при первом старте БД
compose.yaml           # db + api
```

## Быстрый старт (Docker)

```sh
cp .env.example .env
# откройте .env и задайте OPENCODE_API_KEY
make up          # собрать и запустить PostgreSQL + API
make index       # нарезать документы и залить эмбеддинги
curl localhost:8000/health
```

- API: <http://localhost:8000>
- PostgreSQL снаружи: `localhost:5433` (порт 5432 часто занят локальным Postgres; меняется через `POSTGRES_PORT`)
- Swagger: <http://localhost:8000/docs>

> После изменения `.env` пересоздайте API, чтобы контейнер получил новые переменные:
> `docker compose up -d --force-recreate api`.
- Если нужен только контейнер БД: `make db`
- Схема создаётся автоматически при старте API; вручную — `make init`.

### Переменные окружения

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `OPENCODE_API_KEY` | — | ключ OpenCode Go для embeddings |
| `EMBEDDING_MODEL` | `qwen3-embedding-8b` | модель эмбеддингов |
| `EMBEDDING_DIMENSIONS` | `1024` | размерность вектора (MRL 32–4096) |
| `EMBEDDING_BASE_URL` | `https://opencode.ai/inference/go/openai/v1` | OpenAI-совместимый endpoint |
| `EMBEDDING_BATCH_SIZE` | `32` | размер батча при индексации |
| `POSTGRES_PASSWORD` | `zodkb` | **смените для сервера** |
| `API_AUTH_TOKEN` | пусто | если задан, `/api/*` требует `X-API-Key` |
| `CORS_ORIGINS` | `*` | список origins через запятую |

`qwen3-embedding-8b` поддерживает MRL и по умолчанию запрашивается 1024 измерения — этого достаточно для HNSW-индекса. Чтобы сохранить полные 4096 измерений, задайте `EMBEDDING_DIMENSIONS=4096`: тип `halfvec` это выдержит, но HNSW для 4096 не создаётся (лимит 4000), поиск станет последовательным. При смене размерности пересоздайте схему:

```sh
docker compose run --rm api zod-kb init-db --recreate
make index
```

## CLI

```sh
# внутри Docker
docker compose run --rm api zod-kb index --refresh
docker compose run --rm api zod-kb index --dry-run
docker compose run --rm api zod-kb index --rebuild
docker compose run --rm api zod-kb stats
docker compose run --rm api zod-kb search "как расширить объект" --limit 5
docker compose run --rm api zod-kb init-db --recreate
```

Или локально после `make install`:

```sh
.venv/bin/zod-kb index --refresh
.venv/bin/zod-kb search "refine асинхронный" --category api
```

Что делает `index`:

1. Пересобирает `build/chunks.jsonl`, если `knowledge/` изменился (или указан `--refresh`).
2. Сравнивает `content_hash` чанков с БД.
3. Отправляет в embedding API только новые/изменённые чанки.
4. Удаляет из БД чанки, которых больше нет в файле (`--no-prune` отключает).
5. Обновляет служебные метаданные модели.

Полезные флаги: `--dry-run`, `--limit N`, `--batch-size N`, `--rebuild`, `--no-prune`, `--json`.

## API

### `POST /api/search`

```sh
curl -s localhost:8000/api/search \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "как сделать необязательное поле в объекте",
    "limit": 5,
    "category": "api",
    "min_similarity": 0.3
  }' | python3 -m json.tool
```

Поля запроса: `query`, `limit` (1–50), `category`, `source`, `min_similarity` (0–1).
Ответ содержит `content`, `similarity`, `distance`, `title`, `section`, `source`, `document_path`.

### Остальные endpoints

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/health` | статус БД, число чанков, совпадение модели |
| `GET` | `/api/stats` | всего чанков/документов, категории, модели |
| `GET` | `/api/documents` | документы и число чанков |
| `GET` | `/api/chunks/{id}` | конкретный чанк |
| `GET` | `/api/categories` | список категорий |

Если задан `API_AUTH_TOKEN`, добавляйте заголовок `X-API-Key: ...`.

## Локальная разработка

Нужен Python 3.11+ (в Docker используется 3.12).

```sh
make env
make install          # .venv + зависимости
make db               # PostgreSQL в Docker
.venv/bin/zod-kb init-db
.venv/bin/zod-kb index --refresh
make api-dev          # uvicorn --reload на 127.0.0.1:8000
make test
```

## PostgreSQL

```sh
make psql
```

```sql
SELECT count(*) FROM chunks;
SELECT category, count(*) FROM chunks GROUP BY category ORDER BY 2 DESC;
SELECT id, title, section, embedding_model FROM chunks LIMIT 5;
```

HNSW-индекс: `ix_chunks_embedding_hnsw` (`halfvec_cosine_ops`).

## Продакшен

- Смените `POSTGRES_PASSWORD` и задайте `API_AUTH_TOKEN`.
- Не публикуйте порт 5432 наружу; API ставьте за reverse proxy с TLS.
- Храните volume `pgdata` на постоянном диске и делайте бэкапы.
- Для обновления базы после изменения документации: `make index` (или `zod-kb index --refresh` в контейнере).
- При смене размерности эмбеддингов: `zod-kb init-db --recreate && zod-kb index --rebuild`.

## Источники и лицензия

- Документация: <https://zod.dev>, репозиторий: <https://github.com/colinhacks/zod>
- Оригинал распространяется по лицензии MIT, © Colin McDonnell.
- Перевод выполнен с помощью ИИ и вычитан; при расхождениях ориентируйтесь на оригинал (поле `source` в каждом файле).
