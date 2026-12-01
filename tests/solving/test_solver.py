import json
import pytest
from geosolver.binding.binder import Binder
from geosolver.errors import SolvingError
from geosolver.model.statements import TriangleClass
from geosolver.ontology.ontology import Ontology
from geosolver.solving.theory import Theory
from tests.binding.problem_builder import ProblemBuilder
from tests.solving.solver_cases import SolverCases
def value(number: float, unit: str, target: str) -> dict:
    return {"type": "value", "target": target, "measure": "length", "value": number, "unit": unit}
def side(identifier: str, role: str | None = None) -> dict:
    return {"id": identifier, "kind": "side", **({"role": role} if role else {})}
def test_equilateral_triangle_has_the_formulas_of_isosceles_and_of_a_triangle():
    spec = {"elements": [side("e1")], "facts": [{"type": "class", "concept": "equilateral"}, value(6, "cm", "e1")],
            "query": {"target": "T", "measure": "perimeter"}}
    assert SolverCases.solve(spec).value == pytest.approx(18)
def test_isosceles_right_triangle_has_the_formulas_of_both_classes():
    spec = {"elements": [side("e1", "leg"), side("e2", "hypotenuse")],
            "facts": [{"type": "class", "concept": "right"}, {"type": "class", "concept": "isosceles"},
                      value(5, "cm", "e1")],
            "query": {"target": "e2", "measure": "length"}}
    assert SolverCases.solve(spec).value == pytest.approx(5 * 2 ** 0.5)
def test_other_units_are_converted_to_the_first_unit_of_length():
    spec = {"elements": [side("e1", "leg"), side("e2", "leg"), side("e3", "hypotenuse")],
            "facts": [{"type": "class", "concept": "right"}, value(30, "mm", "e1"), value(4, "cm", "e2")],
            "query": {"target": "e3", "measure": "length"}}
    answer = SolverCases.solve(spec)
    assert (answer.value, answer.unit) == (pytest.approx(50), "mm")
def test_a_right_angle_and_a_second_right_angle_contradict():
    spec = {"elements": [{"id": "T", "kind": "triangle", "name": "ABC"}, {"id": "e1", "kind": "angle", "name": "C"}],
            "facts": [{"type": "equation", "lhs": "ang:A", "rhs": {"q": 90, "u": "deg"}},
                      {"type": "equation", "lhs": "ang:B", "rhs": {"q": 90, "u": "deg"}}],
            "query": {"target": "e1", "measure": "degrees"}}
    with pytest.raises(SolvingError, match="nothing determines"):
        SolverCases.solve(spec)
def test_one_side_does_not_determine_the_area():
    spec = {"elements": [side("e1")], "facts": [value(5, "cm", "e1")], "query": {"target": "T", "measure": "area"}}
    with pytest.raises(SolvingError, match="nothing determines"):
        SolverCases.solve(spec)
def test_an_answer_that_depends_on_the_reading_is_ambiguous():
    """An isosceles triangle with sides 3 and 5: the perimeter is 11 or 13."""
    spec = {"elements": [side("e1"), side("e2")],
            "facts": [{"type": "class", "concept": "isosceles"}, value(3, "cm", "e1"), value(5, "cm", "e2")],
            "query": {"target": "T", "measure": "perimeter"}}
    with pytest.raises(SolvingError, match="ambiguous"):
        SolverCases.solve(spec)
def test_a_class_added_to_the_taxonomy_file_is_enough_to_use_it(tmp_path):
    """Scalability: a new class and its formula are data, the solver is not changed."""
    data = json.loads(Ontology.DEFAULT_FILE.read_text(encoding="utf-8"))
    data["classes"]["twelve"] = "triangle"
    data["formulas"].append({"concept": "twelve", "equation": "p = 12"})
    path = tmp_path / "taxonomy.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    spec = {"facts": [{"type": "class", "concept": "twelve"}], "query": {"target": "T", "measure": "perimeter"}}
    answer = SolverCases.solve(spec, Ontology.load(path))
    assert (answer.value, answer.unit) == (12, None)
