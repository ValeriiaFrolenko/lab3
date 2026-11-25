import json
import re
from pathlib import Path

import openpyxl
import pytest

from geosolver.preprocessing.preprocessor import Preprocessor

CASES = json.loads((Path(__file__).parent / "preprocessing_cases.json").read_text(encoding="utf-8"))
BANK_FILE = Path(__file__).resolve().parents[2] / "bank" / "bank.xlsx"
FORBIDDEN_SYMBOLS = re.compile(r"[△Δ°º]")


@pytest.fixture(scope="module")
def preprocessor():
    return Preprocessor()


@pytest.mark.parametrize("case", CASES, ids=[case["rule"] for case in CASES])
def test_rule(preprocessor, case):
    result = preprocessor.process(case["input"])
    assert result.text == case["expected_text"]
    assert result.entities == case["expected_entities"]


def test_idempotent_on_output(preprocessor):
    first = preprocessor.process(CASES[0]["input"])
    second = preprocessor.process(first.text)
    assert second.text == first.text


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_bank_has_no_raw_symbols_left(preprocessor):
    rules = preprocessor.rules
    sheet = openpyxl.load_workbook(BANK_FILE, read_only=True).worksheets[0]
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not row[1]:
            continue
        text = preprocessor.process(str(row[1])).text
        assert not FORBIDDEN_SYMBOLS.search(text), f"task {row[0]}: {text}"
        assert not any(phrase.pattern.search(text) for phrase in rules.service_phrases), f"task {row[0]}: {text}"
        names = rules.homoglyph_multi.findall(text)
        assert all(name.isascii() for name in names), f"task {row[0]}: {text}"