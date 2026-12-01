from dataclasses import dataclass

from geosolver.errors import ExtractionError

COLUMNS = 10


@dataclass(frozen=True)
class Token:
    sentence: int
    index: int  # 1-based position in the sentence
    form: str
    lemma: str
    upos: str
    head: int
    deprel: str
    number: str | None = None  # the Number feature: Sing, Plur

    @property
    def key(self) -> tuple:
        return (self.sentence, self.index)

    @property
    def relation(self) -> str:
        """The dependency relation without its subtype: nsubj:pass is nsubj."""
        return self.deprel.partition(":")[0]


class Sentence:
    def __init__(self, tokens: list):
        self.tokens = tuple(tokens)

    def at(self, index: int) -> Token | None:
        return self.tokens[index - 1] if 1 <= index <= len(self.tokens) else None

    def head_of(self, token: Token) -> Token | None:
        return self.at(token.head)

    def children(self, token: Token) -> tuple:
        return tuple(item for item in self.tokens if item.head == token.index)

    def preposition(self, token: Token) -> Token | None:
        return next((item for item in self.children(token) if item.relation == "case"), None)


class ConlluReader:
    """Reads the CoNLL-U text UDPipe returns. Only the columns the extraction needs are kept."""

    def read(self, conllu: str) -> tuple:
        sentences, tokens = [], []
        for line in conllu.splitlines() + [""]:
            if not line.strip():
                if tokens:
                    sentences.append(Sentence(tokens))
                tokens = []
            elif not line.startswith("#"):
                tokens += self._token(line, len(sentences))
        return tuple(sentences)

    @staticmethod
    def _token(line: str, sentence: int) -> list:
        columns = line.split("\t")
        if len(columns) != COLUMNS:
            raise ExtractionError(f"Not a CoNLL-U line: {line!r}")
        if not columns[0].isdigit():  # multiword token ranges and empty nodes
            return []
        lemma = columns[2].lower()
        features = dict(item.split("=", 1) for item in columns[5].split("|") if "=" in item)
        return [Token(sentence, int(columns[0]), columns[1], lemma, columns[3], int(columns[6]), columns[7],
                      features.get("Number"))]
