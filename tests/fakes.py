from geosolver.analysis.udpipe.source import ConlluSource


class FakeConlluSource(ConlluSource):
    """Stands in for UDPipe in tests: echoes the text, counts the calls."""

    def __init__(self):
        self.calls = 0

    @property
    def identity(self) -> str:
        return "fake"

    def conllu(self, text: str) -> str:
        self.calls += 1
        return f"# udpipe_model = fake\n# text = {text}\n"
