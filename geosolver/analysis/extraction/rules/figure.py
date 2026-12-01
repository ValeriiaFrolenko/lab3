from geosolver.analysis.extraction.conllu import Sentence
from geosolver.analysis.extraction.draft import SECOND_TRIANGLE, ProblemDraft
from geosolver.analysis.extraction.mentions import Mention
from geosolver.analysis.extraction.rules.base import ExtractionRule
from geosolver.errors import ExtractionError
from geosolver.model.elements import MAIN_TRIANGLE, Element
from geosolver.model.statements import Construction, TriangleClass


class MidlinesRule(ExtractionRule):
    """"A triangle whose sides are the midlines of ..." is a second triangle. It is the nearest triangle
    before "whose sides": UDPipe often attaches the relative clause to another noun."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for line in [item for item in mentions.values() if item.kind == "midline"]:
            sides = mentions.get(line.token.head)
            if sides is None or sides.kind != "side" or not self._is_relative(sentence, sides, draft):
                continue
            earlier = [item for index, item in sorted(mentions.items())
                       if index < sides.token.index and item.kind == "triangle"]
            if not earlier:
                continue
            figure = earlier[-1]
            figure.triangle = SECOND_TRIANGLE
            draft.use(line)
            draft.use(sides)
            draft.consume(*[item for item in sentence.children(line.token) if item.relation == "cop"])
            draft.consume(*[item for item in sentence.children(sides.token) if item.relation == "cop"])
            draft.add_element(figure.token.key + (0,), Element(SECOND_TRIANGLE, "triangle", triangle=SECOND_TRIANGLE))
            draft.facts.append(Construction(SECOND_TRIANGLE, MAIN_TRIANGLE, "midlines"))

    @staticmethod
    def _is_relative(sentence: Sentence, sides: Mention, draft: ProblemDraft) -> bool:
        pronoun = draft.lexicon["relative_pronoun"]
        return any(child.lemma == pronoun for child in sentence.children(sides.token))


class TriangleRule(ExtractionRule):
    """The name and the classes of a triangle."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for mention in [item for item in mentions.values() if item.kind == "triangle"]:
            if mention.role or mention.selector:
                raise ExtractionError(f"A property of {mention.token.form!r} is not supported")
            draft.use(mention)
            for concept in mention.classes:
                fact = TriangleClass(concept, mention.triangle)
                if fact not in draft.facts:
                    draft.facts.append(fact)
            if mention.names:
                self._name(mention, draft)

    def _name(self, mention: Mention, draft: ProblemDraft) -> None:
        token = mention.names[0]
        name = draft.entities[token.form]
        draft.consume(token)
        known = [item for item in draft.elements() if item.id == mention.triangle]
        if known and known[0].name not in (None, name):
            raise ExtractionError(f"Two different triangles are named: {known[0].name} and {name}")
        position = (-1, 0, 0) if mention.triangle == MAIN_TRIANGLE else mention.token.key + (0,)
        draft.add_element(position, Element(mention.triangle, "triangle", name, triangle=mention.triangle))


class AnglePlaceRule(ExtractionRule):
    """"The angle at the base", "the angle at the vertex": the noun after the preposition names no element,
    it tells which angle of the triangle is meant. Word order is used because UDPipe often attaches
    the phrase to the verb instead of the angle. A named place ("at the vertex A") is a different
    construction and is left unread."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        places = draft.lexicon["angle_places"]
        for angle in [item for item in mentions.values() if item.kind == "angle"]:
            preposition, noun, following = (sentence.at(angle.token.index + offset) for offset in (1, 2, 3))
            if noun is None or preposition.lemma != places["preposition"]:
                continue
            role = places["nouns"].get(noun.lemma)
            if role is None or angle.role or (following and following.form in draft.entities):
                continue
            angle.role = role
            mentions.pop(noun.index, None)
            draft.consume(preposition, noun)


class PartitiveRule(ExtractionRule):
    """"One of the sides", "the smaller of the segments": the head word stands for one element of the
    noun that depends on it."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for head in sentence.tokens:
            if head.index in mentions or head.lemma not in draft.lexicon["partitive_heads"]:
                continue
            for child in sentence.children(head):
                mention = mentions.get(child.index)
                preposition = sentence.preposition(child)
                if mention is None or preposition is None:
                    continue
                if preposition.lemma not in draft.lexicon["partitive_prepositions"]:
                    continue
                mention.selector = draft.lexicon.get("selectors", head.lemma) or mention.selector
                mention.count, mention.counted = 1, True
                mention.used += [head, preposition]


class NamedElementRule(ExtractionRule):
    """An element that is only introduced by its name ("BK is a bisector") still exists."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for mention in mentions.values():
            if mention.kind not in (None, "triangle") and mention.names:
                draft.ids(mention)
