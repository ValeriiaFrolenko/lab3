"""Тести джерел розмітки UDPipe.

Перевіряють, що сервіс, який підмінив модель, не проходить як успіх, що назва моделі в
налаштуваннях задана точною (інакше вона непомітно поповзе на новішу), і що снапшот відповідає
без звертання до іншого джерела, але сам при цьому не змінюється.
"""

import io
import json
import re

import pytest

from geosolver.analysis.udpipe.cached_source import CachedConlluSource
from geosolver.analysis.udpipe.rest_source import RestUDPipeSource
from geosolver.analysis.udpipe.settings import UDPipeSettings
from geosolver.analysis.udpipe.snapshot_source import SnapshotConlluSource
from geosolver.errors import UDPipeError
from tests.fakes import FakeConlluSource
from tests.temporary import folder  # noqa: F401 — фікстура тимчасового каталогу


def source_answering_with(monkeypatch, model):
    """Джерело, за яке сервіс відповідає заданою моделлю."""
    body = json.dumps({"model": model, "result": "markup"}).encode("utf-8")
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: io.BytesIO(body))
    return RestUDPipeSource(UDPipeSettings("http://udpipe.test", "model-1"))


def test_configured_model_is_accepted(monkeypatch):
    assert source_answering_with(monkeypatch, "model-1").conllu("text") == "markup"


def test_other_model_is_rejected(monkeypatch):
    with pytest.raises(UDPipeError, match="model-2"):
        source_answering_with(monkeypatch, "model-2").conllu("text")


def test_default_settings_name_an_exact_model():
    """Повна назва моделі закінчується датою випуску: «uk» або префікс поповзли б на новіші моделі."""
    assert re.fullmatch(r"[a-z_]+-[a-z0-9_]+-ud-\d+\.\d+-\d{6}", UDPipeSettings.load().model)


def test_snapshot_answers_without_the_fallback(folder):
    CachedConlluSource(FakeConlluSource(), folder).conllu("text")
    fallback = FakeConlluSource()
    assert "text" in SnapshotConlluSource(fallback, folder).conllu("text")
    assert fallback.calls == 0


def test_snapshot_is_not_changed_by_unknown_texts(folder):
    """Снапшот призначений лише для читання: текст, якого в ньому немає, не потрапляє туди мовчки."""
    fallback = FakeConlluSource()
    SnapshotConlluSource(fallback, folder).conllu("new text")
    assert fallback.calls == 1
    assert list(folder.iterdir()) == []
