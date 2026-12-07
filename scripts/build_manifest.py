#!/usr/bin/env python3
"""Проверка базы знаний и сборка manifest.json для эмбеддингов.

Использование:
    python3 scripts/build_manifest.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE = ROOT / "knowledge"
MANIFEST = KNOWLEDGE / "manifest.json"

REQUIRED_FIELDS = ("title", "description", "source", "category")
FORBIDDEN_OUTSIDE_CODE = (
    "{/*",
    "<Callout",
    "<Tabs",
    "<Tab ",
    "<Tab>",
    "<Accordion",
    "<ThemedImage",
    "<HeroLogo",
    "<Platinum",
    "<Gold",
    "<Silver",
    "<Bronze",
    "<BlogPill",
    "import {",
    "import *",
    "export function",
    "export const",
)


def split_frontmatter(text: str) -> tuple[dict[str, object], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    raw = text[4:end]
    body = text[end + 5 :]
    meta: dict[str, object] = {}
    current_list: str | None = None
    for line in raw.splitlines():
        if not line.strip():
            continue
        if line.startswith("  - ") and current_list:
            value = line[4:].strip().strip('"')
            cast = meta.setdefault(current_list, [])
            assert isinstance(cast, list)
            cast.append(value)
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if value == "":
            current_list = key
            meta[key] = []
        else:
            current_list = None
            meta[key] = value.strip('"')
    return meta, body


def scan(path: Path) -> tuple[dict[str, object], list[str]]:
    text = path.read_text(encoding="utf-8")
    meta, body = split_frontmatter(text)
    problems: list[str] = []

    for field in REQUIRED_FIELDS:
        if not meta.get(field):
            problems.append(f"нет поля frontmatter: {field}")

    lines = body.splitlines()
    in_code = False
    outside: list[str] = []
    fence_count = 0
    for line in lines:
        stripped = line.lstrip(" \t")
        indent = len(line) - len(stripped)
        if stripped.startswith("```") and indent <= 3:
            fence_count += 1
            in_code = not in_code
            continue
        if not in_code:
            outside.append(line)
    if in_code:
        problems.append("незакрытый блок кода")
    if fence_count % 2:
        problems.append(f"нечётное число ограждений кода: {fence_count}")

    prose = "\n".join(outside)
    for marker in FORBIDDEN_OUTSIDE_CODE:
        if marker in prose:
            problems.append(f"остаток MDX/JSX вне кода: {marker}")

    if not body.strip():
        problems.append("пустое тело файла")

    meta["path"] = str(path.relative_to(ROOT))
    meta["bytes"] = path.stat().st_size
    meta["lines"] = text.count("\n") + 1
    meta["code_blocks"] = fence_count // 2
    meta["headings"] = re.findall(r"^(#{1,4}) (.+)$", body, flags=re.MULTILINE)
    return meta, problems


def main() -> int:
    files = sorted(KNOWLEDGE.rglob("*.md"))
    if not files:
        print("Не найдено ни одного .md файла в knowledge/", file=sys.stderr)
        return 1

    entries = []
    failed = 0
    for path in files:
        if path.name == "README.md":
            continue
        meta, problems = scan(path)
        if problems:
            failed += 1
            print(f"✗ {path.relative_to(ROOT)}")
            for problem in problems:
                print(f"    - {problem}")
        entries.append(meta)

    manifest = {
        "name": "Zod v4 documentation (Russian)",
        "source": "https://zod.dev",
        "source_repository": "https://github.com/colinhacks/zod/tree/main/packages/docs/content",
        "language": "ru",
        "documents": entries,
        "total_documents": len(entries),
        "total_bytes": sum(int(e["bytes"]) for e in entries),
        "suggested_chunking": {
            "strategy": "markdown-headings",
            "max_chars": 1500,
            "overlap_chars": 150,
            "keep_code_blocks": True,
            "prepend_metadata": ["title", "category", "source"],
        },
    }
    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\nФайлов: {len(entries)}; байт: {manifest['total_bytes']}; manifest: {MANIFEST.relative_to(ROOT)}")
    if failed:
        print(f"Проблемных файлов: {failed}")
        return 1
    print("Проверка пройдена: MDX-остатков не найдено.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
