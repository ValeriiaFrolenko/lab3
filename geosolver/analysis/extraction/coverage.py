from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.mentions import Mention
from geosolver.errors import ExtractionError
from geosolver.model.elements import Pointer
from geosolver.model.statements import Relation

PUNCTUATION = "PUNCT"
OPENING, CLOSING = "(", ")"


class LinkCheck:
    """When one element noun depends on another ("the altitude of the side AB"), some rule must have
    stated how the two are related. Without this the elements would be kept and their link lost."""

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
    """Every word, number and name must have been understood by a rule or be listed as carrying no
    information. Otherwise the problem is rejected: ignoring a word could change the answer."""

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
        lexicon = draft.lexicon
        return (
            token.key in draft.consumed or token.upos == PUNCTUATION or token.form in self._records
            or token.lemma in lexicon["free_words"]
            or (token.upos == "ADP" and token.lemma in lexicon["free_prepositions"])
        )

    def _record_context(self, sentence: Sentence, mentions: dict, draft: ProblemDraft) -> None:
        """"The side REC1" and "given REC1": the record itself carries the information."""
        for token in sentence.tokens:
            following = sentence.at(token.index + 1)
            mention = mentions.get(token.index)
            if mention is not None and following and following.form in self._records and not mention.role:
                draft.use(mention)
            verbs = draft.lexicon["value_verbs"]
            if token.lemma in verbs and any(c.form in self._records for c in sentence.children(token)):
                draft.consume(token)

    def _phrases(self, sentence: Sentence, draft: ProblemDraft) -> None:
        lemmas = [token.lemma for token in sentence.tokens]
        for phrase in draft.lexicon["free_phrases"]:
            for start in range(len(lemmas) - len(phrase) + 1):
                if lemmas[start:start + len(phrase)] == phrase:
                    draft.consume(*sentence.tokens[start:start + len(phrase)])
        self._unit_hint(sentence, draft)

    @staticmethod
    def _unit_hint(sentence: Sentence, draft: ProblemDraft) -> None:
        """"(in cm)" names the unit of the answer."""
        for token in sentence.tokens:
            window = [sentence.at(token.index + offset) for offset in range(4)]
            if None in window or window[0].form != OPENING or window[3].form != CLOSING:
                continue
            if window[1].lemma in draft.lexicon["bracketed_unit_hint"] and draft.lexicon.unit_of(window[2].form):
                draft.consume(window[1], window[2])
