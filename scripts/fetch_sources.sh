#!/usr/bin/env bash
# Скачивает оригинальные MDX-файлы документации Zod из репозитория colinhacks/zod.
# Использование: ./scripts/fetch_sources.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$ROOT/sources/zod-v4-mdx"
BASE="https://raw.githubusercontent.com/colinhacks/zod/main/packages/docs/content"

FILES=(
  index
  basics
  api
  error-customization
  error-formatting
  metadata
  json-schema
  codecs
  compile
  ecosystem
  library-authors
  packages/zod
  packages/mini
  packages/core
  v4/index
  v4/changelog
  v4/versioning
  blog/clerk-fellowship
  blog/how-a-zod-schema-class-is-built
  blog/introducing-z-compile
  blog/reducing-memory-footprint
  blog/zod-4-5
  blog/zod-4-6
)

mkdir -p "$DEST"
for file in "${FILES[@]}"; do
  mkdir -p "$DEST/$(dirname "$file")"
  echo "→ $file.mdx"
  curl -fsSL --retry 3 "$BASE/$file.mdx" -o "$DEST/$file.mdx"
done

# Данные для страницы экосистемы (таблицы библиотек).
mkdir -p "$ROOT/sources/components"
curl -fsSL --retry 3 \
  "https://raw.githubusercontent.com/colinhacks/zod/main/packages/docs/components/ecosystem.tsx" \
  -o "$ROOT/sources/components/ecosystem.tsx"

echo "Готово: $DEST"
