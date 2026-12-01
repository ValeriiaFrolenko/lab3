"""Вилучення формальних записів із тексту.

Формальний запис — це запис на зразок `AB = BC`, `S = 24 см²` або `AB : BC = 2 : 3`. Тест
перевіряє, що такі записи знайдено, перетворено на рівняння й замінено маркерами, а записи, які
не мають геометричного змісту, відхилено з поясненням.
"""

import json
from pathlib import Path

import pytest

from geosolver.application.factory import ApplicationFactory
from geosolver.errors import FormalSemanticError, FormalSyntaxError
from geosolver.model.entities import EntityTable
from geosolver.model.facts import Equation, Negated, Product, Quantity, Ratio, Reference, Root, Sum
from tests.fakes import FakeConlluSource

CASES = json.loads((Path(__file__).parent / "formal_cases.json").read_text(encoding="utf-8"))


def segment(name):
    return Reference("segment", name)


def angle(name):
    return Reference("angle", name)


def cm(value):
    return Quantity(float(value), "cm")


def deg(value):
    return Quantity(float(value), "deg")


def plain(value):
    return Quantity(float(value), None)


def term(encoded):
    if encoded[0] == "quantity":
        return Quantity(float(encoded[1]), encoded[2])
    return Reference(encoded[0], encoded[1])


def side(encoded):
    terms = tuple(term(item) for item in encoded)
    return terms[0] if len(terms) == 1 else Sum(terms)


def table(names: dict) -> EntityTable:
    return EntityTable("ENT{index}", names)


@pytest.fixture(scope="module")
def extractor():
    return ApplicationFactory().create_extractor_builder().build(table({}).placeholder_pattern)


@pytest.fixture(scope="module")
def pipeline():
    return ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("analysis")


def facts(state):
    return [equation for record in state.equations.values() for equation in record]


@pytest.mark.parametrize("case", CASES, ids=[case["rule"] for case in CASES])
def test_case(extractor, case):
    result = extractor.extract(case["text"], table(case["entities"]))
    assert result.text == case["expected_text"]
    assert result.equations == {
        marker: (Equation(side(value["lhs"]), side(value["rhs"])),)
        for marker, value in case["expected_equations"].items()
    }


# Inputs that used to produce a wrong or incomplete fact without any error.
FORMERLY_WRONG = [
    ("AB : BC = 2 : 3.", [Equation(Ratio((segment("AB"), segment("BC"))), Ratio((plain(2), plain(3))))]),
    ("AB:BC=2:3.", [Equation(Ratio((segment("AB"), segment("BC"))), Ratio((plain(2), plain(3))))]),
    ("AB = 2BC.", [Equation(segment("AB"), Product((plain(2), segment("BC"))))]),
    ("AB - BC = 2 см.", [Equation(Sum((segment("AB"), Negated(segment("BC")))), cm(2))]),
    ("AB – BC = 2 см.", [Equation(Sum((segment("AB"), Negated(segment("BC")))), cm(2))]),
    ("∠A = ∠B = 60°.", [Equation(angle("A"), angle("B")), Equation(angle("B"), deg(60))]),
    ("AB = BC = AC = 6 см.", [Equation(segment("AB"), segment("BC")), Equation(segment("BC"), segment("AC")),
                              Equation(segment("AC"), cm(6))]),
    ("AB = 5√3 см.", [Equation(segment("AB"), Product((cm(5), Root(3.0))))]),
    ("AB = 5 мм.", [Equation(segment("AB"), Quantity(5.0, "mm"))]),
    ("∠A = 2∠B.", [Equation(angle("A"), Product((plain(2), angle("B"))))]),
    ("BB1 = 4 см.", [Equation(segment("BB1"), cm(4))]),
    ("ВВ1 = 4 см.", [Equation(segment("BB1"), cm(4))]),
    ("A₁B₁ = 4 см.", [Equation(segment("A₁B₁"), cm(4))]),
    ("P = 24 см.", [Equation(Reference("perimeter", "P"), cm(24))]),
    ("S = 30 см².", [Equation(Reference("area", "S"), Quantity(30.0, "cm2"))]),
]


@pytest.mark.parametrize("text, expected", FORMERLY_WRONG, ids=[text for text, _ in FORMERLY_WRONG])
def test_record_is_read_completely(pipeline, text, expected):
    state = pipeline.run(text)
    assert state.text == "REC1."
    assert facts(state) == expected


@pytest.mark.parametrize("text, expected_text", [
    ("У трикутнику ABC ∠A = 65°.", "У трикутнику ENT1 REC1."),
    ("BK – бісектриса, AB = 6 см.", "ENT1 – бісектриса, REC1."),
    ("Дано: AB = 6 см і BC = 7 см.", "Дано: REC1 і REC2."),
    ("AB = 5 і BC = 6.", "REC1 і REC2."),
    ("Сторони відносяться 2:3:4.", "Сторони відносяться 2 : 3 : 4."),
])
def test_prose_around_a_record_stays(pipeline, text, expected_text):
    assert pipeline.run(text).text == expected_text


@pytest.mark.parametrize("text", [
    "AB = 5 футів.", "AB² = 25.", "AB = x.", "(AB + BC) = 5.",
    "AB = 1/2 BC.", "AB = 1/2BC.", "AB = 5 AC = 6.", "AB = 5 ∠C = 30°.", "AB = 5 см 3 мм.",
    "∠A = 65°30'.", "AB = 5 (см).",
])
def test_unsupported_record_is_an_error(pipeline, text):
    with pytest.raises(FormalSyntaxError):
        pipeline.run(text)


def test_number_without_unit(extractor):
    result = extractor.extract("ENT1 = 5.5", table({"ENT1": "AB"}))
    assert result.equations["REC1"] == (Equation(segment("AB"), plain(5.5)),)


@pytest.mark.parametrize("text", ["ENT1 = = 3", "ENT1 + = 3", "ENT1 =", "= ENT1"])
def test_syntax_error(extractor, text):
    with pytest.raises(FormalSyntaxError):
        extractor.extract(text, table({"ENT1": "AB"}))


def test_syntax_error_position_refers_to_the_whole_text(extractor):
    with pytest.raises(FormalSyntaxError) as error:
        extractor.extract("abc ENT1 = = 3", table({"ENT1": "AB"}))
    assert error.value.position == 11


@pytest.mark.parametrize("text, entities", [
    ("ENT1 = 3", {"ENT1": "A"}),
    ("\u2220ENT1 = 3", {"ENT1": "AB"}),
    ("ENT9 = 3", {}),
])
def test_semantic_error(extractor, text, entities):
    with pytest.raises(FormalSemanticError):
        extractor.extract(text, table(entities))


@pytest.mark.parametrize("text", ["AB = 5 см².", "AB = 5 см^2.", "∠A = 5 см.", "BC = 30°.", "S = 5 см."])
def test_a_unit_of_a_wrong_dimension_is_an_error(pipeline, text):
    with pytest.raises(FormalSemanticError, match="cannot be measured"):
        pipeline.run(text)
