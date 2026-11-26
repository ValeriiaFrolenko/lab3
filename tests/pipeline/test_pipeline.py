import pytest

from geosolver.errors import PipelineError
from geosolver.model.state import ProblemState
from geosolver.pipeline.pipeline import Pipeline
from geosolver.pipeline.step import PipelineStep


class UpperCase(PipelineStep):
    name = "upper"
    requires = frozenset({"text"})
    provides = frozenset({"text"})

    def apply(self, state: ProblemState) -> ProblemState:
        return state.with_values(text=state.text.upper())


class NeedsEntities(PipelineStep):
    name = "needs_entities"
    requires = frozenset({"entities"})
    provides = frozenset({"text"})

    def apply(self, state: ProblemState) -> ProblemState:
        return state


class ChangesUndeclaredField(PipelineStep):
    name = "sloppy"
    requires = frozenset({"text"})
    provides = frozenset({"text"})

    def apply(self, state: ProblemState) -> ProblemState:
        return state.with_values(conllu="changed")


class ProvidesUnknownField(PipelineStep):
    name = "unknown_field"
    requires = frozenset()
    provides = frozenset({"no_such_field"})

    def apply(self, state: ProblemState) -> ProblemState:
        return state


def test_steps_run_in_order():
    state = Pipeline([UpperCase()]).run("abc")
    assert (state.raw_text, state.text) == ("abc", "ABC")


def test_missing_dependency_is_found_when_the_pipeline_is_created():
    with pytest.raises(PipelineError, match="needs_entities"):
        Pipeline([NeedsEntities()])


def test_step_changing_an_undeclared_field_is_rejected_when_it_runs():
    with pytest.raises(PipelineError, match="conllu"):
        Pipeline([ChangesUndeclaredField()]).run("abc")


def test_step_providing_an_unknown_field_is_rejected():
    with pytest.raises(PipelineError, match="no_such_field"):
        Pipeline([ProvidesUnknownField()])


def test_state_is_not_modified_by_a_step():
    state = ProblemState.start("abc")
    UpperCase().apply(state)
    assert state.text == "abc"
