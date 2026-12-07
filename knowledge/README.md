# База знаний: документация Zod 4

Перевод официальной документации [Zod](https://zod.dev) на русский язык, подготовленный для нарезки на чанки и построения эмбеддингов (RAG).

- Источник: <https://zod.dev>, репозиторий документации — <https://github.com/colinhacks/zod/tree/main/packages/docs/content>
- Версия документации: актуальная ветка `main` на 7 декабря 2026 года
- Язык текста: русский; код, имена API, типы и URL — без изменений
- Лицензия оригинала: MIT, © Colin McDonnell

> Перевод выполнен с помощью ИИ и вычитан вручную. При расхождениях ориентируйтесь на оригинал по ссылке `source` в каждом файле.

## Структура

```
knowledge/
├── 01-getting-started/   # введение, базовое использование, экосистема
├── 02-api/               # справочник API, разбит по темам
├── 03-errors/            # настройка и форматирование ошибок
├── 04-integrations/      # метаданные, JSON Schema, кодеки, AOT-компиляция
├── 05-v4/                # release notes, миграция с Zod 3, версионирование
├── 06-packages/          # пакеты zod, zod/mini, zod/core
└── 07-blog/              # статьи блога о релизах и внутренностях
```

| Каталог | Файлы |
|---|---|
| `01-getting-started` | `index.md`, `basics.md`, `ecosystem.md`, `library-authors.md` |
| `02-api` | 15 тематических файлов: примитивы, строки, числа и даты, enum, optional/nullable, объекты, массивы и кортежи, объединения, коллекции, refinements, кодеки и transforms, defaults/catch, branded/readonly, функции, соответствие типам |
| `03-errors` | `customization.md`, `formatting.md` |
| `04-integrations` | `metadata.md`, `json-schema.md`, `codecs.md`, `compile.md` |
| `05-v4` | `release-notes.md`, `migration.md`, `versioning.md` |
| `06-packages` | `zod.md`, `mini.md`, `core.md` |
| `07-blog` | 8 файлов: релизы 4.5 и 4.6 (основная часть и bugfix-часть), статьи о компиляции, памяти и внутренностях |

Всего: **39 документов**, около **514 КБ** Markdown. При настройках по умолчанию скрипт нарезки даёт **487 чанков** (средняя длина — около 930 символов).

Каждый файл начинается с YAML-frontmatter:

```yaml
---
title: "Название раздела"
description: "Краткое описание"
source: "https://zod.dev/..."
category: "api"
tags: [zod, api, ...]
---
```

Метаданные используются для фильтрации поиска и добавляются в текст чанка при индексации.

## Подготовка эмбеддингов

1. Собрать/обновить манифест (проверяет файлы и пишет `knowledge/manifest.json`):

   ```sh
   python3 scripts/build_manifest.py
   ```

2. Нарезать документы на чанки по заголовкам с сохранением блоков кода:

   ```sh
   python3 scripts/chunk_docs.py --max-chars 1500 --overlap 150
   ```

   Результат — `build/chunks.jsonl`, по одному JSON-объекту на строку:

   ```json
   {
     "id": "06-objects-003-1a2b3c4d5e6f",
     "text": "Документ: Объекты и рекурсивные объекты. Раздел: Объекты › .extend(). Источник: https://zod.dev/api#extend\n\n...",
     "title": "Объекты и рекурсивные объекты",
     "section": "Объекты › .extend()",
     "category": "api",
     "source": "https://zod.dev/api#extend",
     "path": "knowledge/02-api/06-objects.md",
     "ordinal": 3
   }
   ```

3. Для эмбеддингов рекомендуется:
   - модель с поддержкой русского языка (например, `intfloat/multilingual-e5-large`, `BAAI/bge-m3` или облачная multilingual-модель);
   - хранить `id`, `category`, `source`, `path` в payload/metadata векторного индекса;
   - при поиске возвращать `text` и `source`, чтобы можно было дать ссылку на оригинал;
   - для API-справочника фильтровать по `category = "api"`, для гайдов — по остальным категориям.

## Исходники и перевод

- Оригинальные MDX-файлы: `sources/zod-v4-mdx/` (не предназначены для индексации).
- Правила перевода и конвертации MDX → Markdown: `sources/TRANSLATION_GUIDE.md`.
- Перевод выполнен с сохранением структуры, примеров кода, предупреждений и ограничений оригинала. Комментарии внутри кода оставлены на английском для точного соответствия исходнику.

## Обновление

```sh
# скачать свежие MDX (пример)
curl -fsSL https://raw.githubusercontent.com/colinhacks/zod/main/packages/docs/content/api.mdx \
  -o sources/zod-v4-mdx/api.mdx

# после обновления переводов пересобрать манифест и чанки
python3 scripts/build_manifest.py
python3 scripts/chunk_docs.py
```
