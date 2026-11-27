import json
import urllib.error
import urllib.parse
import urllib.request

import truststore

from geosolver.analysis.udpipe.settings import UDPipeSettings
from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.errors import UDPipeError


class RestUDPipeSource(ConlluSource):
    """UDPipe 2 REST service."""

    def __init__(self, settings: UDPipeSettings, timeout_seconds: int = 60):
        truststore.inject_into_ssl()
        self._settings = settings
        self._timeout = timeout_seconds

    @property
    def identity(self) -> str:
        return self._settings.model

    def conllu(self, text: str) -> str:
        answer = self._request(text)
        if answer.get("model") != self._settings.model:
            raise UDPipeError(
                f"UDPipe used model {answer.get('model')!r} instead of {self._settings.model!r}")
        return answer["result"]

    def _request(self, text: str) -> dict:
        payload = urllib.parse.urlencode({
            "data": text, "model": self._settings.model, "tokenizer": "", "tagger": "", "parser": "",
        }).encode("utf-8")
        url = f"{self._settings.url}/process"
        try:
            with urllib.request.urlopen(url, data=payload, timeout=self._timeout) as response:
                return json.load(response)
        except urllib.error.URLError as error:
            raise UDPipeError(f"UDPipe request failed: {error}") from error
