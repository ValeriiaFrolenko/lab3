"""Відношення між елементами трикутника.

Кожне правило тут відповідає одній конструкції: «висота до сторони», «бісектриса кута»,
«середня лінія, паралельна стороні», «сторона, що лежить проти кута». Правило створює
`Relation` у чернетці — саме з цих відношень розв'язувач розуміє, який відрізок до чого належить.
"""

from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.mentions import Mention
from geosolver.analysis.extraction.rules.base import ExtractionRule
from geosolver.model.facts import Quantity
from geosolver.model.statements import Relation, ValueFact


class DivideRule(ExtractionRule):
    """«Відрізки, на які бісектриса ділить сторону»."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        cevians = draft.schema.relation("divides").subjects
        for verb in [item for item in sentence.tokens if item.lemma in draft.lexicon["divide_verbs"]]:
            cevian = self.mention_child(sentence, verb, mentions, ("nsubj",), cevians)
            side = self.mention_child(sentence, verb, mentions, ("obj",), ("side",))
            if cevian is None or side is None:
                continue
            side_id = draft.one(side)
            draft.facts.append(Relation("divides", draft.one(cevian), (side_id,)))
            draft.consume(verb)
            self._part(sentence, verb, mentions, draft, side_id)

    def _part(self, sentence: Sentence, verb: Token, mentions: dict, draft: ProblemDraft, side_id: str) -> None:
        """Частина сторони, названа відрізком («AD=5 і DC=7»), належить цій стороні."""
        part = mentions.get(verb.head)
        pronoun = self.child_with_preposition(sentence, verb, draft.lexicon["divided_preposition"])
        if part is None or part.kind != "segment" or pronoun is None:
            return
        draft.consume(pronoun, sentence.preposition(pronoun))
        part.kind = draft.lexicon["part_noun_kind"]
        draft.facts.append(Relation("part_of", draft.one(part), (side_id,)))


class DrawnToRule(ExtractionRule):
    """«Висота, проведена до сторони», «висота до основи», «до гіпотенузи проведено медіану».
    Дієприкметник необов'язковий: саме «до» після відрізка вже каже, до якої сторони його проведено."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        preposition = draft.lexicon["drawn_to_preposition"]
        cevians = draft.schema.relation("drawn_to").subjects
        for word in [item for item in sentence.tokens if item.lemma in draft.lexicon["draw_words"]]:
            target = self.child_with_preposition(sentence, word, preposition)
            cevian = self._cevian(sentence, word, mentions, cevians)
            if target is not None and cevian is not None:
                self._relate(sentence, cevian, target, word, mentions, draft)
        for target in [item for item in sentence.tokens if self._is_target(sentence, item, preposition, draft)]:
            cevian = self._nearest(sentence, target, mentions, cevians, draft)
            if cevian is not None:
                self._relate(sentence, cevian, target, None, mentions, draft)

    @staticmethod
    def _relate(sentence: Sentence, cevian: Mention, target: Token, word: Token | None, mentions: dict,
                draft: ProblemDraft) -> None:
        """Записує відношення «відрізок проведено до сторони» і позначає токени зрозумілими."""
        objects = draft.target(sentence, target, mentions, "side")
        draft.facts.append(Relation("drawn_to", draft.one(cevian), tuple(objects)))
        draft.consume(word, sentence.preposition(target))
        if word is not None:
            draft.consume(*[item for item in sentence.children(word) if item.relation == "aux"])

    @staticmethod
    def _is_target(sentence: Sentence, token: Token, lemma: str, draft: ProblemDraft) -> bool:
        """Іменник у фразі «до …», якого ще не забрало інше правило й який не належить до
        прикметника на зразок «прилеглий до»."""
        word = sentence.preposition(token)
        if word is None or word.lemma != lemma or word.key in draft.consumed:
            return False
        head = sentence.head_of(token)
        return head is None or head.lemma not in draft.lexicon["adjacent_words"]

    def _nearest(self, sentence: Sentence, target: Token, mentions: dict, kinds, draft: ProblemDraft) -> Mention | None:
        """Відрізок, до якого належить фраза: його голова, або найближчий відрізок перед фразою. UDPipe
        часто приєднує фразу до дієслова замість іменника."""
        head = mentions.get(target.head)
        if head is not None:
            return head if head.kind in kinds else None
        earlier = [item for index, item in sorted(mentions.items()) if index < target.index and item.kind in kinds]
        return earlier[-1] if earlier else None

    def _cevian(self, sentence: Sentence, word: Token, mentions: dict, kinds) -> Mention | None:
        """Залежне слово від «проведено», якщо воно є, інакше найближчий відрізок перед ним. UDPipe
        часто приєднує дієприкметник до неправильного іменника, тому його голова не використовується."""
        dependent = self.mention_child(sentence, word, mentions, ("nsubj", "obj"), kinds)
        if dependent is not None:
            return dependent
        earlier = [item for index, item in sorted(mentions.items()) if index < word.index and item.kind in kinds]
        return earlier[-1] if earlier else None


