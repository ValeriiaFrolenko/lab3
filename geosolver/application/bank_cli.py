"""Командний рядок для наповнення снапшоту розміткою.

Проганяє банк через UDPipe з препроцесингом (або без нього) і зберігає результат, щоб пізніші
прогони могли працювати офлайн, не звертаючись до сервісу.
"""

import argparse
from pathlib import Path

from geosolver.application.factory import ApplicationFactory
from geosolver.bank.reader import BankReader
from geosolver.bank.runner import BankRunner


class BankCli:
    """Командний рядок: проганяє банк задач через UDPipe з етапами препроцесингу або без них."""

    OUTPUT_DIRS = {"analysis": "data/conllu_preprocessed", "udpipe_only": "data/conllu"}

    def run(self, argv: list) -> int:
        arguments = self._parse(argv)
        name = "analysis" if arguments.preprocess or arguments.snapshot else "udpipe_only"
        pipeline = self._factory(arguments.snapshot).create_pipeline(name)
        tasks = BankReader(arguments.bank).read()
        summary = BankRunner(pipeline, Path(self.OUTPUT_DIRS[name])).run(tasks)
        print(f"Saved: {summary}")
        return 0

    @staticmethod
    def _factory(snapshot: bool) -> ApplicationFactory:
        if not snapshot:
            return ApplicationFactory()
        return ApplicationFactory(conllu_source=ApplicationFactory().create_snapshot_writer())

    @staticmethod
    def _parse(argv: list):
        parser = argparse.ArgumentParser(description="Run every bank condition through UDPipe and save CoNLL-U.")
        parser.add_argument("--preprocess", action="store_true",
                            help="run preprocessing and formal record extraction before UDPipe")
        parser.add_argument("--snapshot", action="store_true",
                            help="also save the markup of the analysis pipeline to data/udpipe_snapshot")
        parser.add_argument("--bank", default="bank/tasks.xlsx", help="path to the problem bank")
        return parser.parse_args(argv)
