import argparse
import hashlib
from pathlib import Path

from geosolver.application.factory import ApplicationFactory
from geosolver.bank.control import ControlEvaluator, ControlReader


class ControlCli:
    """Command line: solves the control set with the real UDPipe service and reports the verdict of every task.
    The markup of the tasks is saved into the committed snapshot, so that later runs need no service."""

    REPORT = Path("data/control_report.txt")

    def run(self, argv: list) -> int:
        arguments = self._parse(argv)
        source = ApplicationFactory().create_snapshot_writer()
        pipeline = ApplicationFactory(conllu_source=source).create_pipeline("solve")
        results = ControlEvaluator(pipeline).run(ControlReader(arguments.control).read())
        text = self._report(results, Path(arguments.control))
        self.REPORT.parent.mkdir(parents=True, exist_ok=True)
        self.REPORT.write_text(text, encoding="utf-8")
        print(text)
        return 0

    @staticmethod
    def _report(results: list, control: Path) -> str:
        counts = ControlEvaluator.counts(results)
        digest = hashlib.sha256(control.read_bytes()).hexdigest()[:12]
        lines = [f"Control set {control} (sha256 {digest}), {len(results)} tasks"]
        lines += [f"{verdict}: {counts[verdict]}" for verdict in ControlEvaluator.VERDICTS]
        for result in results:
            if result.verdict != "correct":
                lines.append(f"[{result.verdict}] {result.task.number}: {result.task.text}\n    {result.detail}")
        return "\n".join(lines)

    @staticmethod
    def _parse(argv: list):
        parser = argparse.ArgumentParser(description="Solve the control set and count correct, refused, wrong.")
        parser.add_argument("--control", default="control/control.xlsx", help="path to the control set")
        return parser.parse_args(argv)