class BisectsRule(ExtractionRule):
    """«Бісектриса кута B», «бісектриса цього кута», «бісектриса прямого кута»."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for bisector in [item for item in mentions.values() if item.kind == "bisector"]:
            angle = self.mention_child(sentence, bisector.token, mentions, ("nmod",), ("angle",))
            if angle is None:
                continue
            self._stated_value(sentence, angle, draft)
            objects = draft.target(sentence, angle.token, mentions, "angle")
            draft.facts.append(Relation("bisects", draft.one(bisector), tuple(objects)))

    @staticmethod
    def _stated_value(sentence: Sentence, angle: Mention, draft: ProblemDraft) -> None:
        """«Прямий кут»: прикметник задає міру кута, а не його роль."""
        for word in sentence.children(angle.token):
            stated = draft.lexicon.get("angle_values", word.lemma)
            if stated is None or word.relation != "amod":
                continue
            magnitude = draft.magnitudes(sentence, angle, {}, None)[0]
            draft.facts.append(ValueFact(magnitude, Quantity(stated["value"], stated["unit"])))
            draft.consume(word)


class ParallelRule(ExtractionRule):
    """«Середня лінія, паралельна стороні», «сторона, якій вона паралельна». Виконується після
    значень, щоб середня лінія з попереднього речення вже існувала."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for word in [item for item in sentence.tokens if item.lemma in draft.lexicon["parallel_words"]]:
            head = mentions.get(word.head)
            if head is None:
                continue
            if head.kind == "midline":
                self._direct(sentence, word, head, mentions, draft)
            elif head.kind == "side":
                line = self._governed(head, mentions, draft)
                if line is not None:
                    self._attached(word, line, head, draft)
                elif self._is_relative(sentence, word, draft):
                    self._relative(sentence, word, head, draft)

    @staticmethod
    def _governed(side: Mention, mentions: dict, draft: ProblemDraft) -> Mention | None:
        """«Середня лінія, паралельна стороні 14 см»: UDPipe приєднує іменник сторони до іменника
        середини як прикладку чи означення, тож саме прикладка називає лінію, яку описує прикметник."""
        parent = mentions.get(side.token.head)
        if parent is None or parent.kind != "midline" or side.token.relation == "nsubj":
            return None
        return parent

    def _attached(self, word: Token, line: Mention, side: Mention, draft: ProblemDraft) -> None:
        """Лінія паралельна стороні, названій прикладкою."""
        draft.facts.append(Relation("parallel_to", draft.one(line), (draft.one(side),)))
        draft.consume(word)

    @staticmethod
    def _is_relative(sentence: Sentence, word: Token, draft: ProblemDraft) -> bool:
        """Чи вводиться означення займенником «якій»."""
        return any(item.lemma == draft.lexicon["relative_pronoun"] for item in sentence.children(word))

    def _direct(self, sentence: Sentence, word: Token, line: Mention, mentions: dict, draft: ProblemDraft) -> None:
        """Прикметник стоїть безпосередньо на іменнику середини."""
        targets = [item for item in sentence.children(word) if item.relation in ("obj", "obl", "iobj")]
        if len(targets) != 1:
            return
        objects = draft.target(sentence, targets[0], mentions, "side")
        draft.facts.append(Relation("parallel_to", draft.one(line), tuple(objects)))
        draft.consume(word, sentence.preposition(targets[0]))

    @staticmethod
    def _relative(sentence: Sentence, word: Token, side: Mention, draft: ProblemDraft) -> None:
        """«Сторона, якій вона паралельна»: сторона й середня лінія названі раніше."""
        children = sentence.children(word)
        relative = [item for item in children if item.lemma == draft.lexicon["relative_pronoun"]]
        pronoun = [item for item in children if item.lemma in draft.lexicon["anaphoric_pronouns"]]
        lines = [item for item in draft.elements() if item.kind == "midline"]
        if len(relative) != 1 or len(pronoun) != 1 or len(lines) != 1:
            return
        draft.facts.append(Relation("parallel_to", lines[0].id, (draft.one(side),)))
        draft.consume(word, relative[0], pronoun[0])


