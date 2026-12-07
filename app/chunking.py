"""Нарезка русскоязычной базы знаний Zod на чанки для эмбеддингов.

Модуль не зависит от FastAPI и БД: его можно запускать отдельно как
``python -m app.chunking`` или через тонкую обёртку ``scripts/chunk_docs.py``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections.abc import Iterator
from pathlib import Path

from app.paths import PROJECT_ROOT

KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"
DEFAULT_CHUNKS_PATH = PROJECT_ROOT / "build" / "chunks.jsonl"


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


def is_fence(line: str) -> bool:
    stripped = line.lstrip(" \t")
    return stripped.startswith("```") and len(line) - len(stripped) <= 3


def iter_sections(body: str) -> list[tuple[list[str], str]]:
    """Возвращает (иерархия заголовков, текст раздела)."""
    sections: list[tuple[list[str], str]] = []
    stack: list[tuple[int, str]] = []
    current: list[str] = []
    current_heading = ""
    in_code = False

    for line in body.splitlines():
        if is_fence(line):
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
        if is_fence(line):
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
                current = (
                    f"{tail}\n\n{piece}".strip()
                    if tail and not is_code_block(piece)
                    else piece
                )
            else:
                chunks.append(piece)
                current = ""
    if current:
        chunks.append(current)
    return chunks


def _relative(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def iter_chunks(
    knowledge_dir: Path = KNOWLEDGE_DIR,
    *,
    max_chars: int = 1500,
    overlap: int = 150,
) -> Iterator[dict[str, object]]:
    files = sorted(p for p in knowledge_dir.rglob("*.md") if p.name != "README.md")
    if not files:
        raise RuntimeError(f"В {knowledge_dir} не найдено ни одного .md файла")

    for path in files:
        meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
        title = meta.get("title", path.stem)
        category = meta.get("category", "")
        source = meta.get("source", "")
        rel = _relative(path, PROJECT_ROOT)
        ordinal = 0

        for hierarchy, section_text in iter_sections(body):
            section = " › ".join(hierarchy) if hierarchy else title
            for piece in split_long(section_text, max_chars, overlap):
                ordinal += 1
                prefix = f"Документ: {title}. Раздел: {section}."
                if source:
                    prefix += f" Источник: {source}."
                text = f"{prefix}\n\n{piece}"
                digest = hashlib.sha1(
                    f"{rel}:{ordinal}:{piece[:120]}".encode()
                ).hexdigest()[:12]
                yield {
                    "id": f"{path.stem}-{ordinal:03d}-{digest}",
                    "text": text,
                    "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    "title": title,
                    "section": section,
                    "category": category,
                    "source": source,
                    "path": rel,
                    "ordinal": ordinal,
                }


def write_chunks(
    out_path: Path = DEFAULT_CHUNKS_PATH,
    *,
    knowledge_dir: Path = KNOWLEDGE_DIR,
    max_chars: int = 1500,
    overlap: int = 150,
) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    count = 0
    with out_path.open("w", encoding="utf-8") as out:
        for chunk in iter_chunks(
            knowledge_dir, max_chars=max_chars, overlap=overlap
        ):
            chunk_id = str(chunk["id"])
            if chunk_id in seen:
                raise RuntimeError(f"Дублирующийся id чанка: {chunk_id}")
            seen.add(chunk_id)
            out.write(json.dumps(chunk, ensure_ascii=False) + "\n")
            count += 1
    return count


def chunks_stale(
    knowledge_dir: Path = KNOWLEDGE_DIR,
    chunks_path: Path = DEFAULT_CHUNKS_PATH,
) -> bool:
    if not chunks_path.exists():
        return True
    md_files = [p for p in knowledge_dir.rglob("*.md") if p.name != "README.md"]
    if not md_files:
        return True
    newest = max(p.stat().st_mtime for p in md_files)
    return newest > chunks_path.stat().st_mtime


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.chunking",
        description="Нарезает knowledge/*.md на JSONL-чанки для эмбеддингов.",
    )
    parser.add_argument("--max-chars", type=int, default=1500)
    parser.add_argument("--overlap", type=int, default=150)
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_CHUNKS_PATH,
        help=f"куда писать JSONL (по умолчанию {DEFAULT_CHUNKS_PATH})",
    )
    parser.add_argument(
        "--knowledge-dir",
        type=Path,
        default=KNOWLEDGE_DIR,
        help="каталог с Markdown-документами",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="только проверить, устарели ли чанки (код 0/1)",
    )
    args = parser.parse_args(argv)

    if args.check:
        stale = chunks_stale(args.knowledge_dir, args.out)
        print("устарели" if stale else "актуальны")
        return 1 if stale else 0

    count = write_chunks(
        args.out,
        knowledge_dir=args.knowledge_dir,
        max_chars=args.max_chars,
        overlap=args.overlap,
    )
    print(f"Чанков: {count}; файл: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
