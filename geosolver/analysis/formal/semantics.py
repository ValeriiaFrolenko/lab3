from geosolver.analysis.formal.actions import RawEquation, RawReference
from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.errors import FormalSemanticError
from geosolver.model.entities import EntityTable
from geosolver.model.facts import Equation, Reference


class SemanticAnalyzer:
    """Resolves placeholders to names and checks that every name can denote what the record says."""

    def __init__(self, vocabulary: Vocabulary):
        self._allowed_lengths = {
            "angle": vocabulary.angle_name_lengths,
            "segment": vocabulary.segment_name_lengths,
        }

    def resolve(self, raw: RawEquation, entities: EntityTable) -> Equation:
        return Equation(
            lhs=tuple(self._resolve_term(term, entities) for term in raw.lhs),
            rhs=tuple(self._resolve_term(term, entities) for term in raw.rhs),
        )

    def _resolve_term(self, term, entities: EntityTable):
        if not isinstance(term, RawReference):
            return term
        name = entities.name_of(term.placeholder)
        if name is None:
            raise FormalSemanticError(f"Unknown entity {term.placeholder!r} (position {term.position})")
        if len(name) not in self._allowed_lengths[term.kind]:
            raise FormalSemanticError(
                f"{name!r} cannot be the name of an {term.kind} (position {term.position})"
                if term.kind == "angle"
                else f"{name!r} cannot be the name of a {term.kind} (position {term.position})"
            )
        return Reference(term.kind, name)
