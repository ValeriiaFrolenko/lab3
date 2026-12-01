"""Що саме потрібно знайти.

Запит можна поставити двома способами: наказом («Знайдіть висоту») або питанням («Чому дорівнює
периметр?»). Правило розпізнає обидві форми й перетворює їх на `Query` — що саме вимірювати й на
якому елементі. Назва після знака кута (∠B) вважається кутом, а без знака (AB) — відрізком.
"""

import re

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.referents import Referents
from geosolver.analysis.extraction.rules.base import ExtractionRule
from geosolver.errors import ExtractionError
from geosolver.model.elements import Element, Magnitude
from geosolver.model.statements import Query


class QueryRule(ExtractionRule):
    """Що потрібно знайти: об'єкт «знайдіть» або підмет «чому дорівнює …?»."""

    POINT = re.compile(r"[A-Z]")

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for verb in [item for item in sentence.tokens if item.lemma in draft.lexicon["query_verbs"]]:
            objects = [child for child in sentence.children(verb) if child.relation == "obj"]
            if len(objects) != 1 or any(child.relation == "conj" for child in sentence.children(objects[0])):
                raise ExtractionError("Exactly one thing to find is supported")
            draft.queries.append(Query(self._magnitude(sentence, objects[0], mentions, draft)))
            draft.consume(verb)
        self._questions(sentence, mentions, draft)

    def _questions(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        """Питальна форма: «Чому дорівнює периметр?»."""
        for verb in [item for item in sentence.tokens if item.lemma in draft.lexicon["question_verbs"]]:
            children = sentence.children(verb)
            word = next((item for item in children if item.form.lower() in draft.lexicon["question_words"]), None)
            subjects = [child for child in children if child.relation == "nsubj"]
            if word is None:
                continue
            if len(subjects) != 1 or any(child.relation == "conj" for child in sentence.children(subjects[0])):
                raise ExtractionError("Exactly one thing to find is supported")
            draft.queries.append(Query(self._magnitude(sentence, subjects[0], mentions, draft)))
            draft.consume(verb, word)

    def _magnitude(self, sentence: Sentence, token: Token, mentions: dict, draft: ProblemDraft) -> Magnitude:
        """Вимірювана величина для слова запиту."""
        if token.form in draft.entities:
            if self._follows_angle_sign(sentence, token, draft):
                return self._angle(token, draft)
            return self._segment(token, draft)
        mention = Referents(draft).of(sentence, token, mentions)
        if mention is None:
            raise ExtractionError(f"Do not understand what has to be found: {token.form!r}")
        if mention.count != 1:
            raise ExtractionError(f"Finding several elements is not supported: {mention.token.form!r}")
        return draft.magnitudes(sentence, mention, mentions, None if mention.measure else 1)[0]

    @staticmethod
    def _follows_angle_sign(sentence: Sentence, token: Token, draft: ProblemDraft) -> bool:
        """Чи стоїть перед назвою знак кута."""
        previous = sentence.at(token.index - 1)
        return previous is not None and previous.form in draft.lexicon["angle_signs"]

    def _angle(self, token: Token, draft: ProblemDraft) -> Magnitude:
        """Назва після знака кута: одна літера вершини або три літери."""
        name = draft.entities[token.form]
        if len(self.POINT.findall(name)) not in (1, 3):
            raise ExtractionError(f"{name!r} cannot name an angle")
        identifier = f"query:{name}"
        draft.add_element(token.key + (0,), Element(identifier, "angle", name=name))
        draft.consume(token)
        return Magnitude(identifier, "degrees")

    def _segment(self, token: Token, draft: ProblemDraft) -> Magnitude:
        """Сама лише назва з двох точок — це відрізок; якщо обидві точки є вершинами, то це сторона."""
        name = draft.entities[token.form]
        points = self.POINT.findall(name)
        if len(points) != 2:
            raise ExtractionError(f"It is not clear what {name!r} denotes: a segment or an angle")
        kind = "side" if set(points) <= set(draft.triangle_name()) else draft.schema.generic_kind
        identifier = f"query:{name}"
        draft.add_element(token.key + (0,), Element(identifier, kind, name=name))
        draft.consume(token)
        return Magnitude(identifier, "length")
