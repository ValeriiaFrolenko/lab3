import json
from pathlib import Path
import openpyxl
from geosolver.binding.binder import Binder
from geosolver.ontology.ontology import Ontology
from geosolver.solving.solver import Solver
from tests.binding.problem_builder import ProblemBuilder
ROOT = Path(__file__).resolve().parents[2]
class SolverCases:
    """Problems for the solver tests: the hand-made facts of the bank and small problems written inline."""
    UNITS = {"°": "deg", "см": "cm", "см²": "cm2"}
    @staticmethod
    def bank_cases() -> list:
        return json.loads((ROOT / "tests" / "binding" / "problem_cases.json").read_text(encoding="utf-8"))
    @classmethod
    def bank_answers(cls) -> dict:
        """Task number -> (number, unit id) from the answer columns of bank/bank.xlsx."""
        sheet = openpyxl.load_workbook(ROOT / "bank" / "bank.xlsx", read_only=True).worksheets[0]
        rows = sheet.iter_rows(min_row=2, values_only=True)
        return {int(row[0]): (float(row[7]), cls.UNITS[row[8]]) for row in rows if row[0]}
    @staticmethod
    def solve(spec: dict, ontology: Ontology | None = None):
        ontology = ontology or Ontology.load()
        return Solver(ontology).solve(Binder(ontology).bind(ProblemBuilder.build(spec)))
