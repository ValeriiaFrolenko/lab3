import copy
import json
import pytest
from geosolver.errors import TaxonomyError
from geosolver.ontology.formulas import FormulaBook
from geosolver.ontology.ontology import Ontology
from geosolver.ontology.slots import Slots
@pytest.fixture(scope="module")
def ontology():
    return Ontology.load()
def equations(ontology, *concepts) -> set:
    return {item.equation for item in ontology.formulas.for_concepts(ontology.classes.closure(concepts))}
def test_a_class_adds_its_formulas_to_the_ones_of_its_ancestors(ontology):
    triangle, isosceles, equilateral = (equations(ontology, name) for name in ("triangle", "isosceles", "equilateral"))
    assert triangle < isosceles < equilateral
    assert "a = b" in isosceles - triangle
    assert "b = c" in equilateral - isosceles
def test_right_triangle_adds_the_pythagorean_theorem_and_is_not_isosceles(ontology):
    right = equations(ontology, "right") - equations(ontology, "triangle")
    assert "c**2 = a**2 + b**2" in right
    assert "a = b" not in right
def test_a_formula_written_once_stands_for_its_three_rotations(ontology):
    law = [item for item in ontology.formulas.for_concepts({"triangle"}) if "- 2*" in item.equation and "acos" not in item.equation
           and item.equation[1:3] == "**"]
    assert sorted(item.solve_for for item in law) == [("a",), ("b",), ("c",)]
    assert {item.equation[0] for item in law} == {"a", "b", "c"}
def test_theorems_say_that_equal_sides_lie_opposite_equal_angles(ontology):
    pairs = {(item.condition, item.consequence) for item in ontology.formulas.implications}
    assert ("a = b", "A = B") in pairs and ("B = C", "b = c") in pairs
def test_a_formula_of_an_unknown_class_is_an_error(ontology):
    data = json.loads(Ontology.DEFAULT_FILE.read_text(encoding="utf-8"))
    data = copy.deepcopy(data)
    data["formulas"].append({"concept": "scalene", "equation": "a = b"})
    with pytest.raises(TaxonomyError):
        FormulaBook(data, ontology.classes)
def test_the_construction_of_an_unknown_kind_is_an_error(ontology):
    with pytest.raises(TaxonomyError):
        ontology.formulas.construction("medians")
@pytest.mark.parametrize("name, renamed", [("a", "b"), ("C", "A"), ("h_c", "h_a"), ("q_cA", "q_aB"), ("ext_B", "ext_C"),
                                           ("p", "p"), ("dR", "dR"), ("half_A", "half_B")])
def test_renaming_moves_the_slot_letters_only(name, renamed):
    assert Slots.rename(name, ("B", "C", "A")) == renamed
def test_renaming_leaves_the_functions_of_a_formula(ontology):
    assert Slots.rename_text("a*sin(B*pi/180) = b*sin(A*pi/180)", ("B", "C", "A")) == "b*sin(C*pi/180) = c*sin(B*pi/180)"
