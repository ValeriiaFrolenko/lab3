from geosolver.application.factory import ApplicationFactory


class AnalysisCli:
    """Command line: shows what the analysis stages make of one problem text."""

    def run(self, argv: list) -> int:
        text = " ".join(argv).strip()
        if not text:
            print('Usage: python -m geosolver "problem text"')
            return 1
        state = ApplicationFactory().create_pipeline("analysis").run(text)
        print(f"Text sent to UDPipe: {state.text}")
        print(f"Entities: {dict(state.entities.names)}")
        print(f"Equations: {dict(state.equations)}")
        return 0
