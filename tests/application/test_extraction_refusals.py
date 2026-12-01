"""Видобування мусить відмовити, а не промовчати.

Справжню розмітку банку псують по одному способу за раз: додають невідоме слово, міняють
прийменник, забирають слово, яке вводить відношення. В усіх випадках система мусить відмовити з
поясненням, а не проігнорувати те, чого не зрозуміла: саме з проігнорованого слова беруться
хибні відповіді.
"""

import pytest

from geosolver.application.factory import ApplicationFactory
from geosolver.errors import ExtractionError
from tests.application.test_extraction import CASES, TASKS, SnapshotOnly

UNKNOWN = "{index}\txyz\txyz\t{upos}\t_\t_\t{head}\t{relation}\t_\t_"


@pytest.fixture(scope="module")
def stages():
    factory = ApplicationFactory(conllu_source=SnapshotOnly())
    return factory.create_pipeline("analysis"), factory.create_fact_extractor_step()


def with_extra_word(conllu: str, upos: str, relation: str) -> str:
    """Додає невідоме слово, яке залежить від першого слова першого речення."""
    sentence, separator, rest = conllu.partition("\n\n")
    count = sum(1 for line in sentence.splitlines() if line.split("\t")[0].isdigit())
    extra = UNKNOWN.format(index=count + 1, upos=upos, head=1, relation=relation)
    return sentence + "\n" + extra + separator + rest


@pytest.mark.parametrize("number", [case["task"] for case in CASES])
@pytest.mark.parametrize("upos, relation", [("PART", "advmod"), ("ADJ", "amod"), ("NOUN", "nmod"), ("NUM", "nummod")])
def test_an_unknown_word_is_never_ignored(stages, number, upos, relation):
    analysis, extraction = stages
    state = analysis.run(TASKS[number])
    damaged = state.with_values(conllu=with_extra_word(state.conllu, upos, relation))
    with pytest.raises(ExtractionError):
        extraction.apply(damaged)


@pytest.mark.parametrize("number, word, replacement", [
    (13, "з", "за"),  # «один з боків» не має читатися, якщо прийменник інший
    (8, "до", "при"),  # «проведено до» з іншим прийменником
    (18, "між", "при"),  # «кут між ними»
])
def test_another_preposition_is_not_read_as_the_known_one(stages, number, word, replacement):
    analysis, extraction = stages
    state = analysis.run(TASKS[number])
    damaged = state.conllu.replace(f"\t{word}\t{word}\tADP", f"\t{replacement}\t{replacement}\tADP")
    assert damaged != state.conllu
    with pytest.raises(ExtractionError):
        extraction.apply(state.with_values(conllu=damaged))


@pytest.mark.parametrize("number, verb", [(7, "проведений"), (9, "середина"), (6, "ділити")])
def test_a_relation_that_is_not_stated_is_not_invented(stages, number, verb):
    analysis, extraction = stages
    state = analysis.run(TASKS[number])
    damaged = state.conllu.replace(f"\t{verb}\t", "\txyz\t")
    assert damaged != state.conllu
    with pytest.raises(ExtractionError):
        extraction.apply(state.with_values(conllu=damaged))
