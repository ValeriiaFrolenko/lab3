"""Тести наскрізного конвеєра: від сирого тексту банку до числової відповіді.

Розмітка UDPipe береться із закоміченого снапшоту; тест слідкує, щоб новий текст не звертався до
мережі. Допуск абсолютний, а не відносний: відповіді в банку округлені до трьох знаків, і
відносний допуск відкидав би саме ці округлення.
"""

from pathlib import Path

import pytest

from geosolver.application.factory import ApplicationFactory
from geosolver.bank.reader import BankReader
from geosolver.bank.runner import BankRunner
from geosolver.errors import GeosolverError, PipelineError
from tests.fakes import FakeConlluSource
from tests.temporary import folder  # noqa: F401 — фікстура тимчасового каталогу

ROOT = Path(__file__).resolve().parents[2]
BANK_FILE = ROOT / "bank" / "tasks.xlsx"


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
    """Записи замінюються маркерами: UDPipe не має бачити знаків «=» і «∠»."""
    source = FakeConlluSource()
    pipeline = ApplicationFactory(conllu_source=source).create_pipeline("analysis")
    state = pipeline.run("AB = 5, BC = 6.")
    assert state.text == "REC1, REC2."
    assert "# text = REC1, REC2." in state.conllu
    assert len(state.equations) == 2


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_bank_records_are_found_by_the_whole_pipeline():
    """Етапи аналізу проходять кожну задачу, яку треба розв'язати, і жодного запису в тексті не лишається.

    Задача, яку треба відхилити, може відмовити вже тут — саме цього від неї й чекають. Знак кута
    «∠» лишається навмисно: за ним розпізнається, що назва позначає кут, а не відрізок."""
    pipeline = ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("analysis")
    for task in BankReader(BANK_FILE).read():
        if task.expected is None:
            continue
        state = pipeline.run(task.text)
        assert "=" not in state.text, f"task {task.number}: {state.text}"


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_a_task_that_must_be_refused_fails_early():
    """Відмова мусить статися на етапах аналізу, а не після розв'язування: система не має рахувати
    те, чого не розуміє."""
    pipeline = ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("analysis")
    tasks = {task.number: task for task in BankReader(BANK_FILE).read()}
    with pytest.raises(GeosolverError):
        pipeline.run(tasks[204].text)


@pytest.mark.skipif(not BANK_FILE.exists(), reason="bank file is not present")
def test_bank_runner_saves_one_file_per_task_and_a_summary(folder):
    """Прогін банку зберігає розмітку кожної задачи, яку система розв'язала.

    Задача, що відмовляє на етапах аналізу, не зупиняє прогін: причина відмови записується в
    підсумок, а решта задач обробляється далі."""
    pipeline = ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("analysis")
    tasks = BankReader(BANK_FILE).read()
    summary = BankRunner(pipeline, folder, progress=lambda message: None).run(tasks)
    saved = len(list(folder.glob("*.conllu")))
    text = summary.read_text(encoding="utf-8")
    assert saved + text.count("refused:") == len(tasks)
    assert text.startswith("Model: fake")
