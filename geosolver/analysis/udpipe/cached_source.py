from pathlib import Path

from geosolver.analysis.udpipe.file_store import ConlluFileStore
from geosolver.analysis.udpipe.source import ConlluSource


class CachedConlluSource(ConlluSource):
    """Keeps every answer of another source in a file."""

    def __init__(self, inner: ConlluSource, cache_dir: Path):
        self._inner = inner
        self._store = ConlluFileStore(cache_dir)

    @property
    def identity(self) -> str:
        return self._inner.identity

    def conllu(self, text: str) -> str:
        result = self._store.read(self.identity, text)
        if result is None:
            result = self._inner.conllu(text)
            self._store.write(self.identity, text, result)
        return result
