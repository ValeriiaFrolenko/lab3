from geosolver.analysis.extraction.conllu import Sentence, Token
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.mentions import Mention


class Referents:
    """The mention a word stands for. "The length of the median" and "one of the sides" are about the
    median and the side."""

    def __init__(self, draft: ProblemDraft):
        self._draft = draft

    def of(self, sentence: Sentence, token: Token, mentions: dict) -> Mention | None:
        if token.index in mentions:
            return mentions[token.index]
        lexicon = self._draft.lexicon
        transparent = token.lemma in lexicon["transparent_nouns"]
        if not transparent and token.lemma not in lexicon["partitive_heads"]:
            return None
        for child in sentence.children(token):
            if child.index in mentions and child.relation == "nmod" and self._allowed(sentence, token, child):
                self._draft.consume(token)
                self._consume_neutral(sentence, token)
                return mentions[child.index]
        return None

    def _allowed(self, sentence: Sentence, head: Token, child: Token) -> bool:
        preposition = sentence.preposition(child)
        if head.lemma in self._draft.lexicon["transparent_nouns"]:
            return preposition is None
        return preposition is not None and preposition.lemma in self._draft.lexicon["partitive_prepositions"]

    def _consume_neutral(self, sentence: Sentence, token: Token) -> None:
        neutral = self._draft.lexicon["neutral_modifiers"]
        self._draft.consume(*[child for child in sentence.children(token) if child.lemma in neutral])
