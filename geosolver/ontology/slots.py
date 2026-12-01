import itertools
import re
class Slots:
    """The names of the parts of a triangle: sides a, b, c and the vertices A, B, C opposite to them.
    Formulas are written once for these names; renaming them gives the same formula for another vertex."""
    SIDES = "abc"
    VERTICES = "ABC"
    IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
    FUNCTIONS = frozenset({"sin", "cos", "acos", "sqrt", "pi"})
    @classmethod
    def identity(cls) -> tuple:
        return tuple(cls.VERTICES)
    @classmethod
    def permutations(cls) -> tuple:
        return tuple(itertools.permutations(cls.VERTICES))
    @classmethod
    def rotations(cls) -> tuple:
        return tuple(tuple(cls.VERTICES[(i + step) % 3] for i in range(3)) for step in range(3))
    @classmethod
    def opposite(cls, slot: str) -> str:
        """The side opposite to a vertex and the vertex opposite to a side."""
        return slot.swapcase()
    @classmethod
    def endpoints(cls, side: str) -> tuple:
        """The two vertices a side joins."""
        return tuple(vertex for vertex in cls.VERTICES if vertex != side.upper())
    @classmethod
    def rename(cls, name: str, perm: tuple) -> str:
        """Moves the slot letters of a variable name: `perm[i]` is the new name of the i-th vertex.
        Letters before the underscore (h in h_c) and names such as p, S, dr stay."""
        head, separator, tail = name.partition("_")
        if separator:
            return head + separator + "".join(cls._image(char, perm) for char in tail)
        return cls._image(name, perm) if len(name) == 1 else name
    @classmethod
    def rename_text(cls, text: str, perm: tuple) -> str:
        return cls.IDENTIFIER.sub(lambda found: cls._renamed(found.group(), perm), text)
    @classmethod
    def rename_token(cls, token: str, perm: tuple) -> str:
        """Renames a position in the triangle: a side b, a vertex A or a part of a side bA."""
        return "".join(cls._image(char, perm) for char in token)
    @classmethod
    def _renamed(cls, name: str, perm: tuple) -> str:
        return name if name in cls.FUNCTIONS else cls.rename(name, perm)
    @classmethod
    def _image(cls, char: str, perm: tuple) -> str:
        if char in cls.VERTICES:
            return perm[cls.VERTICES.index(char)]
        if char in cls.SIDES:
            return perm[cls.SIDES.index(char)].lower()
        return char
