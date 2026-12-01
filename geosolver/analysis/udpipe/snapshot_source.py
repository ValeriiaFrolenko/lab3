"""Джерело розмітки, що читає закомічений снапшот.

`SnapshotConlluSource` спершу шукає розмітку серед закомічених файлів, тож більшість прогонів не
потребує мережі. До іншого джерела (зазвичай кешу поверх сервісу) звертається лише за текстами,
яких у снапшоті немає.
"""

from pathlib import Path

from geosolver.analysis.udpipe.file_store import ConlluFileStore
from geosolver.analysis.udpipe.source import ConlluSource


class SnapshotConlluSource(ConlluSource):
    """Читає закомічену розмітку; по решту звертається до іншого джерела."""

    def __init__(self, fallback: ConlluSource, snapshot_dir: Path):
        self._fallback = fallback
        self._store = ConlluFileStore(snapshot_dir)

    @property
    def identity(self) -> str:
        return self._fallback.identity

    def conllu(self, text: str) -> str:
        """Розмітка із снапшоту, інакше — від іншого джерела."""
        stored = self._store.read(self.identity, text)
        return self._fallback.conllu(text) if stored is None else stored
