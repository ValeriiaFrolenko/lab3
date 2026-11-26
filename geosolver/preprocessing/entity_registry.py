from geosolver.model.entities import EntityTable


class EntityRegistry:
    """Hands out placeholders for names: the same name always gets the same placeholder."""

    def __init__(self, placeholder_format: str):
        self._format = placeholder_format
        self._placeholder_by_name = {}

    def register(self, name: str) -> str:
        if name not in self._placeholder_by_name:
            index = len(self._placeholder_by_name) + 1
            self._placeholder_by_name[name] = self._format.format(index=index)
        return self._placeholder_by_name[name]

    def snapshot(self) -> EntityTable:
        names = {placeholder: name for name, placeholder in self._placeholder_by_name.items()}
        return EntityTable(self._format, names)