class OppositeRule(ExtractionRule):
    """«Сторона, що лежить проти кута», «кут, що лежить проти катета»: підрядне речення каже, навпроти
    чого лежить названий елемент."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        preposition = draft.lexicon["opposite_preposition"]
        for verb in [item for item in sentence.tokens if item.lemma in draft.lexicon["lie_words"]]:
            target = self.child_with_preposition(sentence, verb, preposition)
            subject = self._subject(verb, mentions)
            if target is None or subject is None:
                continue
            objects = draft.target(sentence, target, mentions, mentions[target.index].kind if target.index in mentions else "side")
            draft.facts.append(Relation("opposite_to", draft.one(subject), tuple(objects)))
            draft.consume(verb, sentence.preposition(target))

    def _subject(self, verb: Token, mentions: dict) -> Mention | None:
        """Підрядне речення описує той іменник, від якого воно залежить («кут, що лежить …»)."""
        head = mentions.get(verb.head)
        return head if head is not None else None


class AngleLinkRule(ExtractionRule):
    """«Кут між ними», «прилеглий до катета»."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for angle in [item for item in mentions.values() if item.kind == "angle"]:
            self._between(sentence, angle, mentions, draft)
            self._adjacent(sentence, angle, mentions, draft)

    def _between(self, sentence: Sentence, angle: Mention, mentions: dict, draft: ProblemDraft) -> None:
        """«Кут між двома сторонами»."""
        preposition = draft.lexicon["between_preposition"]
        target = self.child_with_preposition(sentence, angle.token, preposition)
        if target is None:
            return
        objects = draft.target(sentence, target, mentions, "side", 2)
        draft.facts.append(Relation("between", draft.one(angle), tuple(objects)))
        draft.consume(sentence.preposition(target))

    def _adjacent(self, sentence: Sentence, angle: Mention, mentions: dict, draft: ProblemDraft) -> None:
        """«Кут, прилеглий до катета»."""
        for word in sentence.children(angle.token):
            if word.lemma not in draft.lexicon["adjacent_words"]:
                continue
            target = self.child_with_preposition(sentence, word, draft.lexicon["drawn_to_preposition"])
            if target is None:
                continue
            objects = draft.target(sentence, target, mentions, "side")
            draft.facts.append(Relation("adjacent_to", draft.one(angle), tuple(objects)))
            draft.consume(word, sentence.preposition(target))


class MidpointRule(ExtractionRule):
    """«M і N — середини сторін AB і BC»: точки й сторони зіставляються по порядку."""

    def apply(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        for noun in [item for item in sentence.tokens if item.lemma in draft.lexicon["midpoint_nouns"]]:
            points = self.mention_child(sentence, noun, mentions, ("nsubj",), ("point",))
            sides = self.mention_child(sentence, noun, mentions, ("nmod",), ("side", "segment"))
            if points is None or sides is None:
                continue
            point_ids, side_ids = draft.ids(points), draft.ids(sides)
            if len(point_ids) != len(side_ids):
                continue
            draft.facts.extend(Relation("midpoint_of", p, (s,)) for p, s in zip(point_ids, side_ids))
            draft.consume(noun, *[item for item in sentence.children(noun) if item.relation == "cop"])
