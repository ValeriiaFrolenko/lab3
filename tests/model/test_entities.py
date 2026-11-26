import re

from geosolver.model.entities import EntityTable


def test_placeholder_pattern_matches_placeholders_of_the_format():
    table = EntityTable("ENT{index}", {"ENT1": "AB"})
    assert re.fullmatch(table.placeholder_pattern, "ENT12")
    assert not re.fullmatch(table.placeholder_pattern, "ENT")


def test_pattern_follows_another_format():
    table = EntityTable("<{index}>")
    assert re.fullmatch(table.placeholder_pattern, "<3>")


def test_name_of_unknown_placeholder_is_none():
    assert EntityTable("ENT{index}", {"ENT1": "AB"}).name_of("ENT2") is None
