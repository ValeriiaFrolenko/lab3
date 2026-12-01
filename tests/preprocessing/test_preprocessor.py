import json
import re
from pathlib import Path

import openpyxl
import pytest

from geosolver.application.factory import ApplicationFactory
from tests.fakes import FakeConlluSource

CASES = json.loads((Path(__file__).parent / "preprocessing_cases.json").read_text(encoding="utf-8"))
BANK_FILE = Path(__file__).resolve().parents[2] / "bank" / "tasks.xlsx"
FORBIDDEN_SYMBOLS = re.compile(r"[△Δ∆▲°º˚]")


@pytest.fixture(scope="module")
def preprocessing():
    return ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("preprocessing")


@pytest.mark.parametrize("case", CASES, ids=[case["rule"] for case in CASES])
def test_rule(preprocessing, case):
    state = preprocessing.run(case["input"])
    assert state.text == case["expected_text"]
    assert state.entities.names == case["expected_entities"]


def test_idempotent_on_output(preprocessing):
    first = preprocessing.run(CASES[0]["input"])
    assert preprocessing.run(first.text).text == first.text


def test_raw_text_is_kept(preprocessing):
    assert preprocessing.run(CASES[0]["input"]).raw_text == CASES[0]["input"]


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_bank_has_no_raw_symbols_left(preprocessing):
    sheet = openpyxl.load_workbook(BANK_FILE, read_only=True).worksheets[0]
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if row[1]:
            text = preprocessing.run(str(row[1])).text
            assert not FORBIDDEN_SYMBOLS.search(text), f"task {row[0]}: {text}"
