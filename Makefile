.PHONY: setup run test unit integration data-quality aws contract postgres e2e e2e-remote e2e-local perf perf-browser token

setup:
	python3 -m venv .venv
	. .venv/bin/activate && python3 -m pip install -r requirements.txt -r requirements-test.txt

run:
	. .venv/bin/activate && python scripts/run_app.py

test:
	pytest

unit:
	pytest -m unit

integration:
	pytest -m integration

data-quality:
	pytest -m data_quality

aws:
	pytest -m aws

contract:
	pytest -m contract

postgres:
	pytest -m postgres

e2e:
	python scripts/run_e2e_local.py --kill-port

e2e-remote:
	pytest -m e2e

e2e-local:
	python scripts/run_e2e_local.py

perf:
	python scripts/run_perf_local.py --kill-port -- --headless -u 5 -r 1 -t 30s

perf-browser:
	python scripts/run_perf_local.py --kill-port

token:
	python scripts/gen_jwt.py