@pytest.mark.parametrize("concepts, count", [([], 6), (["isosceles"], 2), (["right"], 2), (["right", "isosceles"], 2)])
def test_symmetries_of_the_formulas_follow_the_classes(concepts, count):
    spec = {"facts": [{"type": "class", "concept": item} for item in concepts],
            "query": {"target": "T", "measure": "area"}}
    problem = ProblemBuilder.build(spec)
    assert all(isinstance(fact, TriangleClass) for fact in problem.facts)
    ontology = Ontology.load()
    theory = Theory(ontology, Binder(ontology).bind(problem))
    assert len(theory.symmetries("T")) == count


def isosceles_free_spec(extra_elements: list, facts: list, query: dict) -> dict:
    triangle = {"id": "T", "kind": "triangle", "name": "ABC"}
    return {"elements": [triangle] + extra_elements, "facts": facts, "query": query}


def cevian_angle_spec(cevian_kind: str) -> dict:
    """The angle C is 120 degrees; the angle ACD is asked for, where CD is a cevian of the given kind."""
    elements = [{"id": "c", "kind": "angle", "name": "C"}, {"id": "d", "kind": cevian_kind, "name": "CD"},
                {"id": "q", "kind": "angle", "name": "ACD"}]
    facts = [{"type": "value", "target": "c", "measure": "degrees", "value": 120, "unit": "deg"},
             {"type": "relation", "kind": "bisects" if cevian_kind == "bisector" else "drawn_to",
              "subject": "d", "objects": ["c" if cevian_kind == "bisector" else "s"]}]
    if cevian_kind != "bisector":
        elements.append({"id": "s", "kind": "side", "name": "AB"})
    return isosceles_free_spec(elements, facts, {"target": "q", "measure": "degrees"})


def test_a_bisector_cuts_off_half_of_its_angle():
    assert SolverCases.solve(cevian_angle_spec("bisector")).value == pytest.approx(60)


def test_a_median_does_not_cut_off_half_of_its_angle():
    with pytest.raises(SolvingError, match="not known to be cut off by a bisector"):
        SolverCases.solve(cevian_angle_spec("median"))


def test_a_role_that_fixes_a_place_works_in_a_triangle_without_a_class():
    """Every renaming of the vertices keeps the formulas, but the base may only be the side c."""
    elements = [side("b", "base"), {"id": "h", "kind": "altitude"}]
    facts = [value(10, "cm", "b"), value(7, "cm", "h"),
             {"type": "relation", "kind": "drawn_to", "subject": "h", "objects": ["b"]}]
    spec = {"elements": elements, "facts": facts, "query": {"target": "T", "measure": "area"}}
    assert SolverCases.solve(spec).value == pytest.approx(35)


def test_the_median_to_the_hypotenuse_is_half_of_it():
    elements = [side("c", "hypotenuse"), {"id": "m", "kind": "median"}]
    facts = [{"type": "class", "concept": "right"}, value(18, "cm", "c"),
             {"type": "relation", "kind": "drawn_to", "subject": "m", "objects": ["c"]}]
    spec = {"elements": elements, "facts": facts, "query": {"target": "m", "measure": "length"}}
    assert SolverCases.solve(spec).value == pytest.approx(9)


def test_a_second_element_is_not_the_third_one():
    """"The second side" and "the third side" are different sides, so one value does not answer the query."""
    elements = [side("e1"), {"id": "e2", "kind": "side", "selector": "second"},
                {"id": "e3", "kind": "side", "selector": "third"}]
    spec = {"elements": elements, "facts": [value(5, "cm", "e1"), value(7, "cm", "e2")],
            "query": {"target": "e3", "measure": "length"}}
    with pytest.raises(SolvingError, match="nothing determines"):
        SolverCases.solve(spec)


def test_angles_without_exact_sines_do_not_stop_the_solver():
    """Exact elimination did not finish for the angles 48 and 67 degrees."""
    elements = [{"id": name, "kind": "angle"} for name in ("first", "second", "third")]
    facts = [{"type": "value", "target": name, "measure": "degrees", "value": number, "unit": "deg"}
             for name, number in (("first", 48), ("second", 67))]
    spec = {"elements": elements, "facts": facts, "query": {"target": "third", "measure": "degrees"}}
    assert SolverCases.solve(spec).value == pytest.approx(65)
