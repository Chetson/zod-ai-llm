from __future__ import annotations

from pathlib import Path


def find_project_root(start: Path | None = None) -> Path:
    """Ищет корень проекта вверх от текущего каталога.

    В Docker это /app, локально — каталог репозитория. Установленный пакет
    лежит в site-packages, поэтому путь нельзя вычислять от ``__file__``.
    """
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "knowledge").is_dir() and (candidate / "pyproject.toml").is_file():
            return candidate
    return current


PROJECT_ROOT = find_project_root()
