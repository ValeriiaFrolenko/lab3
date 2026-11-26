import json
from pathlib import Path

import openpyxl
import pytest

from geosolver.analysis.formal.extractor import FormalRecordExtractor
from geosolver.errors import FormalSemanticError, FormalSyntaxError
from geosolver.application.factory import ApplicationFactory
from geosolver.model.entities import EntityTable
from geosolver.model.facts import Equation, Quantity, Reference
from tests.fakes import FakeConlluSource

CASES = json.loads((Path(__file__).parent / "formal_cases.json").read_text(encoding="utf-8"))
BANK_FILE = Path(__file__).resolve().parents[3] / "bank" / "bank.xlsx"
PLACEHOLDER_FORMAT = "ENT{index}"
EXPECTED_RECORDS_IN_BANK = {1: 2, 2: 1, 3: 1, 4: 2, 5: 3, 6: 2, 9: 1}


def term(encoded):
    if encoded[0] == "quantity":
        return Quantity(float(encoded[1]), encoded[2])
    return Reference(encoded[0], encoded[1])


def equation(encoded):
    return Equation(tuple(term(t) for t in encoded["lhs"]), tuple(term(t) for t in encoded["rhs"]))


def table(names: dict) -> EntityTable:
    return EntityTable(PLACEHOLDER_FORMAT, names)


@pytest.fixture(scope="module")
def extractor():
    return FormalRecordExtractor(entity_pattern=table({}).placeholder_pattern)


@pytest.mark.parametrize("case", CASES, ids=[case["rule"] for case in CASES])
def test_case(extractor, case):
    result = extractor.extract(case["text"], table(case["entities"]))
    assert result.text == case["expected_text"]
    assert result.equations == {marker: equation(value) for marker, value in case["expected_equations"].items()}


def test_number_without_unit(extractor):
    result = extractor.extract("ENT1 = 5.5", table({"ENT1": "AB"}))
    assert result.equations["REC1"] == Equation((Reference("segment", "AB"),), (Quantity(5.5, None),))


@pytest.mark.parametrize("text", ["ENT1 = = 3", "ENT1 + = 3", "ENT1 =", "= ENT1"])
def test_syntax_error(extractor, text):
    with pytest.raises(FormalSyntaxError):
        extractor.extract(text, table({"ENT1": "AB"}))


@pytest.mark.parametrize("text, entities", [
    ("ENT1 = 3", {"ENT1": "A"}),
    ("\u2220ENT1 = 3", {"ENT1": "AB"}),
    ("ENT9 = 3", {}),
])
def test_semantic_error(extractor, text, entities):
    with pytest.raises(FormalSemanticError):
        extractor.extract(text, table(entities))


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_bank_records_are_found_and_cut_out(extractor):
    preprocessing = ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("preprocessing")
    sheet = openpyxl.load_workbook(BANK_FILE, read_only=True).worksheets[0]
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not row[1]:
            continue
        preprocessed = preprocessing.run(str(row[1]))
        result = extractor.extract(preprocessed.text, preprocessed.entities)
        assert len(result.equations) == EXPECTED_RECORDS_IN_BANK.get(row[0], 0), f"task {row[0]}"
        assert not any(symbol in result.text for symbol in "=+\u2220"), f"task {row[0]}: {result.text}"
