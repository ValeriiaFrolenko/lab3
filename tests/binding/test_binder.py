import json
from pathlib import Path
import pytest
from geosolver.binding.binder import Binder
from geosolver.errors import BindingError, GeosolverError, TaxonomyError
from geosolver.ontology.ontology import Ontology
from tests.binding.problem_builder import ProblemBuilder
from tests.binding.problem_text import ProblemText
CASES = json.loads((Path(__file__).parent / "problem_cases.json").read_text(encoding="utf-8"))
@pytest.fixture(scope="module")
def binder():
    return Binder(Ontology.load())
def side(identifier, **extra):
    return {"id": identifier, "kind": "side", **extra}
def value(target, number, measure="length", unit="cm"):
    return {"type": "value", "target": target, "measure": measure, "value": number, "unit": unit}
def problem(elements, facts=(), query=("T", "perimeter")):
    return ProblemBuilder.build(
        {"elements": elements, "facts": list(facts), "query": {"target": query[0], "measure": query[1]}}
    )
@pytest.mark.parametrize("case", CASES, ids=[f"bank {case['task']}" for case in CASES])
def test_facts_of_bank_task_are_bound(binder, case):
    bound = binder.bind(ProblemBuilder.build(case))
    expected = case["expected"]
    assert sorted(item.id for item in bound.elements) == expected["elements"]
    assert [bound.query.magnitude.element, bound.query.magnitude.measure] == expected["query"]
    assert ProblemText.relations(bound) == {(k, s, tuple(o)) for k, s, o in expected["relations"]}
    assert ProblemText.values(bound) == {tuple(item) for item in expected["values"]}
    assert ProblemText.equations(bound) == set(expected["equations"])
    assert ProblemText.ratios(bound) == {(tuple(a), tuple(b)) for a, b in expected["ratios"]}
@pytest.mark.parametrize("case", CASES, ids=[f"bank {case['task']}" for case in CASES])
def test_binding_a_bound_problem_changes_nothing(binder, case):
    bound = binder.bind(ProblemBuilder.build(case))
    assert binder.bind(bound) == bound
def test_the_given_problem_is_not_modified(binder):
    given = ProblemBuilder.build(CASES[6])
    snapshot = (given.elements, given.facts, given.query)
    binder.bind(given)
    assert (given.elements, given.facts, given.query) == snapshot
def test_main_triangle_exists_even_if_the_text_does_not_name_it(binder):
    bound = binder.bind(problem([side("e1")], [value("e1", 5)]))
    assert bound.elements[0].id == "T" and bound.elements[0].kind == "triangle"
def test_names_in_a_formal_record_are_the_elements_the_text_described(binder):
    triangle = {"id": "T", "kind": "triangle", "name": "ABC"}
    elements = [triangle, side("e1", name="BA"), {"id": "e2", "kind": "angle", "name": "ABC"}]
    facts = [
        {"type": "equation", "lhs": "seg:AB", "rhs": {"q": 5, "u": "cm"}},
        {"type": "equation", "lhs": "ang:B", "rhs": {"q": 50, "u": "deg"}},
    ]
    bound = binder.bind(problem(elements, facts, ("e1", "length")))
    assert ProblemText.equations(bound) == {"e1.length = 5 cm", "e2.degrees = 50 deg"}
def test_exterior_angle_is_not_the_angle_with_the_same_name(binder):
    triangle = {"id": "T", "kind": "triangle", "name": "ABC"}
    elements = [triangle, {"id": "e1", "kind": "angle", "name": "A", "role": "exterior"}]
    facts = [{"type": "equation", "lhs": "ang:A", "rhs": {"q": 50, "u": "deg"}}]
    bound = binder.bind(problem(elements, facts, ("e1", "degrees")))
    assert ProblemText.equations(bound) == {"angle:A.degrees = 50 deg"}
def test_pointer_without_an_earlier_element_is_an_error(binder):
    altitude = {"id": "e1", "kind": "altitude"}
    fact = {"type": "relation", "kind": "drawn_to", "subject": "e1", "objects": [{"pointer": "side"}]}
    with pytest.raises(BindingError, match="only 0 were mentioned"):
        binder.bind(problem([altitude], [fact], ("e1", "length")))
