import re
import sys
from pathlib import Path

import openpyxl

from geosolver.analysis.udpipe_client import UDPipeClient

BANK_FILE = Path("bank/bank.xlsx")
OUTPUT_DIR = Path("data/conllu")
SUMMARY_FILE = OUTPUT_DIR / "all.txt"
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
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    client = UDPipeClient()
    parts = []
    model_line = None
    for number, condition in read_bank():
        result = client.conllu(str(condition))
        if model_line is None:
            model_line = f"Model: {used_model(result)}"
            print(model_line)
            parts.append(model_line)
        (OUTPUT_DIR / f"{int(number):02d}.conllu").write_text(result, encoding="utf-8")
        parts.append(f"=== {number}: {condition}\n{result}")
        print(f"done {number}")
    SUMMARY_FILE.write_text("\n".join(parts), encoding="utf-8")
    print(f"Saved: {SUMMARY_FILE}")


if __name__ == "__main__":
    main()