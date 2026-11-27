import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SETTINGS_FILE = Path(__file__).parent / "resources" / "udpipe.json"


@dataclass(frozen=True)
class UDPipeSettings:
    url: str
    model: str  # exact model name, so that results are reproducible

    @classmethod
    def load(cls, path: Path = DEFAULT_SETTINGS_FILE) -> "UDPipeSettings":
        return cls(**json.loads(Path(path).read_text(encoding="utf-8")))
