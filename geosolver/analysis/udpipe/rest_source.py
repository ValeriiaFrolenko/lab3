"""Джерело розмітки, що звертається до сервісу UDPipe 2 через HTTP.

Відповідь сервісу містить назву моделі; якщо вона не збігається з налаштованою, це помилка —
інакше можна було б непомітно отримати розмітку іншою моделлю.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

import truststore

from geosolver.analysis.udpipe.settings import UDPipeSettings
from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.errors import UDPipeError


class RestUDPipeSource(ConlluSource):
    """Сервіс UDPipe 2 (LINDAT)."""

    def __init__(self, settings: UDPipeSettings, timeout_seconds: int = 60):
        truststore.inject_into_ssl()
        self._settings = settings
        self._timeout = timeout_seconds

    @property
    def identity(self) -> str:
        return self._settings.model

    def conllu(self, text: str) -> str:
        """Розмітка тексту від сервісу."""
        answer = self._request(text)
        if answer.get("model") != self._settings.model:
            raise UDPipeError(
                f"UDPipe used model {answer.get('model')!r} instead of {self._settings.model!r}")
        return answer["result"]

    def _request(self, text: str) -> dict:
        """HTTP-запит до сервісу й розбір його відповіді."""
        payload = urllib.parse.urlencode({
            "data": text, "model": self._settings.model, "tokenizer": "", "tagger": "", "parser": "",
        }).encode("utf-8")
        url = f"{self._settings.url}/process"
        try:
            with urllib.request.urlopen(url, data=payload, timeout=self._timeout) as response:
                return json.load(response)
        except urllib.error.URLError as error:
            raise UDPipeError(f"UDPipe request failed: {error}") from error
