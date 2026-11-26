import sys

from geosolver.application.bank_cli import BankCli

sys.stdout.reconfigure(encoding="utf-8")
sys.exit(BankCli().run(sys.argv[1:]))
