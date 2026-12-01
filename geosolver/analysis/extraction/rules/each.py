from geosolver.analysis.extraction.conllu import Sentence
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.mentions import Mention
from geosolver.errors import ExtractionError


class EachValue:
    """"The lateral sides are 13 cm", "the lateral sides are 13 cm each" ("by 13 cm"): one value for a plural
    noun whose number is not stated is given for every element the noun denotes, so it is repeated as many
    times as the triangle has such elements."""

    def __init__(self, draft: ProblemDraft):
        self._draft = draft

    def expand(self, sentence: Sentence, subjects: list, quantities: list) -> list:
        explicit = [item for item in quantities if item.each]
        if len(quantities) != 1 or len(subjects) != 1:
            if explicit:
                raise ExtractionError("It is not clear whom the value given for each element is meant for")
            return quantities
        size = self._size(subjects[0])
        if size is None:
            if explicit:
                raise ExtractionError(f"It is not known how many elements {subjects[0].token.form!r} denotes")
            return quantities
        if explicit:
            self._draft.consume(sentence.preposition(quantities[0].token))
        return quantities * size

    def _size(self, subject: Mention) -> int | None:
        """How many elements the plural noun denotes; None if it is not a plural without a number."""
        if subject.count is not None or subject.kind is None or subject.measure is not None:
            return None
        size = self._draft.schema.capacity(subject.kind, subject.role)
        return size if size is not None and size >= 2 else None
