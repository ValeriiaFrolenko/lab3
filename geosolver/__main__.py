"""Точка входу: `python -m geosolver "текст задачи"`.

Запускає командний рядок аналізу й друкує все, що етапи конвеєра зробили з текстом, разом з
відповіддю.
"""

import sys

from geosolver.application.analysis_cli import AnalysisCli

sys.stdout.reconfigure(encoding="utf-8")
sys.exit(AnalysisCli().run(sys.argv[1:]))
