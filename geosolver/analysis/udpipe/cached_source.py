"""Джерело розмітки, що запам'ятовує відповіді іншого джерела.

`CachedConlluSource` обгортає будь-яке джерело й записує кожну відповідь у каталог. Повторний
прогін того самого банку працює офлайн і не залежить від доступності сервісу.
"""

from pathlib import Path

from geosolver.analysis.udpipe.file_store import ConlluFileStore
from geosolver.analysis.udpipe.source import ConlluSource


class CachedConlluSource(ConlluSource):
    """Зберігає кожну відповідь іншого джерела у файлі."""

    def __init__(self, inner: ConlluSource, cache_dir: Path):
        self._inner = inner
        self._store = ConlluFileStore(cache_dir)

    @property
    def identity(self) -> str:
        return self._inner.identity

    def conllu(self, text: str) -> str:
        """Розмітка з кешу, а якщо її немає — від джерела, із записом у кеш."""
        result = self._store.read(self.identity, text)
        if result is None:
            result = self._inner.conllu(text)
            self._store.write(self.identity, text, result)
        return result
