import sys

from geosolver.application.analysis_cli import AnalysisCli

sys.stdout.reconfigure(encoding="utf-8")
sys.exit(AnalysisCli().run(sys.argv[1:]))
