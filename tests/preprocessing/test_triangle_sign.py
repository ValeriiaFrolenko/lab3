"""The triangle sign (a triangle symbol before a name) is replaced by the word "triangle" in a case chosen
from the text before it. This file keeps the UDPipe markup of 12 phrases written three ways (see
scripts/compare_triangle_sign.py) and checks two things on it:
  - the preprocessing produces exactly the text that was marked up as "correct";
  - writing the word in a wrong case, or leaving it out, changes the result of the fact extraction.
The 12 phrases are too few to say how often a wrong case breaks a real problem."""
import re
from pathlib import Path

import pytest

from geosolver.analysis.udpipe.source import ConlluSource
from geosolver.application.factory import ApplicationFactory

DATA = Path(__file__).with_name("triangle_sign_parses.txt")


class Phrase:
    """One phrase of the data file: its text and the markup of each variant of the preprocessed text."""

    def __init__(self, number: int, text: str, variants: dict):
        self.number, self.text, self.variants = number, text, variants

    @classmethod
    def read_all(cls) -> list:
        blocks = re.split(r"^===== (\d+): ", DATA.read_text(encoding="utf-8"), flags=re.M)[1:]
        return [cls._parse(int(blocks[i]), blocks[i + 1]) for i in range(0, len(blocks), 2)]

    @classmethod
    def _parse(cls, number: int, block: str) -> "Phrase":
        text = block.split("\n", 1)[0]
        parts = re.split(r"^--- (correct|nominative|bare): ", block, flags=re.M)
        variants = {}
        for i in range(1, len(parts), 2):
            preprocessed, _, markup = parts[i + 1].partition("\n")
            variants[parts[i]] = (preprocessed, markup)
        return cls(number, text, variants)


PHRASES = Phrase.read_all()


class MarkupOfVariant(ConlluSource):
    """Answers with the markup of one variant whenever the text of the "correct" variant is asked."""

    identity = "triangle-sign-data"

    def __init__(self, variant: str):
        self._markup = {p.variants["correct"][0]: p.variants[variant][1] for p in PHRASES}

    def conllu(self, text: str) -> str:
        return self._markup[text]


class Extraction:
    """The result of the fact extraction on the markup of one variant."""

    @staticmethod
    def of(variant: str) -> dict:
        """For each phrase: the problem it gives, or the message of the refusal."""
        pipeline = ApplicationFactory(conllu_source=MarkupOfVariant(variant)).create_pipeline("extraction")
        return {phrase.number: Extraction._run(pipeline, phrase.text) for phrase in PHRASES}

    @staticmethod
    def _run(pipeline, text: str) -> tuple:
        try:
            problem = pipeline.run(text).problem
            return "problem", repr((problem.facts, problem.query))
        except Exception as error:  # a refusal is an ordinary outcome here
            return "refusal", str(error)


@pytest.fixture(scope="module")
def pipeline():
    return ApplicationFactory(conllu_source=MarkupOfVariant("correct")).create_pipeline("analysis")


@pytest.mark.parametrize("phrase", PHRASES, ids=lambda p: f"phrase {p.number}")
def test_preprocessing_gives_the_text_that_was_marked_up_as_correct(pipeline, phrase):
    assert pipeline.run(phrase.text).text == phrase.variants["correct"][0]


def test_there_are_phrases_in_the_data():
    assert len(PHRASES) == 12


def test_a_wrong_case_changes_the_extraction_of_some_phrases():
    correct, nominative = Extraction.of("correct"), Extraction.of("nominative")
    assert [n for n in correct if correct[n] != nominative[n]] == [1, 2, 4]


def test_a_wrong_case_turns_a_solved_phrase_into_a_refusal():
    correct, nominative = Extraction.of("correct"), Extraction.of("nominative")
    assert correct[1][0] == "problem" and nominative[1][0] == "refusal"


def test_leaving_the_word_out_is_worse_than_a_wrong_case():
    correct, bare = Extraction.of("correct"), Extraction.of("bare")
    changed = [n for n in correct if (correct[n][0] == "problem") != (bare[n][0] == "problem")]
    assert changed == [1, 3, 7]
