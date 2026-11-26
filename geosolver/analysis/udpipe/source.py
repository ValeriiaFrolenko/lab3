from abc import ABC, abstractmethod


class ConlluSource(ABC):
    """Anything that turns text into CoNLL-U markup."""

    @property
    @abstractmethod
    def identity(self) -> str:
        """Identifies the model; used in cache keys so that results of different models never mix."""

    @abstractmethod
    def conllu(self, text: str) -> str:
        """CoNLL-U markup of the text."""
