#!/usr/bin/env python3
"""Нарезка базы знаний на чанки, готовые для эмбеддингов.

Использование:
    python3 scripts/chunk_docs.py                       # build/chunks.jsonl
    python3 scripts/chunk_docs.py --max-chars 1800 --overlap 200
    python3 scripts/chunk_docs.py --out build/chunks.jsonl

Формат выхода — JSONL, по одному объекту на чанк:
    {"id": "...", "text": "...", "title": "...", "section": "...",
     "category": "...", "source": "...", "path": "...", "ordinal": 1}
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE = ROOT / "knowledge"


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" not in line or line.startswith(" "):
            continue
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip().strip('"')
    return meta, text[end + 5 :]


def iter_sections(body: str) -> list[tuple[list[str], str]]:
    """Возвращает (иерархия заголовков, текст раздела)."""
    sections: list[tuple[list[str], str]] = []
    stack: list[tuple[int, str]] = []
    current: list[str] = []
    current_heading = ""
    in_code = False

    for line in body.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        if not in_code:
            match = re.match(r"^(#{2,4})\s+(.+)$", line)
            if match:
                if current_heading or current:
                    sections.append(([h for _, h in stack], "\n".join(current).strip()))
                level = len(match.group(1))
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, match.group(2).strip()))
                current_heading = match.group(2).strip()
                current = [line]
                continue
        current.append(line)

    if current_heading or current:
        sections.append(([h for _, h in stack], "\n".join(current).strip()))
    return [(hierarchy, text) for hierarchy, text in sections if text.strip()]


def is_code_block(text: str) -> bool:
    stripped = text.lstrip()
    return stripped.startswith("```")


def split_paragraph_by_lines(paragraph: str, max_chars: int) -> list[str]:
    """Дробит длинный абзац/список/таблицу по строкам, не разрывая строки."""
    pieces: list[str] = []
    current = ""
    for line in paragraph.splitlines():
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            pieces.append(current)
            current = line
    if current:
        pieces.append(current)
    return pieces


def split_long(text: str, max_chars: int, overlap: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]

    paragraphs: list[str] = []
    buffer: list[str] = []
    in_code = False
    for line in text.splitlines():
        if line.lstrip().startswith("```") and len(line) - len(line.lstrip()) <= 3:
            in_code = not in_code
        buffer.append(line)
        if not in_code and not line.strip():
            paragraphs.append("\n".join(buffer).strip())
            buffer = []
    if buffer:
        paragraphs.append("\n".join(buffer).strip())

    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if is_code_block(paragraph):
            pieces = [paragraph]  # блок кода не разрываем
        elif len(paragraph) <= max_chars:
            pieces = [paragraph]
        else:
            pieces = split_paragraph_by_lines(paragraph, max_chars)

        for piece in pieces:
            candidate = f"{current}\n\n{piece}".strip() if current else piece
            if len(candidate) <= max_chars:
                current = candidate
                continue
            if current:
                chunks.append(current)
                tail = current[-overlap:] if overlap else ""
                current = f"{tail}\n\n{piece}".strip() if tail and not is_code_block(piece) else piece
            else:
                chunks.append(piece)
                current = ""
    if current:
        chunks.append(current)
    return chunks


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-chars", type=int, default=1500)
    parser.add_argument("--overlap", type=int, default=150)
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "chunks.jsonl")
    args = parser.parse_args()

    files = sorted(
        p for p in KNOWLEDGE.rglob("*.md") if p.name != "README.md"
    )
    if not files:
        raise SystemExit("В knowledge/ нет .md файлов")

    out_path: Path = args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    total = 0
    with out_path.open("w", encoding="utf-8") as out:
        for path in files:
            meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
            title = meta.get("title", path.stem)
            category = meta.get("category", "")
            source = meta.get("source", "")
            rel = str(path.relative_to(ROOT))
            ordinal = 0
            for hierarchy, section_text in iter_sections(body):
                section = " › ".join(hierarchy) if hierarchy else title
                for piece in split_long(section_text, args.max_chars, args.overlap):
                    ordinal += 1
                    digest = hashlib.sha1(
                        f"{rel}:{ordinal}:{piece[:120]}".encode()
                    ).hexdigest()[:12]
                    prefix = f"Документ: {title}. Раздел: {section}."
                    if source:
                        prefix += f" Источник: {source}."
                    chunk = {
                        "id": f"{path.stem}-{ordinal:03d}-{digest}",
                        "text": f"{prefix}\n\n{piece}",
                        "title": title,
                        "section": section,
                        "category": category,
                        "source": source,
                        "path": rel,
                        "ordinal": ordinal,
                    }
                    out.write(json.dumps(chunk, ensure_ascii=False) + "\n")
                    total += 1

    print(f"Чанков: {total}; файл: {out_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
