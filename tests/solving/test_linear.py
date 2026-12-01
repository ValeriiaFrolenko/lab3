import math

import pytest

from geosolver.solving.linear import InconsistentSystem, LinearSystem


def law_of_sines(first: float, second: float, third: float) -> list:
    """The three forms of the law of sines for the sides a, b, c; any two of them give the third."""
    a, b, c = (math.sin(math.radians(angle)) for angle in (first, second, third))
    return [[b, -a, 0, 0], [0, c, -b, 0], [-c, 0, a, 0]]


def test_rounding_does_not_make_dependent_equations_independent():
    assert LinearSystem(law_of_sines(48, 67, 65), 3).determined() == {}


def test_one_known_side_determines_the_others():
    values = LinearSystem(law_of_sines(48, 67, 65) + [[0, 0, 1, 10]], 3).determined()
    assert values[0] == pytest.approx(10 * math.sin(math.radians(48)) / math.sin(math.radians(65)))
    assert values[2] == pytest.approx(10)


def test_only_the_determined_unknowns_are_returned():
    assert LinearSystem([[1, 1, 0, 70], [1, 1, 1, 180]], 3).determined() == {2: pytest.approx(110)}


def test_contradicting_equations_are_reported():
    with pytest.raises(InconsistentSystem):
        LinearSystem([[1, 1, 10], [2, 2, 30]], 2).determined()
