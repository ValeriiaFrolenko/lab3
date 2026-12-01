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
