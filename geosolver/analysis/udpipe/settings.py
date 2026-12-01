"""Налаштування сервісу UDPipe.

Адреса й назва моделі лежать у `resources/udpipe.json`. Модель задається точною назвою з датою
випуску (`ukrainian-iu-ud-2.17-251125`), а не префіксом на зразок «uk»: інакше після випуску
нової моделі результати непомітно змінилися б.
"""

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SETTINGS_FILE = Path(__file__).parent / "resources" / "udpipe.json"


@dataclass(frozen=True)
class UDPipeSettings:
    """Адреса сервісу й точна назва моделі."""

    url: str
    model: str

    @classmethod
    def load(cls, path: Path = DEFAULT_SETTINGS_FILE) -> "UDPipeSettings":
        """Читає налаштування з файлу."""
        return cls(**json.loads(Path(path).read_text(encoding="utf-8")))
