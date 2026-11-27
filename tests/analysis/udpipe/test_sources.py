import io
import json

import pytest

from geosolver.analysis.udpipe.cached_source import CachedConlluSource
from geosolver.analysis.udpipe.rest_source import RestUDPipeSource
from geosolver.analysis.udpipe.settings import UDPipeSettings
from geosolver.analysis.udpipe.snapshot_source import SnapshotConlluSource
from geosolver.errors import UDPipeError
from tests.fakes import FakeConlluSource


def source_answering_with(monkeypatch, model):
    body = json.dumps({"model": model, "result": "markup"}).encode("utf-8")
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: io.BytesIO(body))
    return RestUDPipeSource(UDPipeSettings("http://udpipe.test", "model-1"))


def test_configured_model_is_accepted(monkeypatch):
    assert source_answering_with(monkeypatch, "model-1").conllu("text") == "markup"


def test_other_model_is_rejected(monkeypatch):
    with pytest.raises(UDPipeError, match="model-2"):
        source_answering_with(monkeypatch, "model-2").conllu("text")


def test_default_settings_name_an_exact_model():
    assert UDPipeSettings.load().model == "ukrainian-iu-ud-2.12-230717"


def test_snapshot_answers_without_the_fallback(tmp_path):
    CachedConlluSource(FakeConlluSource(), tmp_path).conllu("text")
    fallback = FakeConlluSource()
    assert "text" in SnapshotConlluSource(fallback, tmp_path).conllu("text")
    assert fallback.calls == 0


def test_snapshot_is_not_changed_by_unknown_texts(tmp_path):
    fallback = FakeConlluSource()
    SnapshotConlluSource(fallback, tmp_path).conllu("new text")
    assert fallback.calls == 1
    assert list(tmp_path.iterdir()) == []
