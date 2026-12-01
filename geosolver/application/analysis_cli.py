from geosolver.application.factory import ApplicationFactory
from geosolver.errors import GeosolverError


class AnalysisCli:
    """Command line: shows what the analysis stages make of one problem text."""

    def run(self, argv: list) -> int:
        text = " ".join(argv).strip()
        if not text:
            print('Usage: python -m geosolver "problem text"')
            return 1
        try:
            state = ApplicationFactory().create_pipeline("solve").run(text)
        except GeosolverError as error:
            print(f"{type(error).__name__}: {error}")
            return 1
        print(f"Text sent to UDPipe: {state.text}")
        print(f"Entities: {dict(state.entities.names)}")
        print(f"Equations: {dict(state.equations)}")
        for element in state.problem.elements:
            print(f"Element: {element}")
        for fact in state.problem.facts:
            print(f"Fact: {fact}")
        print(f"Query: {state.problem.query}")
        print(f"Answer: {state.answer.value:.10g} {state.answer.unit or ''}")
        return 0
