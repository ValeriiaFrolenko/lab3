"""Перевірка, що текст зрозуміли повністю.

Система не має права мовчки пропустити слово: саме через пропущене слово з'являються хибні
відповіді. Тому після всіх правил перевіряється два твердження:

* кожен токен або зрозумілий, або явно позначений як такий, що не несе інформації;
* коли один іменник-елемент залежить від іншого, якесь правило мусить бути встановило
  зв'язок між ними — інакше елементи лишилися б, а зв'язок загубився б.
"""

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.mentions import Mention
from geosolver.errors import ExtractionError
from geosolver.model.elements import Pointer
from geosolver.model.statements import Relation

PUNCTUATION = "PUNCT"
OPENING, CLOSING = "(", ")"


class LinkCheck:
    """Коли один іменник-елемент залежить від іншого («висота сторони AB»), якесь правило мусить
    сказати, як вони пов'язані. Без цього елементи лишилися б, а зв'язок між ними загубився б."""

    DEPENDENT = ("nmod", "obl")

    def check(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for mention in mentions.values():
            head = mentions.get(mention.token.head)
            if head is None or mention.token.relation not in self.DEPENDENT:
                continue
            if not all(self._is_element(item) for item in (head, mention)):
                continue
            if not self._linked(draft, head, mention):
                words = f"{head.token.form!r} and {mention.token.form!r}"
                raise ExtractionError(f"The link between {words} is not understood")

    @staticmethod
    def _is_element(mention: Mention) -> bool:
        return mention.measure is None and mention.kind not in (None, "triangle")

    @staticmethod
    def _linked(draft: ProblemDraft, first: Mention, second: Mention) -> bool:
        """Чи є відношення, яке з'єднує ці два елементи."""
        ends = (set(draft.known_ids(first)), set(draft.known_ids(second)))
        for fact in draft.facts:
            if not isinstance(fact, Relation):
                continue
            ids = {fact.subject, *[item for item in fact.objects if isinstance(item, str)]}
            if all(ids & end for end in ends):
                return True
            pointers = {item.kind for item in fact.objects if isinstance(item, Pointer)}
            if second.anaphoric and fact.subject in ends[0] and second.kind in pointers:
                return True
        return False


class CoverageCheck:
    """Кожне слово, число й назва мусять бути зрозумілими або явно позначені як такі, що не несуть
    інформації. Інакше задача відхиляється: пропущене слово могло б змінити відповідь."""

    def __init__(self, records: frozenset):
        self._records = records

    def check(self, sentences: tuple, mentions: list, draft: ProblemDraft) -> None:
        unknown = []
        for sentence, found in zip(sentences, mentions):
            self._record_context(sentence, found, draft)
            self._phrases(sentence, draft)
            unknown += [token.form for token in sentence.tokens if not self._understood(token, draft)]
        if unknown:
            raise ExtractionError(f"These parts of the text are not understood: {unknown}")
        for sentence, found in zip(sentences, mentions):
            LinkCheck().check(sentence, found, draft)

    def _understood(self, token: Token, draft: ProblemDraft) -> bool:
        """Токен або вжито правилом, або він не несе геометричного змісту."""
        lexicon = draft.lexicon
        return (
            token.key in draft.consumed or token.upos == PUNCTUATION or token.form in self._records
            or token.lemma in lexicon["free_words"]
            or (token.upos == "ADP" and token.lemma in lexicon["free_prepositions"])
        )

    def _record_context(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        """«Сторона REC1» і «задано REC1»: сам запис несе інформацію, а іменник біля нього — лише
        означення до нього."""
        for token in sentence.tokens:
            following = sentence.at(token.index + 1)
            mention = mentions.get(token.index)
            if mention is not None and following and following.form in self._records and not mention.role:
                draft.use(mention)
            verbs = draft.lexicon["value_verbs"]
            if token.lemma in verbs and any(c.form in self._records for c in sentence.children(token)):
                draft.consume(token)

    def _phrases(self, sentence: Sentence, draft: ProblemDraft) -> None:
        """Прибирає заздалегідь відомі фрази без геометричного змісту («за теоремою синусів»)."""
        lemmas = [token.lemma for token in sentence.tokens]
        for phrase in draft.lexicon["free_phrases"]:
            for start in range(len(lemmas) - len(phrase) + 1):
                if lemmas[start:start + len(phrase)] == phrase:
                    draft.consume(*sentence.tokens[start:start + len(phrase)])
        self._unit_hint(sentence, draft)

    @staticmethod
    def _unit_hint(sentence: Sentence, draft: ProblemDraft) -> None:
        """«(у см)» називає одиницю відповіді."""
        for token in sentence.tokens:
            window = [sentence.at(token.index + offset) for offset in range(4)]
            if None in window or window[0].form != OPENING or window[3].form != CLOSING:
                continue
            if window[1].lemma in draft.lexicon["bracketed_unit_hint"] and draft.lexicon.unit_of(window[2].form):
                draft.consume(window[1], window[2])
