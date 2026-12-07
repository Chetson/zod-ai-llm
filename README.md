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
FastAPI  /api/search  /api/stats  /api/chat/*
      │
      ├─ Redis 7: история сессии, summary, TTL, lock
      ├─ LangChain lead: hy4-flash + tool search_knowledge
      ├─ LangChain formatter: glm-5.3-flash
      └─ LangChain eval: gpt-6-luna (только для RAG-ответов) → /chat
```

- **БД:** PostgreSQL с расширением `vector`, контейнер `pgvector/pgvector:pg17`.
- **Векторы:** `qwen3-embedding-8b`, 1024 измерения (MRL), `halfvec`, HNSW cosine.
- **Память диалогов:** Redis 7 (`zod-kb-redis`) — история сессии, summary старых сообщений, TTL и распределённые lock'и.
- **API:** FastAPI + SQLAlchemy 2 (async, asyncpg) + redis.asyncio.
- **Индексация:** CLI `zod-kb index`; повторно отправляет в embedding API только новые или изменившиеся чанки.
- **LLM-слой:** ведущая модель `hy4-flash` решает, когда вызвать RAG-инструмент; `glm-5.3-flash` оформляет ответ; `gpt-6-luna` проверяет RAG-ответ на выдумки. Все — через OpenCode Go.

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
app/                   # FastAPI, SQLAlchemy, LangChain-агент, CLI
app/static/            # веб-чат (/chat)
docker/initdb/         # CREATE EXTENSION vector при первом старте БД
compose.yaml           # db + redis + api
```

## Быстрый старт (Docker)

```sh
cp .env.example .env
# откройте .env и задайте OPENCODE_API_KEY
make up          # собрать и запустить PostgreSQL + API
make index       # нарезать документы и залить эмбеддинги
curl localhost:8000/health
```

- Веб-чат: <http://localhost:8000/chat> (`make chat`)
- API: <http://localhost:8000>
- PostgreSQL снаружи: `localhost:5433` (порт 5432 часто занят локальным Postgres; меняется через `POSTGRES_PORT`)
- Swagger: <http://localhost:8000/docs>

> После изменения `.env` пересоздайте API, чтобы контейнер получил новые переменные:
> `docker compose up -d --force-recreate api`.
- Если нужен только контейнер БД: `make db`, только Redis — `make redis`.
- Схема создаётся автоматически при старте API; вручную — `make init`.

### Переменные окружения

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `OPENCODE_API_KEY` | — | ключ OpenCode Go для embeddings и LLM |
| `EMBEDDING_MODEL` | `qwen3-embedding-8b` | модель эмбеддингов |
| `EMBEDDING_DIMENSIONS` | `1024` | размерность вектора (MRL 32–4096) |
| `EMBEDDING_BASE_URL` | `https://opencode.ai/inference/go/openai/v1` | OpenAI-совместимый endpoint |
| `EMBEDDING_BATCH_SIZE` | `32` | размер батча при индексации |
| `LLM_LEAD_MODEL` | `hy4-flash` | ведущая модель (дешевле всех платных с tools) |
| `LLM_FORMATTER_MODEL` | `glm-5.3-flash` | модель-редактор финального ответа |
| `EVAL_ENABLED` | `true` | включить проверку RAG-ответов |
| `EVAL_MODEL` | `gpt-6-luna` | независимый судья для проверки на выдумки |
| `EVAL_MIN_CONFIDENCE` | `0.65` | минимальная уверенность для pass |
| `LLM_LEAD_REASONING_EFFORT` | `high` | reasoning ведущей модели (виден в веб-чате) |
| `LLM_AGENT_MAX_STEPS` | `3` | максимум шагов агента с инструментами |
| `POSTGRES_PASSWORD` | `zodkb` | **смените для сервера** |
| `REDIS_URL` | `redis://localhost:6380/0` | Redis для памяти сессий |
| `SESSION_TTL_SECONDS` | `604800` | TTL сессии (7 дней) |
| `SESSION_MAX_MESSAGES` | `200` | жёсткий предел сообщений в Redis |
| `SESSION_SUMMARY_TRIGGER` | `12` | после скольких сообщений сжимать историю |
| `SESSION_KEEP_RECENT` | `8` | сколько последних сообщений оставлять после summary |
| `LLM_SUMMARY_MODEL` | `hy4-flash` | модель для сжатия истории |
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

## LLM-слой и веб-чат

Откройте <http://localhost:8000/chat> после `make up` и `make index`.

Как устроен ход ответа:

1. **Ведущая модель** `hy4-flash` (самая дешёвая платная модель Go с поддержкой tools, $0.07/$0.281 за 1M токенов) получает системный промпт и историю диалога.
2. Если вопрос про Zod, она вызывает инструмент `search_knowledge` — он делает embedding запроса через `qwen3-embedding-8b` и ищет в pgvector.
3. Агент может сделать до `LLM_AGENT_MAX_STEPS` шагов и несколько поисковых запросов.
4. Затем **вторая модель** `glm-5.3-flash` ($0.15/$0.5 за 1M) получает вопрос, выжимку и найденные фрагменты и оформляет финальный Markdown-ответ.
5. Если ответ строился по базе знаний, **eval-модель** `gpt-6-luna` ($0.10/$0.5 за 1M) сверяет факты в ответе с найденными фрагментами и возвращает JSON-вердикт: `grounded`, `confidence`, `unsupported_claims`, `reason`.
6. Если ведущая модель **не обращалась к базе** (свободный ответ, приветствие, общий вопрос), eval **не запускается** — ответ отдаётся как есть.
7. В веб-интерфейсе потоком видны: статусы, reasoning ведущей модели и редактора, вызовы инструмента, результаты поиска, черновик исследования, вердикт eval и финальный ответ.
8. Код в ответах подсвечивается **highlight.js** (тема `github-dark`), в углу блока показывается язык (`ts`, `sh`, `json` и т. д.). `marked`, `DOMPurify` и `highlight.js` лежат локально в `app/static/vendor/` — CDN не используется.

Eval считается пройденным, если `grounded=true`, `confidence >= EVAL_MIN_CONFIDENCE` и нет неподтверждённых утверждений. При провале ответ не скрывается, но в интерфейсе появляется красный блок с причиной и списком `unsupported_claims`; при успехе — зелёный бейдж «Проверено по базе знаний».

Стриминг работает через SSE (`POST /api/chat/stream`). События:

| Событие | Содержимое |
|---|---|
| `session` | `session_id` и заголовок сессии |
| `status` | этап работы |
| `thought` | reasoning-токены (`phase`: `lead` / `editor`) |
| `draft` | черновик исследования |
| `tool_call` | имя инструмента и аргументы |
| `tool_result` | число найденных фрагментов и источники |
| `research` | финальная выжимка |
| `sources` | список источников |
| `answer` | дельта финального ответа |
| `eval` | вердикт проверки: `grounded`, `confidence`, `unsupported_claims`, `reason` |
| `done` | время, модели, usage, `evaluation` |
| `error` | ошибка |

Модели и промпты настраиваются через `LLM_LEAD_MODEL`, `LLM_FORMATTER_MODEL`, `EVAL_MODEL` и переменные `LLM_*` / `EVAL_*` в `.env`. Reasoning виден, если выбранная модель возвращает `reasoning_content`.

## Память диалога (Redis)

История хранится на сервере, клиент больше не обязан присылать всю переписку.

- `POST /api/chat` и `POST /api/chat/stream` принимают `{ "session_id": "...", "message": "..." }`.
- Если `session_id` нет, сервер создаёт новый; ID возвращается в заголовке `X-Session-ID` и в событии `session`.
- Сообщения хранятся в Redis-списке, метаданные и summary — в hash; TTL обновляется при каждом обращении.
- После `SESSION_SUMMARY_TRIGGER` сообщений старые сжимаются моделью `hy4-flash` в summary, а в Redis остаются последние `SESSION_KEEP_RECENT`.
- Для одной сессии используется распределённый lock, чтобы параллельные запросы не перезаписали историю.
- Веб-чат сохраняет `session_id` в `localStorage` и в URL (`?session=...`), при перезагрузке восстанавливает историю через `GET /api/chat/session/{id}`.
- Кнопка «Новый чат» создаёт новую сессию; текущая удаляется из Redis.

Старый stateless-формат с массивом `messages` поддерживается: при первом запросе он переносится в Redis, дальше используется серверная история.

Пример:

```sh
curl -s localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"session_id":"my-session-123","message":"Чем safeParse отличается от parse?"}'
```

`GET /api/chat/session/{id}` возвращает историю, summary и метаданные; `DELETE /api/chat/session/{id}` очищает сессию.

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
| `GET` | `/api/chat/config` | модели, статус ключа, число чанков, память |
| `POST` | `/api/chat` | обычный (нестриминговый) ответ агента |
| `POST` | `/api/chat/stream` | SSE-поток шагов и ответа |
| `GET` | `/api/chat/session/{id}` | история и summary сессии |
| `DELETE` | `/api/chat/session/{id}` | удалить сессию из Redis |

Пример нестримингового вызова:

```sh
curl -s localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Чем safeParse отличается от parse?"}]}' \
  | python3 -m json.tool
```

Если задан `API_AUTH_TOKEN`, добавляйте заголовок `X-API-Key: ...` (в веб-чате ключ вводится в настройках).

Для многошагового диалога передавайте стабильный `session_id` в теле `ChatRequest` — он уходит в OpenCode Go как `x-opencode-session`. Веб-чат делает это автоматически.

## Локальная разработка

Нужен Python 3.11+ (в Docker используется 3.12).

```sh
make env
make install          # .venv + зависимости
make db               # PostgreSQL в Docker
make redis            # Redis в Docker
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
- Не публикуйте порты 5432/6380 наружу; API ставьте за reverse proxy с TLS.
- Храните volumes `pgdata` и `redisdata` на постоянном диске и делайте бэкапы.
- Для продакшена Redis лучше вынести в managed-сервис; TTL и лимит памяти уже настроены.
- Для обновления базы после изменения документации: `make index` (или `zod-kb index --refresh` в контейнере).
- При смене размерности эмбеддингов: `zod-kb init-db --recreate && zod-kb index --rebuild`.

## Источники и лицензия

- Документация: <https://zod.dev>, репозиторий: <https://github.com/colinhacks/zod>
- Оригинал распространяется по лицензии MIT, © Colin McDonnell.
- Перевод выполнен с помощью ИИ и вычитан; при расхождениях ориентируйтесь на оригинал (поле `source` в каждом файле).
