"""Gets UDPipe markup for three ways of writing a triangle sign, so that they can be compared.

Each line of the phrase file is written with the correct case of the word "triangle". The script
builds three variants of the preprocessed text:
  correct     - the word in the correct case (the reference);
  nominative  - the word always in the nominative (what happens when the case is guessed wrong);
  bare        - no word at all, only the placeholder of the triangle name.
"""
import re
import sys
from pathlib import Path

from geosolver.analysis.udpipe.rest_source import RestUDPipeSource
from geosolver.analysis.udpipe.settings import UDPipeSettings
from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.application.factory import ApplicationFactory
from geosolver.preprocessing.rules import Rules


class NoMarkup(ConlluSource):
    identity = "none"

    def conllu(self, text: str) -> str:
        return ""


class TriangleSignComparison:
    PHRASES = Path(__file__).with_name("triangle_sign_phrases.txt")
    OUTPUT = Path(__file__).parents[1] / "tests" / "preprocessing" / "triangle_sign_parses.txt"

    def __init__(self, source: ConlluSource):
        self._source = source
        # The analysis pipeline runs with a stub source: only its preprocessed text is needed here.
        self._preprocessing = ApplicationFactory(conllu_source=NoMarkup()).create_pipeline("analysis")

    def run(self) -> Path:
        lines = self.PHRASES.read_text(encoding="utf-8").splitlines()
        blocks = [self._compare(number, line) for number, line in enumerate(lines, start=1) if line.strip()]
        self.OUTPUT.write_text("\n".join(blocks), encoding="utf-8")
        return self.OUTPUT

    def _compare(self, number: int, phrase: str) -> str:
        state = self._preprocessing.run(phrase)
        parts = [f"===== {number}: {phrase}", f"entities: {dict(state.entities.names)}"]
        for title, text in self._variants(state).items():
            parts += [f"--- {title}: {text}", self._source.conllu(text)]
        print(f"done {number}")
        return "\n".join(parts)

    @staticmethod
    def _variants(state) -> dict:
        # The word and the placeholder of a three-letter name that follows it.
        triangles = [key for key, name in state.entities.names.items() if len(re.findall("[A-Z]", name)) == 3]
        names = "|".join(re.escape(key) for key in triangles)
        stem = re.escape(Rules.load().triangle_signs.default.strip())
        word = re.compile(rf"\b({stem})\w* (?=(?:{names})\b)")
        return {
            "correct": state.text,
            "nominative": word.sub(r"\1 ", state.text),
            "bare": word.sub("", state.text),
        }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    comparison = TriangleSignComparison(RestUDPipeSource(UDPipeSettings.load()))
    print(f"Saved: {comparison.run()}")
