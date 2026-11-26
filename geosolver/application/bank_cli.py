import argparse
from pathlib import Path

from geosolver.application.factory import ApplicationFactory
from geosolver.bank.reader import BankReader
from geosolver.bank.runner import BankRunner


class BankCli:
    """Command line: runs the problem bank through UDPipe, with or without the earlier stages."""

    OUTPUT_DIRS = {"analysis": "data/conllu_preprocessed", "udpipe_only": "data/conllu"}

    def run(self, argv: list) -> int:
        arguments = self._parse(argv)
        name = "analysis" if arguments.preprocess else "udpipe_only"
        pipeline = ApplicationFactory().create_pipeline(name)
        tasks = BankReader(arguments.bank).read()
        summary = BankRunner(pipeline, Path(self.OUTPUT_DIRS[name])).run(tasks)
        print(f"Saved: {summary}")
        return 0

    @staticmethod
    def _parse(argv: list):
        parser = argparse.ArgumentParser(description="Run every bank condition through UDPipe and save CoNLL-U.")
        parser.add_argument("--preprocess", action="store_true",
                            help="run preprocessing and formal record extraction before UDPipe")
        parser.add_argument("--bank", default="bank/bank.xlsx", help="path to the problem bank")
        return parser.parse_args(argv)
