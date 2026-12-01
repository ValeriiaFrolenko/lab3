"""Запуск усього банку через конвеєр заради збереження розмітки.

`BankRunner` проганяє кожну задачу й зберігає те, що дав останній крок. Використовується для
наповнення снапшоту розміткою: після одного такого прогону банк можна розв'язувати офлайн.

Задача, яку система відхиляє на етапах аналізу, не зупиняє прогін: відмова — це результат, і
вона записується в підсумок. Інакше одна така задача не дала б обробити решту банку.
"""

import re
from pathlib import Path

from geosolver.errors import GeosolverError
from geosolver.model.state import ProblemState
from geosolver.pipeline.pipeline import Pipeline


class BankRunner:
    """Проганяє всі задачи банку через конвеєр і зберігає результати останнього кроку."""

    MODEL_COMMENT = re.compile(r"^# udpipe_model = (.+)$", re.MULTILINE)

    def __init__(self, pipeline: Pipeline, output_dir: Path, progress=print):
        self._pipeline = pipeline
        self._output_dir = Path(output_dir)
        self._progress = progress

    def run(self, tasks: list) -> Path:
        """Зберігає по файлу на задачу й повертає шлях до підсумкового файлу."""
        self._output_dir.mkdir(parents=True, exist_ok=True)
        results = [(task, self._run_task(task)) for task in tasks]
        summary = self._output_dir / "all.txt"
        summary.write_text(self._summary(results), encoding="utf-8")
        return summary

    def _run_task(self, task) -> ProblemState | str:
        """Одна задача: стан для підсумку й файл із розміткою, або причина відмови."""
        try:
            state = self._pipeline.run(task.text)
        except GeosolverError as error:
            self._progress(f"refused {task.number}: {error}")
            return f"refused: {error}"
        (self._output_dir / f"{task.number:02d}.conllu").write_text(state.conllu, encoding="utf-8")
        self._progress(f"done {task.number}")
        return state

    def _summary(self, results: list) -> str:
        """Підсумковий файл: назва моделі й короткий опис кожної задачи."""
        states = [state for _, state in results if isinstance(state, ProblemState)]
        parts = [self._model_line(states[0])] if states else []
        parts += [self._entry(task, state) for task, state in results]
        return "\n".join(parts)

    def _model_line(self, state: ProblemState) -> str:
        """Назва моделі, витягнута з розмітки."""
        match = self.MODEL_COMMENT.search(state.conllu)
        return f"Model: {match.group(1).strip() if match else 'unknown'}"

    @staticmethod
    def _entry(task, state) -> str:
        """Опис однієї задачи разом із її розміткою, або з причиною відмови."""
        if isinstance(state, str):
            return f"=== {task.number}: {task.text}\n# {state}"
        lines = [f"=== {task.number}: {task.text}"]
        if state.entities is not None:
            lines += [
                f"# entities: {dict(state.entities.names)}",
                f"# equations: {dict(state.equations)}",
                f"# sent to udpipe: {state.text}",
            ]
        return "\n".join(lines + [state.conllu])
