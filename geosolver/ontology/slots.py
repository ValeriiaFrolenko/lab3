"""Назви частин трикутника та перейменування вершин.

Формули пишуться один раз для стандартного трикутника: сторони `a`, `b`, `c` й протилежні їм
вершини `A`, `B`, `C`. Щоб отримати ту саму формулу для іншої вершини, достатньо перейменувати
слоти — звідси `symmetry: cyclic` у даних. Тут зібрано операції над цими слотами: перестановки,
порядок обходу, перейменування імен змінних і позицій.
"""

import itertools
import re


class Slots:
    """Назви частин трикутника та перейменування вершин."""

    SIDES = "abc"
    VERTICES = "ABC"
    IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
    FUNCTIONS = frozenset({"sin", "cos", "acos", "sqrt", "pi"})

    @classmethod
    def identity(cls) -> tuple:
        """Тотожна перестановка вершин."""
        return tuple(cls.VERTICES)

    @classmethod
    def permutations(cls) -> tuple:
        """Усі перестановки трьох вершин."""
        return tuple(itertools.permutations(cls.VERTICES))

    @classmethod
    def rotations(cls) -> tuple:
        """Три циклічні зсуви — для формул із симетрією cyclic."""
        return tuple(tuple(cls.VERTICES[(i + step) % 3] for i in range(3)) for step in range(3))

    @classmethod
    def opposite(cls, slot: str) -> str:
        """Сторона, протилежна вершині, і вершина, протилежна стороні."""
        return slot.swapcase()

    @classmethod
    def endpoints(cls, side: str) -> tuple:
        """Дві вершини, які сполучає сторона."""
        return tuple(vertex for vertex in cls.VERTICES if vertex != side.upper())

    @classmethod
    def rename(cls, name: str, perm: tuple) -> str:
        """Перейменовує слоти в імені змінної: `perm[i]` — нове ім'я i-ї вершини. Літери перед
        підкресленням (h у `h_c`) і назви на зразок `p`, `S`, `dr` не змінюються."""
        head, separator, tail = name.partition("_")
        if separator:
            return head + separator + "".join(cls._image(char, perm) for char in tail)
        return cls._image(name, perm) if len(name) == 1 else name

    @classmethod
    def rename_text(cls, text: str, perm: tuple) -> str:
        """Перейменовує всі слоти в тексті формули, не чіпаючи назв функцій."""
        return cls.IDENTIFIER.sub(lambda found: cls._renamed(found.group(), perm), text)

    @classmethod
    def rename_token(cls, token: str, perm: tuple) -> str:
        """Перейменовує позицію в трикутнику: сторону `b`, вершину `A` або частину сторони `bA`."""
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
