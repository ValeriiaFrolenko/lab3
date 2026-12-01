from dataclasses import dataclass, field

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.lexicon import Lexicon


@dataclass
class Mention:
    """A noun that denotes elements of the triangle, with everything its modifiers say about them."""
    token: Token
    kind: str | None = None  # None: a figure measure, or a circle whose kind is not stated
    role: str | None = None
    selector: str | None = None
    measure: str | None = None  # perimeter, area, radius, diameter
    count: int | None = 1  # None: a plural whose number is not stated
    names: list = field(default_factory=list)  # placeholder tokens
    classes: list = field(default_factory=list)
    anaphoric: bool = False
    counted: bool = False  # the number of elements is written as a word
    triangle: str = "T"
    used: list = field(default_factory=list)  # modifier tokens that were understood


class MentionFinder:
    """Creates mentions from the nouns of a sentence that the lexicon knows."""

    def __init__(self, lexicon: Lexicon, entity_names: dict):
        self._lexicon = lexicon
        self._entities = entity_names

    def find(self, sentence: Sentence) -> dict:
        found = {}
        for token in sentence.tokens:
            mention = self._mention(token)
            if mention is not None:
                self._modifiers(sentence, mention)
                self._names(sentence, mention)
                found[token.index] = mention
        return found

    def _mention(self, token: Token) -> Mention | None:
        if token.upos != "NOUN":
            return None
        if self._lexicon.has("measures", token.lemma):
            return Mention(token, measure=self._lexicon.get("measures", token.lemma))
        if not self._lexicon.has("elements", token.lemma):
            return None
        entry = self._lexicon.get("elements", token.lemma)
        return Mention(token, kind=entry["kind"], role=entry.get("role"))

    def _modifiers(self, sentence: Sentence, mention: Mention) -> None:
        for child in sentence.children(mention.token):
            if self._modifier(mention, child):
                mention.used.append(child)
        if mention.kind is None and mention.measure is None:
            self._following_modifier(sentence, mention)
        if not mention.counted and mention.token.number == "Plur":
            mention.count = None

    def _following_modifier(self, sentence: Sentence, mention: Mention) -> None:
        """"The circle, inscribed in ...": UDPipe may attach the participle to the noun before the circle.
        A word that follows the noun, with at most a comma between them, still describes it."""
        index = mention.token.index + 1
        if sentence.at(index) is not None and sentence.at(index).form == ",":
            index += 1
        word = sentence.at(index)
        if word is not None and word.lemma in (self._lexicon.get("kind_modifiers", mention.token.lemma) or {}):
            if self._modifier(mention, word):
                mention.used.append(word)

    def _modifier(self, mention: Mention, child: Token) -> bool:
        lemma, lexicon = child.lemma, self._lexicon
        if lemma in (lexicon.get("kind_modifiers", mention.token.lemma) or {}):
            mention.kind = lexicon.get("kind_modifiers", mention.token.lemma)[lemma]
        elif mention.kind == "triangle" and lexicon.has("classes", lemma):
            mention.classes.append(lexicon.get("classes", lemma))
        elif lexicon.has("roles", lemma):
            mention.role = lexicon.get("roles", lemma)
        elif lexicon.has("selectors", lemma) and child.upos == "ADJ":
            mention.selector = lexicon.get("selectors", lemma)
        elif lemma in lexicon["anaphoric_determiners"]:
            mention.anaphoric = True
        elif lemma in lexicon["cardinals"] and child.upos in ("NUM", "DET"):
            mention.count, mention.counted = lexicon.get("cardinals", lemma), True
        else:
            return lemma in lexicon["neutral_modifiers"] or lemma in lexicon["neutral_determiners"]
        return True

    def _names(self, sentence: Sentence, mention: Mention) -> None:
        """Names written after the noun ("sides AB and BC") or before it with a dash ("BD - bisector").
        Word order is used here because UDPipe attaches placeholders unreliably."""
        index = mention.token.index + 1
        while self._is_name(sentence.at(index)):
            mention.names.append(sentence.at(index))
            link = sentence.at(index + 1)
            if link is None or link.form not in self._lexicon["name_links"]:
                break
            index += 2
        before, dash = sentence.at(mention.token.index - 2), sentence.at(mention.token.index - 1)
        if not mention.names and dash and dash.form in self._lexicon["dashes"] and self._is_name(before):
            mention.names.append(before)
        if len(mention.names) > 1:
            mention.count = len(mention.names)

    def _is_name(self, token: Token | None) -> bool:
        return token is not None and token.form in self._entities
