class MarkerMasker:
    """Replaces every record in a text with a marker, so that the rest of the sentence stays readable."""

    def __init__(self, marker_format: str):
        self._format = marker_format

    def mask(self, text: str, spans: list) -> tuple:
        pieces, equations, position = [], {}, 0
        for index, span in enumerate(spans, start=1):
            marker = self._format.format(index=index)
            pieces += [text[position:span.start], marker]
            equations[marker] = span.equation
            position = span.end
        pieces.append(text[position:])
        return "".join(pieces), equations
