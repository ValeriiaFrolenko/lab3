import argparse
import hashlib
from pathlib import Path

from geosolver.application.factory import ApplicationFactory
from geosolver.bank.control import ControlEvaluator
from geosolver.bank.reader import BankReader


class ControlCli:
    """Command line: solves tasks of the bank with the UDPipe service and reports the verdicts. The markup
    of the tasks is saved into the committed snapshot, so that later runs need no service."""

    REPORT_DIR = Path("data/reports")

    def run(self, argv: list) -> int:
        arguments = self._parse(argv)
        source = ApplicationFactory().create_snapshot_writer()
        pipeline = ApplicationFactory(conllu_source=source).create_pipeline("solve")
        results = ControlEvaluator(pipeline).run(BankReader(arguments.bank).read(arguments.task_set))
        text = self._report(results, Path(arguments.bank), arguments)
        self.REPORT_DIR.mkdir(parents=True, exist_ok=True)
        name = f"{Path(arguments.bank).stem}_{arguments.task_set or 'all'}.txt"
        (self.REPORT_DIR / name).write_text(text, encoding="utf-8")
        print(text)
        return 0

    @staticmethod
    def _report(results: list, bank: Path, arguments) -> str:
        counts = ControlEvaluator.counts(results)
        digest = hashlib.sha256(bank.read_bytes()).hexdigest()[:12]
        lines = [f"Bank {bank} (sha256 {digest}), set {arguments.task_set or 'all'}, {len(results)} tasks"]
        lines += [f"{verdict}: {counts[verdict]}" for verdict in ControlEvaluator.VERDICTS]
        for result in results:
            if arguments.show_all or result.verdict != "correct":
                lines.append(f"[{result.verdict}] {result.task.number}: {result.task.text}\n    {result.detail}")
        return "\n".join(lines)

    @staticmethod
    def _parse(argv: list):
        parser = argparse.ArgumentParser(description="Solve the tasks and count correct, refused, wrong.")
        parser.add_argument("--bank", default="bank/tasks.xlsx", help="path to the problem bank")
        parser.add_argument("--set", dest="task_set", choices=("bank", "dev", "holdout"),
                            help="solve only one set of the bank")
        parser.add_argument("--all", dest="show_all", action="store_true",
                            help="report every task, not only the ones that are not correct")
        return parser.parse_args(argv)
