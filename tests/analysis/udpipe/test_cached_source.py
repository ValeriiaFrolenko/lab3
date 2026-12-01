"""Тести кешу розмітки на диску.

Перевіряють, що повторний текст обслуговується з кешу без звертання до джерела, що назва файлу
містить модель (результати різних моделей не змішуються) і що різні тексти кешуються окремо.
"""

from geosolver.analysis.udpipe.cached_source import CachedConlluSource
from tests.fakes import FakeConlluSource
from tests.temporary import folder  # noqa: F401 — фікстура тимчасового каталогу


def test_second_request_is_served_from_the_cache(folder):
    inner = FakeConlluSource()
    source = CachedConlluSource(inner, folder)
    assert source.conllu("text") == source.conllu("text")
    assert inner.calls == 1


def test_cache_file_name_contains_the_model_identity(folder):
    CachedConlluSource(FakeConlluSource(), folder).conllu("text")
    assert [file.name.split("__")[0] for file in folder.iterdir()] == ["fake"]


def test_different_texts_are_cached_separately(folder):
    inner = FakeConlluSource()
    source = CachedConlluSource(inner, folder)
    source.conllu("one")
    source.conllu("two")
    assert inner.calls == 2
