# zod-ai-llm

Русскоязычная база знаний по [Zod 4](https://zod.dev) для Agentic-RAG: переведённая документация, манифест и скрипты нарезки на чанки для эмбеддингов.

## Что внутри

```
knowledge/            # 39 Markdown-документов на русском
├── 01-getting-started/
├── 02-api/            # API-справочник, 15 тематических файлов
├── 03-errors/
├── 04-integrations/
├── 05-v4/
├── 06-packages/
├── 07-blog/
├── README.md          # навигация и инструкция по эмбеддингам
└── manifest.json      # манифест документов (генерируется)

sources/
├── zod-v4-mdx/        # оригинальные MDX-файлы документации
├── components/        # данные для страницы экосистемы
└── TRANSLATION_GUIDE.md

scripts/
├── fetch_sources.sh   # скачать/обновить оригиналы
├── build_manifest.py  # проверить базу и собрать manifest.json
└── chunk_docs.py      # нарезать документы на чанки

build/                 # генерируемые артефакты (в .gitignore)
```

## Быстрый старт

```sh
python3 scripts/build_manifest.py
python3 scripts/chunk_docs.py --max-chars 1500 --overlap 150
```

Результат — `build/chunks.jsonl`: по одному JSON-объекту на чанк с полями `id`, `text`, `title`, `section`, `category`, `source`, `path`, `ordinal`.

## Эмбеддинги

Для индексации можно использовать embedding-модели OpenCode Go, например `qwen3-embedding-8b`:

```sh
curl https://opencode.ai/inference/go/openai/v1/embeddings \
  -H "Authorization: Bearer $OPENCODE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen3-embedding-8b","input":["текст чанка"]}'
```

Документы и поисковые запросы нужно индексировать одной и той же моделью.

## Источники и лицензия

- Документация: <https://zod.dev>, репозиторий: <https://github.com/colinhacks/zod>
- Оригинал распространяется по лицензии MIT, © Colin McDonnell.
- Перевод выполнен с помощью ИИ и вычитан; при расхождениях ориентируйтесь на оригинал (поле `source` в каждом файле).
