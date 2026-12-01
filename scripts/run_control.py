import sys

from geosolver.application.control_cli import ControlCli

sys.stdout.reconfigure(encoding="utf-8")
sys.exit(ControlCli().run(sys.argv[1:]))
