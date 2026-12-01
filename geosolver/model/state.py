from dataclasses import dataclass, field, fields, replace
from types import MappingProxyType

from geosolver.model.answer import Answer
from geosolver.model.entities import EntityTable
from geosolver.model.statements import Problem


@dataclass(frozen=True)
class ProblemState:
    """Everything the pipeline knows about one problem. Steps read it and return a new one."""
    raw_text: str
    text: str
    entities: EntityTable | None = None
    equations: dict = field(default_factory=dict)  # record marker -> tuple of Equation, read only
    conllu: str | None = None
    problem: Problem | None = None  # elements, facts and the query
    answer: Answer | None = None

    INITIAL_FIELDS = frozenset({"raw_text", "text"})

    def __post_init__(self):
        object.__setattr__(self, "equations", MappingProxyType(dict(self.equations)))

    @classmethod
    def start(cls, raw_text: str) -> "ProblemState":
        return cls(raw_text=raw_text, text=raw_text)

    @classmethod
    def field_names(cls) -> frozenset:
        return frozenset(item.name for item in fields(cls))

    def with_values(self, **values) -> "ProblemState":
        return replace(self, **values)

    def changed_fields(self, other: "ProblemState") -> frozenset:
        return frozenset(
            item.name for item in fields(self) if getattr(self, item.name) != getattr(other, item.name)
        )
