"""Тимчасовий каталог для тестів.

Тести, яким потрібно щось записати (кеш розмітки, файл банку, звіт прогону), не мають лишати по
собі файлів і не мають залежати від того, який каталог система вважає тимчасовим. Тому каталог
створюється поруч із проєктом, у `tmp`, і видаляється після тесту.
"""

import shutil
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TMP_ROOT = ROOT / "tmp"


@pytest.fixture
def folder():
    """Порожній каталог, який зникає разом із тестом."""
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    path = Path(tempfile.mkdtemp(prefix="test-", dir=TMP_ROOT))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)
