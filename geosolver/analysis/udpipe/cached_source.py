import hashlib
from pathlib import Path

from geosolver.analysis.udpipe.source import ConlluSource


class CachedConlluSource(ConlluSource):
    """Keeps every answer of another source in a file, so repeated runs and tests need no network."""

    def __init__(self, inner: ConlluSource, cache_dir: Path):
        self._inner = inner
        self._cache_dir = Path(cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    @property
    def identity(self) -> str:
        return self._inner.identity

    def conllu(self, text: str) -> str:
        cache_file = self._cache_file(text)
        if cache_file.exists():
            return cache_file.read_text(encoding="utf-8")
        result = self._inner.conllu(text)
        cache_file.write_text(result, encoding="utf-8")
        return result

    def _cache_file(self, text: str) -> Path:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        return self._cache_dir / f"{self.identity}__{digest}.conllu"
