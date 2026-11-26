import json
import urllib.error
import urllib.parse
import urllib.request

import truststore

from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.errors import UDPipeError


class RestUDPipeSource(ConlluSource):
    """UDPipe 2 REST service. A language code as the model name makes the service choose its latest model."""

    BASE_URL = "https://lindat.mff.cuni.cz/services/udpipe/api"

    def __init__(self, model: str = "uk", timeout_seconds: int = 60):
        truststore.inject_into_ssl()
        self._model = model
        self._timeout = timeout_seconds

    @property
    def identity(self) -> str:
        return self._model

    def conllu(self, text: str) -> str:
        payload = urllib.parse.urlencode({
            "data": text, "model": self._model, "tokenizer": "", "tagger": "", "parser": "",
        }).encode("utf-8")
        try:
            with urllib.request.urlopen(f"{self.BASE_URL}/process", data=payload, timeout=self._timeout) as response:
                return json.load(response)["result"]
        except urllib.error.URLError as error:
            raise UDPipeError(f"UDPipe request failed: {error}") from error
