from geosolver.analysis.udpipe.cached_source import CachedConlluSource
from tests.fakes import FakeConlluSource


def test_second_request_is_served_from_the_cache(tmp_path):
    inner = FakeConlluSource()
    source = CachedConlluSource(inner, tmp_path)
    assert source.conllu("text") == source.conllu("text")
    assert inner.calls == 1


def test_cache_file_name_contains_the_model_identity(tmp_path):
    CachedConlluSource(FakeConlluSource(), tmp_path).conllu("text")
    assert [file.name.split("__")[0] for file in tmp_path.iterdir()] == ["fake"]


def test_different_texts_are_cached_separately(tmp_path):
    inner = FakeConlluSource()
    source = CachedConlluSource(inner, tmp_path)
    source.conllu("one")
    source.conllu("two")
    assert inner.calls == 2
