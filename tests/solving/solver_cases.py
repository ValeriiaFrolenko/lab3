import json
from pathlib import Path
from geosolver.bank.reader import BankReader
from geosolver.binding.binder import Binder
from geosolver.ontology.ontology import Ontology
from geosolver.solving.solver import Solver
from tests.binding.problem_builder import ProblemBuilder
ROOT = Path(__file__).resolve().parents[2]
class SolverCases:
    """Problems for the solver tests: the hand-made facts of the bank and small problems written inline."""
    @staticmethod
    def bank_cases() -> list:
        return json.loads((ROOT / "tests" / "binding" / "problem_cases.json").read_text(encoding="utf-8"))
    @staticmethod
    def bank_answers() -> dict:
        """Task number -> (number, unit id) for the bank set."""
        tasks = BankReader(ROOT / "bank" / "tasks.xlsx").read("bank")
        return {task.number: (task.expected, task.unit) for task in tasks}

    @staticmethod
    def solve(spec: dict, ontology: Ontology | None = None):
        ontology = ontology or Ontology.load()
        return Solver(ontology).solve(Binder(ontology).bind(ProblemBuilder.build(spec)))
