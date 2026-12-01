"""Зв'язування задачі: від «як написано» до «як розв'язувати».

`Binder` проводить задачу через дев'ять стадій у фіксованому порядку. Порядок важливий: спершу
треба перевірити словник, потім злити елементи, які позначають один об'єкт, розв'язати
займенники й уточнення, і лише наприкінці перевірити несуперечність. Усе, що не визначається
без здогаду, — це помилка, а не здогад.
"""

from dataclasses import replace

from geosolver.binding.checks import ConsistencyCheck, VocabularyCheck
from geosolver.binding.equations import EquationTranslator
from geosolver.binding.identifier import SizeIdentifier
from geosolver.binding.merger import ElementMerger
from geosolver.binding.names import NameKeys
from geosolver.binding.parts import PartsBuilder
from geosolver.binding.pointers import PointerResolver
from geosolver.binding.selectors import SelectorResolver
from geosolver.binding.stage import BindingStage
from geosolver.errors import BindingError
from geosolver.model.elements import MAIN_TRIANGLE, Element
from geosolver.model.statements import Problem
from geosolver.ontology.ontology import Ontology


class MainTriangle(BindingStage):
    """Задача завжди про трикутник, навіть якщо текст його не називає, тож елемент існує завжди."""

    def apply(self, problem: Problem) -> Problem:
        existing = [item for item in problem.elements if item.id == MAIN_TRIANGLE]
        if not existing:
            return replace(problem, elements=(Element(MAIN_TRIANGLE, "triangle"),) + problem.elements)
        if existing[0].kind != "triangle":
            raise BindingError(f"The element {MAIN_TRIANGLE!r} must be a triangle")
        return problem


class Binder:
    """Перетворює задачу, описану текстом, на задачу, з якою може працювати розв'язувач:
    кожен елемент — один об'єкт, кожен займенник і уточнення розкриті, назви з формальних записів
    стали елементами. Зв'язування вже зв'язаної задачі нічого не змінює."""

    def __init__(self, ontology: Ontology):
        schema, keys = ontology.schema, NameKeys(ontology.schema)
        self._stages = (
            MainTriangle(), VocabularyCheck(schema), ElementMerger(schema, keys), SizeIdentifier(),
            PointerResolver(),
            PartsBuilder(), SelectorResolver(schema), EquationTranslator(schema, keys), ConsistencyCheck(ontology),
        )

    def bind(self, problem: Problem) -> Problem:
        """Проводить задачу через усі стадії зв'язування."""
        for stage in self._stages:
            problem = stage.apply(problem)
        return problem
