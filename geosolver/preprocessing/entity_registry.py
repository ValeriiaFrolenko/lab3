"""Реєстр плейсхолдерів назв.

Видає номери плейсхолдерів під час заміни назв у тексті. Одна й та сама назва завжди отримує
той самий плейсхолдер, тому `AB` у різних місцях тексту лишається одним `ENT3`.
"""

from geosolver.model.entities import EntityTable


class EntityRegistry:
    """Видає плейсхолдери для назв: та сама назва завжди отримує той самий плейсхолдер."""

    def __init__(self, placeholder_format: str):
        self._format = placeholder_format
        self._placeholder_by_name = {}

    def register(self, name: str) -> str:
        """Плейсхолдер для назви; новій назві видається наступний номер."""
        if name not in self._placeholder_by_name:
            index = len(self._placeholder_by_name) + 1
            self._placeholder_by_name[name] = self._format.format(index=index)
        return self._placeholder_by_name[name]

    def snapshot(self) -> EntityTable:
        """Незмінна таблиця «плейсхолдер → початкова назва» для пізніших кроків."""
        names = {placeholder: name for name, placeholder in self._placeholder_by_name.items()}
        return EntityTable(self._format, names)
