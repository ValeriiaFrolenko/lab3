from pathlib import Path

import pytest

from geosolver.application.factory import ApplicationFactory
from geosolver.bank.reader import BankReader
from geosolver.bank.runner import BankRunner
from geosolver.errors import PipelineError
from tests.fakes import FakeConlluSource

BANK_FILE = Path(__file__).resolve().parents[2] / "bank" / "tasks.xlsx"
EXPECTED_RECORDS_IN_BANK = {1: 2, 2: 1, 3: 1, 4: 2, 5: 3, 6: 2, 9: 1}


def test_pipelines_are_described_in_the_config_and_expand_includes():
    factory = ApplicationFactory(conllu_source=FakeConlluSource())
    assert factory.create_pipeline("analysis").step_names == (
        "normalize_characters", "replace_triangle_signs", "remove_service_phrases", "fix_homoglyphs",
        "extract_entities", "normalize_units", "fix_spacing", "extract_formal_records", "parse_udpipe",
    )


def test_unknown_pipeline_is_rejected():
    with pytest.raises(PipelineError):
        ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("missing")


def test_udpipe_receives_the_text_with_records_masked():
    source = FakeConlluSource()
    pipeline = ApplicationFactory(conllu_source=source).create_pipeline("analysis")
    state = pipeline.run("AB = 5, BC = 6.")
    assert state.text == "REC1, REC2."
    assert "# text = REC1, REC2." in state.conllu
    assert len(state.equations) == 2


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_bank_records_are_found_by_the_whole_pipeline():
    pipeline = ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("analysis")
    for task in BankReader(BANK_FILE).read("bank"):
        state = pipeline.run(task.text)
        assert len(state.equations) == EXPECTED_RECORDS_IN_BANK.get(task.number, 0), f"task {task.number}"
        assert not any(symbol in state.text for symbol in "=+\u2220"), f"task {task.number}: {state.text}"


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_bank_runner_saves_one_file_per_task_and_a_summary(tmp_path):
    pipeline = ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("analysis")
    tasks = BankReader(BANK_FILE).read("bank")
    summary = BankRunner(pipeline, tmp_path, progress=lambda message: None).run(tasks)
    assert len(list(tmp_path.glob("*.conllu"))) == len(tasks)
    assert summary.read_text(encoding="utf-8").startswith("Model: fake")
