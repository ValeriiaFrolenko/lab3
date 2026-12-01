"""Конвеєр обробки задачі.

`Pipeline` виконує кроки в заданому порядку і двічі перевіряє контракт між ними:

* під час створення — кожне поле з `requires` має бути доступним після попередніх кроків;
* під час запуску — крок не має права змінити поле, якого немає в його `provides`.

Така перевірка не дає конвеєру мовчки зламатися, коли кроки переставили або додали новий.
"""

from geosolver.errors import PipelineError
from geosolver.model.state import ProblemState


class Pipeline:
    """Виконує кроки в заданому порядку й стежить за контрактом кожного кроку."""

    def __init__(self, steps):
        self._steps = tuple(steps)
        self._check_dependencies()

    @property
    def step_names(self) -> tuple:
        """Назви кроків у порядку виконання — для діагностики й тестів."""
        return tuple(step.name for step in self._steps)

    def run(self, raw_text: str) -> ProblemState:
        """Проганяє сирий текст через усі кроки й повертає кінцевий стан."""
        state = ProblemState.start(raw_text)
        for step in self._steps:
            state = self._apply(step, state)
        return state

    def _check_dependencies(self) -> None:
        """Перевіряє, що кожен крок отримує потрібні йому поля від попередніх кроків."""
        available = set(ProblemState.INITIAL_FIELDS)
        for step in self._steps:
            unknown = step.provides - ProblemState.field_names()
            missing = step.requires - available
            if unknown or missing:
                raise PipelineError(
                    f"Step {step.name!r}: unknown fields {sorted(unknown)}, "
                    f"fields no earlier step provides {sorted(missing)}"
                )
            available |= step.provides

    @staticmethod
    def _apply(step, state: ProblemState) -> ProblemState:
        """Виконує крок і перевіряє, що він змінив лише оголошені поля."""
        result = step.apply(state)
        undeclared = state.changed_fields(result) - step.provides
        if undeclared:
            raise PipelineError(f"Step {step.name!r} changed undeclared fields {sorted(undeclared)}")
        return result
