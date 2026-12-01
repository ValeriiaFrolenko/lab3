"""Допоміжні засоби для тестів розв'язувача.

`SolverCases` дає дві різні речі: задачі з ручними фактами (щоб перевірити математику окремо від
розбору тексту) і очікувані відповіді з банку (щоб перевірити, що саме ці числа система й мусить
давати).
"""

import json
from pathlib import Path

from geosolver.bank.reader import BankReader
from geosolver.binding.binder import Binder
from geosolver.ontology.ontology import Ontology
from geosolver.solving.solver import Solver
from tests.binding.problem_builder import ProblemBuilder

ROOT = Path(__file__).resolve().parents[2]


class SolverCases:
    """Задачі для тестів розв'язувача: ручні факти з банку й невеликі задачі, написані просто тут."""

    @staticmethod
    def bank_cases() -> list:
        """Задачі з фактами, описаними вручну."""
        return json.loads((ROOT / "tests" / "binding" / "problem_cases.json").read_text(encoding="utf-8"))

    @staticmethod
    def bank_answers() -> dict:
        """Номер задачи -> очікувані значення й одиниця з банку."""
        tasks = BankReader(ROOT / "bank" / "tasks.xlsx").read()
        return {task.number: (task.expected, task.unit) for task in tasks}

    @staticmethod
    def solve(spec: dict, ontology: Ontology | None = None):
        """Розв'язує задачу, описану фактами вручну."""
        ontology = ontology or Ontology.load()
        return Solver(ontology).solve(Binder(ontology).bind(ProblemBuilder.build(spec)))
