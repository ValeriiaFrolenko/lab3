import pytest
from geosolver.errors import TaxonomyError
from geosolver.ontology.hierarchy import ClassHierarchy
from geosolver.ontology.ontology import Ontology
@pytest.fixture(scope="module")
def ontology():
    return Ontology.load()
def test_a_class_inherits_from_all_its_ancestors(ontology):
    assert ontology.classes.closure(["equilateral"]) == {"equilateral", "isosceles", "triangle"}
    assert ontology.classes.is_a("equilateral", "isosceles")
    assert not ontology.classes.is_a("isosceles", "right")
def test_a_triangle_can_be_right_and_isosceles(ontology):
    assert ontology.classes.check_compatible(["right", "isosceles"]) == {"right", "isosceles", "triangle"}
def test_right_equilateral_is_impossible(ontology):
    with pytest.raises(TaxonomyError):
        ontology.classes.check_compatible(["right", "equilateral"])
def test_unknown_class_is_rejected(ontology):
    with pytest.raises(TaxonomyError):
        ontology.classes.closure(["scalene"])
def test_hierarchy_with_an_unknown_parent_is_rejected():
    with pytest.raises(TaxonomyError, match="unknown parent"):
        ClassHierarchy({"a": "missing"}, [])
def test_hierarchy_with_a_cycle_is_rejected():
    with pytest.raises(TaxonomyError, match="cycle"):
        ClassHierarchy({"a": "b", "b": "a"}, [])
def test_schema_knows_what_can_be_measured(ontology):
    assert ontology.schema.measures("incircle") == ("radius", "diameter")
    assert ontology.schema.is_figure_measure("area") and not ontology.schema.is_figure_measure("length")
def test_schema_rejects_a_role_of_another_kind(ontology):
    with pytest.raises(TaxonomyError):
        ontology.schema.check_element("angle", "leg", None)
def test_schema_rejects_an_unknown_selector(ontology):
    with pytest.raises(TaxonomyError):
        ontology.schema.check_element("side", None, "biggish")
