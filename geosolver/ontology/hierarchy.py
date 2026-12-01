"""Класи трикутників і зв'язки між ними.

Клас має рівно одного предка й успадковує від нього все: рівносторонній трикутник є рівнобедреним,
а рівнобедрений — трикутником. Задача може належати до кількох класів одночасно (прямокутний і
рівнобедрений), якщо таксономія не оголошує їх несумісними.
"""

from geosolver.errors import TaxonomyError


class ClassHierarchy:
    """Класи трикутників з одним предком і переліком несумісних пар."""

    def __init__(self, parents: dict, incompatible: list):
        self._parents = dict(parents)
        self._incompatible = [frozenset(pair) for pair in incompatible]
        for concept, parent in self._parents.items():
            if parent is not None and parent not in self._parents:
                raise TaxonomyError(f"Class {concept!r} has an unknown parent {parent!r}")
            self.ancestors(concept)

    def knows(self, concept: str) -> bool:
        """Чи є такий клас у таксономії."""
        return concept in self._parents

    def ancestors(self, concept: str) -> tuple:
        """Сам клас, потім його предок, предок предка і так далі."""
        chain, current = [], concept
        while current is not None:
            if current not in self._parents:
                raise TaxonomyError(f"Unknown class {current!r}")
            if current in chain:
                raise TaxonomyError(f"Classes form a cycle: {chain + [current]}")
            chain.append(current)
            current = self._parents[current]
        return tuple(chain)

    def is_a(self, concept: str, ancestor: str) -> bool:
        """Чи є concept нащадком ancestor."""
        return ancestor in self.ancestors(concept)

    def closure(self, concepts) -> frozenset:
        """Усе, що правдиве для трикутника із заданими класами, включно з предками."""
        return frozenset(name for concept in concepts for name in self.ancestors(concept))

    def check_compatible(self, concepts) -> frozenset:
        """Закриття класів, якщо серед них немає несумісної пари."""
        closure = self.closure(concepts)
        for pair in self._incompatible:
            if pair <= closure:
                raise TaxonomyError(f"A triangle cannot be both {' and '.join(sorted(pair))}")
        return closure
