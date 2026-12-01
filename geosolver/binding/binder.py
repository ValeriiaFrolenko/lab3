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
    """The problem is about a triangle even if the text never names it, so the element always exists."""
    def apply(self, problem: Problem) -> Problem:
        existing = [item for item in problem.elements if item.id == MAIN_TRIANGLE]
        if not existing:
            return replace(problem, elements=(Element(MAIN_TRIANGLE, "triangle"),) + problem.elements)
        if existing[0].kind != "triangle":
            raise BindingError(f"The element {MAIN_TRIANGLE!r} must be a triangle")
        return problem
class Binder:
    """Turns the problem as the text describes it into a problem the solver can use: every element is one
    object, every pointer and selector is resolved to an element, names in formal records are elements.
    Anything that cannot be resolved without guessing is an error, never a guess. Binding a bound problem
    changes nothing."""
    def __init__(self, ontology: Ontology):
        schema, keys = ontology.schema, NameKeys(ontology.schema)
        self._stages = (
            MainTriangle(), VocabularyCheck(schema), ElementMerger(schema, keys), SizeIdentifier(),
            PointerResolver(),
            PartsBuilder(), SelectorResolver(schema), EquationTranslator(schema, keys), ConsistencyCheck(ontology),
        )
    def bind(self, problem: Problem) -> Problem:
        for stage in self._stages:
            problem = stage.apply(problem)
        return problem
