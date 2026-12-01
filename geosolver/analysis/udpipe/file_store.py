"""Кеш розмітки на диску.

`ConlluFileStore` зберігає одну розмітку в один файл, назва якого містить модель і sha256 тексту.
Швидкість звертань не залежить від кількості файлів, а різні моделі ніколи не змішуються.
"""

import hashlib
from pathlib import Path


class ConlluFileStore:
    """Каталог файлів CoNLL-U, по одному на пару «модель + текст»."""

    def __init__(self, directory: Path):
        self._directory = Path(directory)

    def read(self, identity: str, text: str) -> str | None:
        """Розмітка з диска, або None, якщо її там немає."""
        path = self._path(identity, text)
        return path.read_text(encoding="utf-8") if path.exists() else None

    def write(self, identity: str, text: str, conllu: str) -> None:
        """Зберігає розмітку, створюючи каталог за потреби."""
        self._directory.mkdir(parents=True, exist_ok=True)
        self._path(identity, text).write_text(conllu, encoding="utf-8")

    def _path(self, identity: str, text: str) -> Path:
        """Шлях до файлу: модель і перші 16 символів хешу тексту."""
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        return self._directory / f"{identity}__{digest}.conllu"
