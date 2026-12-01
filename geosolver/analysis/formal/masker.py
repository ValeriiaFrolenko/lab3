"""Маскування формальних записів у тексті.

Кожен знайдений запис (`AB = BC`) замінюється маркером `REC1`, `REC2`…, щоб решта речення
лишилася цілим текстом, який можна віддати UDPipe. Відповідність «маркер → рівняння» конвеєр
зберігає окремо й повертає до неї вже під час видобування фактів.
"""


class MarkerMasker:
    """Замінює кожен запис у тексті маркером, щоб решта речення лишилася читабельною."""

    def __init__(self, marker_format: str):
        self._format = marker_format

    def mask(self, text: str, records: list) -> tuple:
        """records: трійки «початок, кінець, рівняння» в порядку тексту. Повертає текст із маркерами
        й таблицю «маркер → рівняння»."""
        pieces, by_marker, position = [], {}, 0
        for index, (start, end, equations) in enumerate(records, start=1):
            marker = self._format.format(index=index)
            pieces += [text[position:start], marker]
            by_marker[marker] = equations
            position = end
        pieces.append(text[position:])
        return "".join(pieces), by_marker
