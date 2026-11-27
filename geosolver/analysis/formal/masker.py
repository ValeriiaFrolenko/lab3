class MarkerMasker:
    """Replaces every record in a text with a marker, so that the rest of the sentence stays readable."""

    def __init__(self, marker_format: str):
        self._format = marker_format

    def mask(self, text: str, records: list) -> tuple:
        """records: (start, end, equations) in text order."""
        pieces, by_marker, position = [], {}, 0
        for index, (start, end, equations) in enumerate(records, start=1):
            marker = self._format.format(index=index)
            pieces += [text[position:start], marker]
            by_marker[marker] = equations
            position = end
        pieces.append(text[position:])
        return "".join(pieces), by_marker
