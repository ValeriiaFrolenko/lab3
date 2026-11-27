import hashlib
from pathlib import Path


class ConlluFileStore:
    """Directory of CoNLL-U files, one per pair of model and text."""

    def __init__(self, directory: Path):
        self._directory = Path(directory)

    def read(self, identity: str, text: str) -> str | None:
        path = self._path(identity, text)
        return path.read_text(encoding="utf-8") if path.exists() else None

    def write(self, identity: str, text: str, conllu: str) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        self._path(identity, text).write_text(conllu, encoding="utf-8")

    def _path(self, identity: str, text: str) -> Path:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        return self._directory / f"{identity}__{digest}.conllu"
