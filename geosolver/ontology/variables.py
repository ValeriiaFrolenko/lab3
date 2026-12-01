"""Імена змінних у формулах.

Формули пишуться для стандартного трикутника: сторони `a`, `b`, `c`, протилежні їм кути
`A`, `B`, `C`. Кожна величина має свій шаблон: довжина медіани до сторони `c` — це `m_c`,
зовнішній кут при вершині `A` — `ext_A`. Шаблони й слоти ролей беруться з таксономії.
"""

from geosolver.errors import TaxonomyError


class VariableSchema:
    """Як називаються виміри елементів у формулах, і де може стояти елемент із певною роллю."""

    def __init__(self, data: dict):
        self._templates = data["variables"]
        self._variants = data["angle_variants"]
        self._role_slots = {role: tuple(slots) for role, slots in data["role_slots"].items()}

    def template(self, kind: str, measure: str) -> str:
        """Шаблон імені змінної для виміру певного виду елемента."""
        try:
            return self._templates[kind][measure]
        except KeyError:
            raise TaxonomyError(f"No variable for the {measure!r} of an element of kind {kind!r}") from None

    def variant(self, name: str) -> str:
        """Особливий варіант імені кута: зовнішній або половина кута."""
        if name not in self._variants:
            raise TaxonomyError(f"Unknown variant of an angle {name!r}")
        return self._variants[name]

    def role_slots(self, role: str | None) -> tuple | None:
        """Які сторони стандартного трикутника можуть мати цю роль; None, якщо роль нічого не фіксує."""
        return self._role_slots.get(role)
