from __future__ import annotations

import argparse
import asyncio
import inspect
import json
import logging
import sys
from dataclasses import asdict

from app.config import settings
from app.db import SessionFactory, engine
from app.embeddings import EmbeddingClient, EmbeddingError
from app.indexer import IndexReport, run_index
from app.schema import ensure_schema
from app.search import chunk_count, stats, vector_search

logger = logging.getLogger(__name__)


async def _init_db(recreate: bool) -> None:
    await ensure_schema(recreate=recreate)
    await engine.dispose()
    print("Схема готова" + (" (пересоздана)" if recreate else ""))


async def _index(args: argparse.Namespace) -> int:
    try:
        report = await run_index(
            settings,
            refresh=args.refresh,
            rebuild=args.rebuild,
            prune=not args.no_prune,
            dry_run=args.dry_run,
            limit=args.limit,
            batch_size=args.batch_size,
        )
    except EmbeddingError as exc:
        print(f"Ошибка эмбеддингов: {exc}", file=sys.stderr)
        return 2
    finally:
        await engine.dispose()

    if args.json:
        print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
    else:
        _print_report(report)
    return 0


def _print_report(report: IndexReport) -> None:
    mode = " (dry-run)" if report.dry_run else ""
    print(f"Индексация базы знаний{mode}")
    print(
        f"  чанков: {report.total_chunks}, документов: {report.total_documents}"
        + (", чанки пересобраны" if report.regenerated else "")
    )
    print(
        f"  добавлено: {report.added}, обновлено: {report.updated}, "
        f"без изменений: {report.skipped}"
    )
    print(
        f"  к эмбеддингу: {report.to_embed}, отправлено: {report.embedded}, "
        f"удалено: {report.pruned}"
    )
    print(f"  модель: {report.model} ({report.dimensions} измерений)")
    print(f"  время: {report.seconds} с")


async def _stats(args: argparse.Namespace) -> int:
    async with SessionFactory() as session:
        data = await stats(session)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, default=str))
    else:
        print(f"Чанков: {data['total_chunks']}")
        print(f"Документов: {data['total_documents']}")
        print(f"Модели: {', '.join(data['embedding_models']) or '—'}")
        print(f"Размерность: {data['embedding_dimensions']}")
        if data["by_category"]:
            print("По категориям:")
            for category, count in data["by_category"].items():
                print(f"  {category}: {count}")
        if data["last_updated"]:
            print(f"Обновлено: {data['last_updated']}")
    await engine.dispose()
    return 0


async def _search(args: argparse.Namespace) -> int:
    async with SessionFactory() as session:
        if await chunk_count(session) == 0:
            print("База пуста. Сначала выполните: zod-kb index --refresh")
            await engine.dispose()
            return 0

    client = EmbeddingClient()
    try:
        query_vector = await client.embed_query(args.query)
    except EmbeddingError as exc:
        print(f"Ошибка эмбеддингов: {exc}", file=sys.stderr)
        await engine.dispose()
        return 2
    finally:
        await client.aclose()

    async with SessionFactory() as session:
        hits = await vector_search(
            session,
            query_vector,
            limit=args.limit,
            category=args.category,
            source=args.source,
            min_similarity=args.min_similarity,
        )

    if args.json:
        print(
            json.dumps(
                [asdict(hit) for hit in hits],
                ensure_ascii=False,
                indent=2,
                default=str,
            )
        )
    else:
        if not hits:
            print("Ничего не найдено")
        for position, hit in enumerate(hits, 1):
            preview = " ".join(hit.content.split())
            if len(preview) > 240:
                preview = preview[:240] + "…"
            print(
                f"{position}. {hit.similarity:.3f}  {hit.section}\n"
                f"   {hit.document_path} · {hit.id}\n"
                f"   {preview}\n"
            )

    await engine.dispose()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zod-kb",
        description="Управление векторной базой документации Zod.",
    )
    parser.add_argument(
        "--version", action="version", version="zod-kb 0.1.0"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser(
        "init-db", help="создать расширение, таблицы и HNSW-индекс"
    )
    init_parser.add_argument(
        "--recreate",
        action="store_true",
        help="удалить таблицы chunks/app_meta и создать заново",
    )
    init_parser.set_defaults(func=lambda args: _init_db(args.recreate))

    index_parser = subparsers.add_parser(
        "index", help="пересобрать чанки и обновить изменившиеся эмбеддинги"
    )
    index_parser.add_argument(
        "--refresh",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="пересобрать build/chunks.jsonl из knowledge/",
    )
    index_parser.add_argument(
        "--rebuild",
        action="store_true",
        help="удалить все векторы и заново проиндексировать всё",
    )
    index_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="только показать, что будет обновлено",
    )
    index_parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="обработать только первые N чанков (для проверки)",
    )
    index_parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="размер батча для embeddings API",
    )
    index_parser.add_argument(
        "--no-prune",
        action="store_true",
        help="не удалять из БД чанки, которых больше нет в файле",
    )
    index_parser.add_argument(
        "--json", action="store_true", help="вывести отчёт в JSON"
    )
    index_parser.set_defaults(func=_index)

    stats_parser = subparsers.add_parser("stats", help="статистика базы")
    stats_parser.add_argument("--json", action="store_true")
    stats_parser.set_defaults(func=_stats)

    search_parser = subparsers.add_parser("search", help="поиск по базе")
    search_parser.add_argument("query")
    search_parser.add_argument("--limit", type=int, default=10)
    search_parser.add_argument("--category")
    search_parser.add_argument("--source")
    search_parser.add_argument("--min-similarity", type=float)
    search_parser.add_argument("--json", action="store_true")
    search_parser.set_defaults(func=_search)

    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = args.func(args)
        if inspect.isawaitable(result):
            result = asyncio.run(result)
        return int(result or 0)
    except EmbeddingError as exc:
        print(f"Ошибка эмбеддингов: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
