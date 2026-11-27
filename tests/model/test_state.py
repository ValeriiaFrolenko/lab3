import pytest

from geosolver.model.entities import EntityTable
from geosolver.model.state import ProblemState


def test_equations_cannot_be_changed_in_place():
    with pytest.raises(TypeError):
        ProblemState.start("text").equations["REC1"] = ()


def test_entity_names_cannot_be_changed_in_place():
    source = {"ENT1": "AB"}
    table = EntityTable("ENT{index}", source)
    source["ENT1"] = "BC"
    assert table.name_of("ENT1") == "AB"
    with pytest.raises(TypeError):
        table.names["ENT1"] = "BC"
