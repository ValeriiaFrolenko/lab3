import argparse
import re
import sys
from pathlib import Path

import openpyxl

from geosolver.analysis.formal.analyzer import FormalAnalyzer
from geosolver.analysis.udpipe_client import UDPipeClient
from geosolver.preprocessing.preprocessor import Preprocessor

BANK_FILE = Path("bank/bank.xlsx")
RAW_OUTPUT_DIR = Path("data/conllu")
PREPROCESSED_OUTPUT_DIR = Path("data/conllu_preprocessed")
NUMBER_COLUMN = 0
CONDITION_COLUMN = 1
MODEL_COMMENT = re.compile(r"^# udpipe_model = (.+)$", re.MULTILINE)


def read_bank() -> list:
    workbook = openpyxl.load_workbook(BANK_FILE, read_only=True)
    sheet = workbook.worksheets[0]
    rows = list(sheet.iter_rows(min_row=2, values_only=True))
    return [(row[NUMBER_COLUMN], row[CONDITION_COLUMN]) for row in rows if row[CONDITION_COLUMN]]


def used_model(conllu: str) -> str:
    match = MODEL_COMMENT.search(conllu)
    return match.group(1).strip() if match else "unknown"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Run every bank condition through UDPipe and save CoNLL-U.")
    parser.add_argument("--preprocess", action="store_true",
                        help="run preprocessing and formal record analysis before UDPipe (default: send the raw condition text)")
    arguments = parser.parse_args()

    output_dir = PREPROCESSED_OUTPUT_DIR if arguments.preprocess else RAW_OUTPUT_DIR
    summary_file = output_dir / "all.txt"
    output_dir.mkdir(parents=True, exist_ok=True)
    client = UDPipeClient()
    preprocessor = Preprocessor() if arguments.preprocess else None
    formal_analyzer = FormalAnalyzer(preprocessor.rules.placeholder_pattern) if preprocessor else None

    parts = []
    for number, condition in read_bank():
        header = f"=== {number}: {condition}\n"
        text = str(condition)
        if preprocessor:
            preprocessed = preprocessor.process(text)
            formal = formal_analyzer.analyze(preprocessed.text, preprocessed.entities)
            text = formal.text
            header += (
                f"# preprocessed: {preprocessed.text}\n# entities: {preprocessed.entities}\n"
                f"# equations: {formal.equations}\n# sent to udpipe: {formal.text}\n"
            )
        result = client.conllu(text)
        if not parts:
            model_line = f"Model: {used_model(result)}"
            print(model_line)
            parts.append(model_line)
        (output_dir / f"{int(number):02d}.conllu").write_text(result, encoding="utf-8")
        parts.append(header + result)
        print(f"done {number}")
    summary_file.write_text("\n".join(parts), encoding="utf-8")
    print(f"Saved: {summary_file}")


if __name__ == "__main__":
    main()