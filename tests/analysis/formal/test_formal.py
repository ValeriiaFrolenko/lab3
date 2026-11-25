import json
from pathlib import Path

import openpyxl
import pytest

from geosolver.analysis.formal.analyzer import FormalAnalyzer
from geosolver.errors import FormalSemanticError, FormalSyntaxError
from geosolver.facts import Equation, Quantity, Reference
from geosolver.preprocessing.preprocessor import Preprocessor

CASES = json.loads((Path(__file__).parent / "formal_cases.json").read_text(encoding="utf-8"))
BANK_FILE = Path(__file__).resolve().parents[3] / "bank" / "bank.xlsx"
ENTITY_PATTERN = r"ENT\d+"
EXPECTED_RECORDS_IN_BANK = {1: 2, 2: 1, 3: 1, 4: 2, 5: 3, 6: 2, 9: 1}


def term(encoded):
    if encoded[0] == "quantity":
        return Quantity(float(encoded[1]), encoded[2])
    return Reference(encoded[0], encoded[1])


def equation(encoded):
    return Equation(tuple(term(t) for t in encoded["lhs"]), tuple(term(t) for t in encoded["rhs"]))


@pytest.fixture(scope="module")
def analyzer():
    return FormalAnalyzer(entity_pattern=ENTITY_PATTERN)


@pytest.mark.parametrize("case", CASES, ids=[case["rule"] for case in CASES])
def test_case(analyzer, case):
    result = analyzer.analyze(case["text"], case["entities"])
    assert result.text == case["expected_text"]
    assert result.equations == {marker: equation(value) for marker, value in case["expected_equations"].items()}


def test_number_without_unit(analyzer):
    result = analyzer.analyze("ENT1 = 5.5", {"ENT1": "AB"})
    assert result.equations["REC1"] == Equation((Reference("segment", "AB"),), (Quantity(5.5, None),))


@pytest.mark.parametrize("text", ["ENT1 = = 3", "ENT1 + = 3", "ENT1 =", "= ENT1"])
def test_syntax_error(analyzer, text):
    with pytest.raises(FormalSyntaxError):
        analyzer.analyze(text, {"ENT1": "AB"})


@pytest.mark.parametrize("text, entities", [
    ("ENT1 = 3", {"ENT1": "A"}),
    ("\u2220ENT1 = 3", {"ENT1": "AB"}),
    ("ENT9 = 3", {}),
])
def test_semantic_error(analyzer, text, entities):
    with pytest.raises(FormalSemanticError):
        analyzer.analyze(text, entities)


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_bank_records_are_found_and_cut_out(analyzer):
    preprocessor = Preprocessor()
    sheet = openpyxl.load_workbook(BANK_FILE, read_only=True).worksheets[0]
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not row[1]:
            continue
        preprocessed = preprocessor.process(str(row[1]))
        result = analyzer.analyze(preprocessed.text, preprocessed.entities)
        assert len(result.equations) == EXPECTED_RECORDS_IN_BANK.get(row[0], 0), f"task {row[0]}"
        assert not any(symbol in result.text for symbol in "=+\u2220"), f"task {row[0]}: {result.text}"
