from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.lexicon import Lexicon
from geosolver.analysis.extraction.mentions import Mention
from geosolver.errors import ExtractionError
from geosolver.model.elements import MAIN_TRIANGLE, Element, Magnitude, Pointer
from geosolver.ontology.schema import ElementSchema

SECOND_TRIANGLE = "T2"


class ProblemDraft:
    """The problem while it is being collected. It remembers which tokens were understood, so that
    nothing in the text can be ignored silently."""

    def __init__(self, lexicon: Lexicon, schema: ElementSchema, entity_names: dict):
        self.lexicon = lexicon
        self.schema = schema
        self.entities = entity_names
        self.facts = []
        self.queries = []
        self.consumed = set()
        self._elements = {}  # position -> Element
        self._ids = {}  # token key of a mention -> ids of its elements

    def consume(self, *tokens: Token) -> None:
        self.consumed.update(token.key for token in tokens if token is not None)

    def use(self, mention: Mention) -> None:
        self.consume(mention.token, *mention.used)

    def add_element(self, position: tuple, element: Element) -> None:
        self._elements[position] = element

    def elements(self) -> tuple:
        return tuple(self._elements[position] for position in sorted(self._elements))

    def triangle_name(self) -> str:
        return next((item.name or "" for item in self._elements.values() if item.id == MAIN_TRIANGLE), "")

    def ids(self, mention: Mention, size: int | None = None) -> list:
        """Ids of the elements the mention denotes; they are created on first use."""
        if mention.token.key not in self._ids:
            self._ids[mention.token.key] = self._create(mention, size or mention.count)
        known = self._ids[mention.token.key]
        if size is not None and len(known) != size:
            raise ExtractionError(f"{mention.token.form!r} denotes {len(known)} elements, {size} are expected")
        return known

    def known_ids(self, mention: Mention) -> list:
        return self._ids.get(mention.token.key, [])

    def one(self, mention: Mention) -> str:
        return self.ids(mention, 1)[0]

    def _create(self, mention: Mention, size: int | None) -> list:
        if mention.kind is None or mention.kind == "triangle":
            raise ExtractionError(f"It is not clear what element {mention.token.form!r} is")
        if size is None or (mention.names and len(mention.names) != size):
            raise ExtractionError(f"It is not clear how many elements {mention.token.form!r} denotes")
        self.use(mention)
        ids = []
        for number in range(size):
            name_token = mention.names[number] if mention.names else None
            name = self.entities[name_token.form] if name_token else None
            self.consume(name_token)
            identifier = f"s{mention.token.sentence}w{mention.token.index}n{number}"
            element = Element(identifier, mention.kind, name, mention.role, mention.selector, mention.triangle)
            self.add_element(mention.token.key + (number,), element)
            ids.append(identifier)
        return ids

    def target(self, sentence: Sentence, token: Token, mentions: dict, kind: str, size: int = 1) -> list:
        """The objects of a relation: a pointer for "it" and "this side", otherwise elements."""
        mention = mentions.get(token.index)
        if token.lemma in self.lexicon["anaphoric_pronouns"]:
            self.consume(token)
            return [Pointer(kind, size)]
        if mention is None:
            raise ExtractionError(f"Do not understand what {token.form!r} refers to")
        if mention.anaphoric and not mention.names:
            self.use(mention)
            return [Pointer(mention.kind, size)]
        return list(self.ids(mention, size))

    def magnitudes(self, sentence: Sentence, mention: Mention, mentions: dict, size: int | None) -> list:
        if mention.measure is None:
            ids = self.ids(mention, size)
            return [Magnitude(item, self.schema.measures(mention.kind)[0]) for item in ids]
        self.use(mention)
        owners = [mentions[child.index] for child in sentence.children(mention.token)
                  if child.index in mentions and child.relation == "nmod"]
        if self.schema.is_figure_measure(mention.measure):
            return [Magnitude(self._figure(owners), mention.measure)]
        return [Magnitude(self._circle(mention, owners), mention.measure)]

    def _figure(self, owners: list) -> str:
        triangles = [item for item in owners if item.kind == "triangle"]
        return triangles[0].triangle if triangles else MAIN_TRIANGLE

    def _circle(self, mention: Mention, owners: list) -> str:
        circles = [item for item in owners if item.token.lemma in self.lexicon["kind_modifiers"]]
        if len(circles) != 1:
            raise ExtractionError(f"It is not clear which circle {mention.token.form!r} belongs to")
        return self.one(circles[0])
