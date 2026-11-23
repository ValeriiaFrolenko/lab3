import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import truststore

truststore.inject_into_ssl()

BASE_URL = "https://lindat.mff.cuni.cz/services/udpipe/api"
TIMEOUT_SECONDS = 60
MODEL = "uk"


class UDPipeError(Exception):
    pass


class UDPipeClient:
    """Text -> CoNLL-U via the UDPipe 2 REST service. The service picks the latest model for the language code.
    Responses are cached in files keyed by the requested model and the text hash."""

    def __init__(self, model: str = MODEL, cache_dir: str = "data/cache"):
        self.model = model
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def conllu(self, text: str) -> str:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        cache_file = self.cache_dir / f"{self.model}__{digest}.conllu"
        if cache_file.exists():
            return cache_file.read_text(encoding="utf-8")
        result = self._request(text)
        cache_file.write_text(result, encoding="utf-8")
        return result

    def _request(self, text: str) -> str:
        payload = urllib.parse.urlencode({
            "data": text,
            "model": self.model,
            "tokenizer": "",
            "tagger": "",
            "parser": "",
        }).encode("utf-8")
        try:
            with urllib.request.urlopen(f"{BASE_URL}/process", data=payload,
                                        timeout=TIMEOUT_SECONDS) as response:
                return json.load(response)["result"]
        except urllib.error.URLError as error:
            raise UDPipeError(f"UDPipe request failed: {error}") from error