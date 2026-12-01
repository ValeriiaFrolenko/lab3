"""Читання CoNLL-U у дерево залежностей.

UDPipe повертає текст у форматі CoNLL-U: один рядок на токен, колонки розділені табуляцією,
речення розділяються порожнім рядком, рядки з `#` — коментарі. Цей модуль зберігає лише ті
колонки, які потрібні видобуванню фактів, і дає зручні операції над деревом: голова, діти,
прийменник біля іменника.
"""

from dataclasses import dataclass

from geosolver.errors import ExtractionError

COLUMNS = 10


@dataclass(frozen=True)
class Token:
    """Один токен речення з мінімумом морфологічної та синтаксичної інформації."""

    sentence: int
    index: int  # позиція в реченні, починаючи з 1
    form: str  # слово як воно стоїть у тексті
    lemma: str  # лема, приведена до нижнього регістру
    upos: str  # частина мови в Universal Dependencies: NOUN, ADJ, NUM, ADP, VERB…
    head: int  # індекс голови; 0 — корінь речення
    deprel: str  # синтаксичний зв'язок із головою
    number: str | None = None  # ознака числа: Sing, Plur

    @property
    def key(self) -> tuple:
        """Унікальний ключ токена: номер речення й позиція в ньому."""
        return (self.sentence, self.index)

    @property
    def relation(self) -> str:
        """Синтаксичний зв'язок без підтипу: `nsubj:pass` — це `nsubj`."""
        return self.deprel.partition(":")[0]


class Sentence:
    """Речення як послідовність токенів."""

    def __init__(self, tokens: list):
        self.tokens = tuple(tokens)

    def at(self, index: int) -> Token | None:
        """Токен за позицією, або None, якщо позиція поза межами речення."""
        return self.tokens[index - 1] if 1 <= index <= len(self.tokens) else None

    def head_of(self, token: Token) -> Token | None:
        """Голова токена в дереві залежностей."""
        return self.at(token.head)

    def children(self, token: Token) -> tuple:
        """Усі токени, які безпосередньо залежать від заданого."""
        return tuple(item for item in self.tokens if item.head == token.index)

    def preposition(self, token: Token) -> Token | None:
        """Прийменник, приєднаний до токена (зв'язок `case`)."""
        return next((item for item in self.children(token) if item.relation == "case"), None)


class ConlluReader:
    """Читає текст CoNLL-U, повернутий UDPipe. Зберігає лише колонки, потрібні видобуванню."""

    def read(self, conllu: str) -> tuple:
        """Усі речення розмітки в порядку тексту."""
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
        if not columns[0].isdigit():  # складні токени (діапазони) і порожні вузли пропускаємо
            return []
        lemma = columns[2].lower()
        features = dict(item.split("=", 1) for item in columns[5].split("|") if "=" in item)
        return [Token(sentence, int(columns[0]), columns[1], lemma, columns[3], int(columns[6]), columns[7],
                      features.get("Number"))]
