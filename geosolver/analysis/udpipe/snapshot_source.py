from pathlib import Path

from geosolver.analysis.udpipe.file_store import ConlluFileStore
from geosolver.analysis.udpipe.source import ConlluSource


class SnapshotConlluSource(ConlluSource):
    """Reads markup committed to the repository; asks another source only for texts it does not have."""

    def __init__(self, fallback: ConlluSource, snapshot_dir: Path):
        self._fallback = fallback
        self._store = ConlluFileStore(snapshot_dir)

    @property
    def identity(self) -> str:
        return self._fallback.identity

    def conllu(self, text: str) -> str:
        stored = self._store.read(self.identity, text)
        return self._fallback.conllu(text) if stored is None else stored
