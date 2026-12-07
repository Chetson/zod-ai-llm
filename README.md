# zod-ai-llm

Русскоязычная база знаний по [Zod 4](https://zod.dev) для Agentic-RAG: переведённая документация, нарезка на чанки, PostgreSQL + pgvector, FastAPI и CLI для инкрементальной индексации.

## Архитектура

```text
knowledge/*.md
      │  app.chunking
      ▼
build/chunks.jsonl
      │  app.indexer + Ollama (bge-m3)
      ▼
PostgreSQL 17 + pgvector (halfvec 1024, HNSW cosine)
      │  SQLAlchemy async
      ▼
FastAPI  /api/search  /api/stats  /api/chat/*
      │
      ├─ Redis 7: история сессии, summary, TTL, lock, кеш веб-поиска
      ├─ web_search: DuckDuckGo Lite (для сравнений и внешних фактов)
      ├─ LangChain lead: qwen3:1.7b + tools search_knowledge/web_search
      ├─ LangChain formatter: qwen2.5:7b
      └─ LangChain eval: qwen3:1.7b (JSON, только для RAG-ответов) → /chat
```

- **БД:** PostgreSQL с расширением `vector`, контейнер `pgvector/pgvector:pg17`.
- **Векторы:** `bge-m3` (Ollama), 1024 измерения, `halfvec`, HNSW cosine.
- **Память диалогов:** Redis 7 (`zod-kb-redis`) — история сессии, summary старых сообщений, TTL и распределённые lock'и.
- **API:** FastAPI + SQLAlchemy 2 (async, asyncpg) + redis.asyncio.
- **Индексация:** CLI `zod-kb index`; повторно отправляет в embedding API только новые или изменившиеся чанки.
- **LLM-слой:** локальные модели Ollama. `qwen3:1.7b` решает, когда вызвать RAG-инструмент; `qwen2.5:7b` оформляет ответ; `qwen3:1.7b` проверяет RAG-ответ на выдумки в JSON-режиме. Облачный профиль OpenCode Go сохранён как альтернатива.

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

## Быстрый старт (локальные модели, Docker)

Нужен установленный [Ollama](https://ollama.com) и свободные порты `8000`, `5433`, `6380`.

```sh
make local-env   # .env с локальным Ollama-профилем
make models      # qwen3:1.7b + qwen2.5:7b + bge-m3
make up          # PostgreSQL + Redis + API
make index       # эмбеддинги bge-m3 в pgvector
curl localhost:8000/health
```

Облачный профиль OpenCode Go:

```sh
cp .env.example .env
# задайте OPENCODE_API_KEY
make up && make index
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
| `LLM_PROVIDER` | `openai` / `ollama` | провайдер LLM: OpenCode Go или локальный Ollama |
| `LLM_OLLAMA_BASE_URL` | `http://host.docker.internal:11434` | native-адрес Ollama |
| `LLM_NUM_CTX` | `16384` | контекст Ollama (важно для RAG-фрагментов) |
| `OPENCODE_API_KEY` | — | ключ OpenCode Go для облачного профиля |
| `EMBEDDING_MODEL` | `bge-m3` (локально) | модель эмбеддингов |
| `EMBEDDING_DIMENSIONS` | `1024` | размерность вектора |
| `EMBEDDING_BASE_URL` | `http://host.docker.internal:11434/v1` | OpenAI-совместимый embeddings endpoint |
| `LLM_LEAD_MODEL` | `qwen3:1.7b` | ведущая модель с tools |
| `LLM_FORMATTER_MODEL` | `qwen2.5:7b` | редактор ответа |
| `EVAL_ENABLED` | `true` | включить проверку RAG-ответов |
| `EVAL_MODEL` | `qwen3:1.7b` | судья для проверки на выдумки |
| `EVAL_MIN_CONFIDENCE` | `0.65` | минимальная уверенность для pass |
| `LLM_LEAD_REASONING_EFFORT` | `high` | reasoning ведущей модели (виден в веб-чате) |
| `LLM_AGENT_MAX_STEPS` | `3` | максимум шагов агента с инструментами |
| `POSTGRES_PASSWORD` | `zodkb` | **смените для сервера** |
| `REDIS_URL` | `redis://localhost:6380/0` | Redis для памяти сессий |
| `SESSION_TTL_SECONDS` | `604800` | TTL сессии (7 дней) |
| `SESSION_MAX_MESSAGES` | `200` | жёсткий предел сообщений в Redis |
| `SESSION_SUMMARY_TRIGGER` | `12` | после скольких сообщений сжимать историю |
| `SESSION_KEEP_RECENT` | `8` | сколько последних сообщений оставлять после summary |
| `LLM_SUMMARY_MODEL` | `qwen3:1.7b` | модель для сжатия истории |
| `LLM_QUERY_MODEL` | `qwen2.5:7b` | анализатор/нормализатор поискового запроса |
| `API_AUTH_TOKEN` | пусто | если задан, `/api/*` требует `X-API-Key` |
| `CORS_ORIGINS` | `*` | список origins через запятую |

`bge-m3` возвращает 1024 измерения — этого достаточно для HNSW. В облачном профиле `qwen3-embedding-8b` тоже запрашивается в 1024 (MRL). Если меняете размерность на 4096, HNSW для `halfvec` не создаётся (лимит 4000) и поиск станет последовательным; при смене размерности пересоздайте схему:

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

## Локальные модели (Ollama)

Профиль рассчитан на небольшую память. Проверено на Apple M2 Pro / 32 ГБ; с 16 ГБ тоже должно работать.

| Модель | Роль | Размер на диске | RAM при ctx=16384 |
|---|---|---|---|
| `qwen3:1.7b` | lead + eval + summary | 1.4 GB | ~3.0 GB |
| `qwen2.5:7b` | formatter + query analyzer | 4.7 GB | ~5.6 GB |
| `bge-m3` | embeddings, 1024d | 1.2 GB | ~0.7 GB |

Итого около **7.3 ГБ на диске** и **9–10 ГБ RAM** при загруженных моделях. Ollama выгружает неиспользуемые модели по `LLM_KEEP_ALIVE`.

Почему именно так:

- `qwen3:1.7b` поддерживает tools и thinking — этого достаточно для решения «идти в RAG или нет» и для JSON-проверки.
- `qwen2.5:7b` без thinking заметно точнее пишет технический русский текст и надёжнее разбирает запросы/омонимию; 3B-модель путала детали API.
- `bge-m3` — компактная многоязычная embedding-модель на 1024 измерения; схема pgvector осталась прежней.
- `LLM_NUM_CTX=16384` обязателен: дефолтные 4096 Ollama обрезают 6–8 фрагментов документации.

Скорость на M2 Pro: простой ответ — 5–15 с, RAG-ответ с eval — 35–55 с. Если нужен более быстрый, но менее точный редактор: `ollama pull qwen2.5:3b` и `LLM_FORMATTER_MODEL=qwen2.5:3b`. При смене embedding-модели `zod-kb index` автоматически переэмбеддирует все чанки.

При запуске API без Docker (`make api-dev`) замените `host.docker.internal` в `LLM_OLLAMA_BASE_URL` и `EMBEDDING_BASE_URL` на `localhost` — Makefile делает это автоматически.

Полезные команды:

```sh
ollama list          # модели на диске
ollama ps            # загруженные модели и контекст
ollama stop qwen3:4b # выгрузить ненужную модель
```

Если нужен запас качества, можно попробовать `qwen3:4b` для formatter/lead, но он заметно медленнее из-за thinking; для eval он оказался не лучше 1.7B при большем времени.

## Внешние источники и вопросы про другие языки

Zod — TypeScript/JavaScript-библиотека, но вопросы про Python/FastAPI/Pydantic больше
не рубятся шаблоном. Вместо жёсткого guard'а:

- scope-детектор определяет язык/стек (Python, FastAPI, Java, Go, Rust и т. п.);
- для такого вопроса автоматически выполняется **web_search** (DuckDuckGo Lite);
- результаты (заголовки, URL, сниппеты) кешируются в Redis на 1 час и попадают
  в контекст ведущей модели как внешние данные;
- ведущая модель может дополнительно вызвать `search_knowledge` по нашей базе;
- редактор получает и веб-фрагменты, и RAG-фрагменты, и оформляет ответ;
- если доказательств нет ни в вебе, ни в базе — он объясняет, почему ответить
  невозможно, вместо выдумывания пакета.

Пример: на вопрос «Является ли Zod аналогом Pydantic на Python?» система ищет
сравнения, получает «Pydantic vs Zod» и отвечает: **да, это концептуальные аналоги
по назначению** (обе библиотеки валидируют схемы), но они для разных языков и не
являются взаимозаменяемыми пакетами.

Для in-scope вопросов `web_search` тоже доступен: ведущая модель использует его,
если RAG не дал прямого ответа или нужны внешние/актуальные данные.

Eval при этом видит и веб-источники (`category=web`), поэтому может проверять
внешние сравнения. Детерминированная проверка по-прежнему ловит Python-код,
`pip install` или `from zod import`, если ни в RAG, ни в веб-фрагментах нет Python.

## Анализ запроса и уточнения

Перед RAG работает отдельный **query analyzer** на `qwen2.5:7b` (JSON-режим).
Он получает вопрос, последние сообщения и summary и возвращает:

```json
{
  "clear": true,
  "needs_retrieval": true,
  "search_query": "Zod z.object extend optional",
  "clarifying_question": "",
  "options": [],
  "reason": "..."
}
```

Что это даёт:

- **Поисковый запрос** очищается от вежливости и воды, сохраняет API-имена и
  контекст истории. Именно он уходит в embedding и pgvector, а не сырой текст.
- Для сравнений вроде Zod vs Pydantic запрос расширяется до
  `Zod Pydantic Python TypeScript`.
- Если вопрос слишком короткий, содержит случайные символы или допускает
  несколько трактовок — бот **задаёт уточняющий вопрос** с 2–3 вариантами и
  не делает RAG/eval.
- Если вопрос ясный, выполняется **предварительный RAG-поиск** по нормализованному
  запросу, результаты передаются ведущей модели. Дополнительно она может вызвать
  `search_knowledge`, `web_search` или `request_clarification`.
- `request_clarification` — новый инструмент: агент может уточнить вопрос уже
  после поиска, если данные противоречивы или чего-то не хватает.

## LLM-слой и веб-чат

Откройте <http://localhost:8000/chat> после `make up` и `make index`.

Как устроен ход ответа:

1. **Query analyzer** `qwen2.5:7b` нормализует запрос и решает, нужен ли RAG, веб или уточнение.
2. Для ясного вопроса выполняется предварительный `search_knowledge` по нормализованному запросу; для сравнений с другими языками/библиотеками используется `web_search`.
3. **Ведущая модель** `qwen3:1.7b` с thinking и tools получает системный промпт, историю и найденный контекст. Она может сделать до `LLM_AGENT_MAX_STEPS` шагов и вызвать `search_knowledge`, `web_search` или `request_clarification`.
4. Затем **редактор** `qwen2.5:7b` без thinking получает вопрос, выжимку и найденные фрагменты и оформляет финальный Markdown-ответ.
5. Если использовались инструменты (RAG или web), **eval-модель** `qwen3:1.7b` в JSON-режиме сверяет факты с найденными фрагментами и возвращает `grounded`, `confidence`, `unsupported_claims`, `reason`.
6. Если ведущая модель **не использовала инструменты** (свободный ответ, приветствие), eval **не запускается** — ответ отдаётся как есть.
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

Модели настраиваются через `LLM_LEAD_MODEL`, `LLM_FORMATTER_MODEL`, `EVAL_MODEL` и переменные `LLM_*` / `EVAL_*` в `.env`. Для локального профиля используется `LLM_PROVIDER=ollama` и native API Ollama с `num_ctx=16384`; для облачного — `LLM_PROVIDER=openai`. Reasoning виден, если модель его возвращает.

## Память диалога (Redis)

История хранится на сервере, клиент больше не обязан присылать всю переписку.

- `POST /api/chat` и `POST /api/chat/stream` принимают `{ "session_id": "...", "message": "..." }`.
- Если `session_id` нет, сервер создаёт новый; ID возвращается в заголовке `X-Session-ID` и в событии `session`.
- Сообщения хранятся в Redis-списке, метаданные и summary — в hash; TTL обновляется при каждом обращении.
- После `SESSION_SUMMARY_TRIGGER` сообщений старые сжимаются моделью `qwen3:1.7b` в summary, а в Redis остаются последние `SESSION_KEEP_RECENT`.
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
