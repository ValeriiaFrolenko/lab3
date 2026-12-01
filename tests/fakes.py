"""Підроблені джерела розмітки для тестів.

Тести не повинні ходити в мережу. `FakeConlluSource` віддає замість розмітки сам текст і рахує
звертання — цього достатньо, щоб перевірити, що конвеєр справді питає джерело.
"""

from geosolver.analysis.udpipe.source import ConlluSource


class FakeConlluSource(ConlluSource):
    """Замінює UDPipe в тестах: повторює текст, рахує звертання."""

    def __init__(self):
        self.calls = 0

    @property
    def identity(self) -> str:
        return "fake"

    def conllu(self, text: str) -> str:
        self.calls += 1
        return f"# udpipe_model = fake\n# text = {text}\n"