def test_selector_without_anything_to_compare_with_is_an_error(binder):
    with pytest.raises(BindingError, match="nothing to be compared"):
        binder.bind(problem([side("e1", selector="smaller")], [value("e1", 5)]))
def test_equal_values_do_not_give_a_smaller_one(binder):
    elements = [side("e1"), side("e2"), side("e3", selector="smaller")]
    with pytest.raises(BindingError, match="several elements are equal"):
        binder.bind(problem(elements, [value("e1", 5), value("e2", 5)]))
def test_values_in_different_units_cannot_be_compared(binder):
    elements = [side("e1"), side("e2"), side("e3", selector="smaller")]
    with pytest.raises(BindingError, match="different units"):
        binder.bind(problem(elements, [value("e1", 5), value("e2", 7, unit="mm")]))
def test_larger_is_chosen_by_value(binder):
    elements = [side("e1"), side("e2"), side("e3", selector="largest")]
    fact = {"type": "relation", "kind": "drawn_to", "subject": "e4", "objects": ["e3"]}
    elements.append({"id": "e4", "kind": "median"})
    bound = binder.bind(problem(elements, [value("e1", 5), value("e2", 7), fact], ("e4", "length")))
    assert ProblemText.relations(bound) == {("drawn_to", "e4", ("e2",))}
def test_role_needs_the_class_that_defines_it(binder):
    with pytest.raises(BindingError, match="not right"):
        binder.bind(problem([side("e1", role="leg")], [value("e1", 5)]))
def test_role_is_accepted_for_a_subclass(binder):
    facts = [{"type": "class", "concept": "equilateral"}, value("e1", 5)]
    binder.bind(problem([side("e1", role="base")], facts))
def test_incompatible_classes_are_rejected(binder):
    facts = [{"type": "class", "concept": "right"}, {"type": "class", "concept": "equilateral"}]
    with pytest.raises(TaxonomyError, match="cannot be both"):
        binder.bind(problem([], facts))
def test_a_triangle_has_three_sides(binder):
    elements = [side("e1"), side("e2"), side("e3"), side("e4")]
    with pytest.raises(BindingError, match="4 different sides"):
        binder.bind(problem(elements))
def test_two_different_bases_are_an_error(binder):
    triangle = {"id": "T", "kind": "triangle", "name": "ABC"}
    elements = [triangle, side("e1", name="AB", role="base"), side("e2", name="AC", role="base")]
    with pytest.raises(BindingError, match="cannot be one element"):
        binder.bind(problem(elements))
def test_unknown_kind_is_rejected(binder):
    with pytest.raises(TaxonomyError, match="Unknown element kind"):
        binder.bind(problem([{"id": "e1", "kind": "diagonal"}]))
def test_a_measure_must_fit_the_kind(binder):
    with pytest.raises(TaxonomyError, match="cannot be measured"):
        binder.bind(problem([{"id": "e1", "kind": "angle"}], [value("e1", 5)]))
def test_relation_must_fit_the_taxonomy(binder):
    elements = [side("e1"), side("e2"), {"id": "e3", "kind": "angle"}]
    fact = {"type": "relation", "kind": "between", "subject": "e3", "objects": ["e1"]}
    with pytest.raises(BindingError, match="does not fit"):
        binder.bind(problem(elements, [fact], ("e3", "degrees")))
def test_ratio_must_have_one_part_for_every_element(binder):
    fact = {"type": "ratio", "elements": ["e1", "e2"], "parts": [2, 3, 4]}
    with pytest.raises(BindingError, match="does not fit"):
        binder.bind(problem([side("e1"), side("e2")], [fact]))
def test_unknown_element_in_a_statement_is_an_error(binder):
    with pytest.raises(BindingError, match="Unknown element"):
        binder.bind(problem([side("e1")], [value("e9", 5)]))
def test_every_problem_error_is_a_geosolver_error(binder):
    with pytest.raises(GeosolverError):
        binder.bind(problem([side("e1", selector="smaller")]))
