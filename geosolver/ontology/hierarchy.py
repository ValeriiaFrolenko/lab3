from geosolver.errors import TaxonomyError
class ClassHierarchy:
    """Classes of triangles. Every class has one parent and inherits everything from its ancestors:
    an equilateral triangle is isosceles, an isosceles triangle is a triangle. A triangle may belong to
    several classes at once (right and isosceles) unless the taxonomy declares two of them incompatible."""
    def __init__(self, parents: dict, incompatible: list):
        self._parents = dict(parents)
        self._incompatible = [frozenset(pair) for pair in incompatible]
        for concept, parent in self._parents.items():
            if parent is not None and parent not in self._parents:
                raise TaxonomyError(f"Class {concept!r} has an unknown parent {parent!r}")
            self.ancestors(concept)
    def knows(self, concept: str) -> bool:
        return concept in self._parents
    def ancestors(self, concept: str) -> tuple:
        """The class itself first, then its parent, the parent of the parent and so on."""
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
        return ancestor in self.ancestors(concept)
    def closure(self, concepts) -> frozenset:
        """Everything that is true of a triangle with the given classes, ancestors included."""
        return frozenset(name for concept in concepts for name in self.ancestors(concept))
    def check_compatible(self, concepts) -> frozenset:
        closure = self.closure(concepts)
        for pair in self._incompatible:
            if pair <= closure:
                raise TaxonomyError(f"A triangle cannot be both {' and '.join(sorted(pair))}")
        return closure
