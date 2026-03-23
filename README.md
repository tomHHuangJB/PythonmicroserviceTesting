# Python Microservice Testing Demo

This repo contains a FastAPI-based "orders-service" and a pytest-driven test framework to showcase integration, E2E, and performance testing.

## Quick Start
1) Setup env + deps: `make setup`
2) Start the service (terminal 1): `make run`
3) Run tests (terminal 2): `make test`

Optional details (if you want more control):
- Create venv: `python3 -m venv .venv`
- Activate venv: `source .venv/bin/activate`
- Install deps: `python3 -m pip install --upgrade pip && python3 -m pip install -r requirements.txt -r requirements-test.txt`
- Run service directly: `python -m uvicorn app.main:app --host 0.0.0.0 --port 8001`
- Run tests directly: `python3 -m pytest`
- Generate a JWT for local testing: `make token`

## Test Commands
This repo uses pytest markers. The default `pytest` run executes only **unit + integration** tests (set in `pytest.ini`).

Before running `make` targets, ensure the virtual environment is created and activated:
```
make setup
. .venv/bin/activate
```

Core suites:
- `make test` (unit + integration)
- `make unit` (unit only)
- `make integration` (integration only)
- `pytest -m "unit or integration"` (direct pytest)

Focused suites:
- `make data-quality`
- `make aws`
- `make contract`

E2E:
- `make e2e` (local app + inventory stub)
- `BASE_URL=... make e2e-remote`

Performance:
- `make perf` (headless)
- `make perf-browser` (UI)

Postgres integration tests:
- `docker compose up -d postgres`
- `DATABASE_URL=postgresql+psycopg2://test_user:test_pass@localhost:5432/test_db pytest -m integration`

Postgres ETL validation:
- `export POSTGRES_URL=postgresql+psycopg://test_user:test_pass@localhost:5432/test_db`
- `make postgres`

Note: local E2E/perf default to Postgres from docker compose unless `DATABASE_URL` is set.

Troubleshooting:
- `make: pytest: No such file or directory` means the venv is not activated. Run `. .venv/bin/activate` and retry.
- If `pip install` fails with `externally-managed-environment`, you are using a Homebrew-managed Python outside the virtual environment. Run `python3 -m venv .venv`, then `source .venv/bin/activate`, and rerun installs with `python3 -m pip ...`. Avoid `--break-system-packages` for this repo.
- If `source .venv/bin/activate` fails in `zsh` with `defining function based on alias 'deactivate'`, clear the shell alias first with `unalias deactivate 2>/dev/null`, then activate the venv again.
- If `pip` installs fail for another reason, ensure you are using Python 3.11+ and rerun `make setup`.
- `docker compose up` fails or Postgres is unreachable: ensure Docker Desktop is running and port `5432` is free.
- `make postgres` skips tests: confirm `POSTGRES_URL` is exported and the container is healthy.
- Port conflicts for local services: stop anything using ports `8000` or `9000`, or pass custom ports via the scripts.
- AWS tests use stubbed clients; no AWS credentials are required. If you see credential errors, ensure you didn't export `AWS_PROFILE` or configure a default profile.
- Marker tips: run a focused suite with `pytest -m aws`, `pytest -m data_quality`, or `pytest -m contract`. Combine markers with `and`/`or` (example: `pytest -m "integration and contract"`).

## Typical Demo Flow (Interview Walkthrough)
1) Setup + activate env:
```
make setup
. .venv/bin/activate
```
2) Run core automation suite:
```
make test
```
3) Demo ETL/data quality:
```
make data-quality
```
4) Demo AWS S3 + Lambda idempotency:
```
make aws
```
5) Optional Postgres demo:
```
docker compose up -d
export POSTGRES_URL=postgresql+psycopg://test_user:test_pass@localhost:5432/test_db
make postgres
```

Windows / cross-platform:
- `python scripts/run_e2e_local.py`
- `python scripts/run_app.py --port 8001`
- `python scripts/run_perf_local.py --headless -u 5 -r 1 -t 30s`
- `python scripts/run_perf_local.py` (UI mode)

Options (examples):
- `python scripts/run_e2e_local.py --app-port 8001 --inventory-port 9001`
- `python scripts/run_e2e_local.py --database-url sqlite:///./tmp-e2e.db`

## E2E Tests
Set the deployed URL before running:

```
BASE_URL=https://your-app-runner-url.example.com make e2e
```

## Local Postgres (Optional)
Use this when you want to run the API or ETL validation against Postgres.

1) Start Postgres:
```
docker compose up -d
```

2) Export connection for API:
```
export DATABASE_URL=postgresql+psycopg://test_user:test_pass@localhost:5432/test_db
```

3) Export connection for ETL tests (optional):
```
export POSTGRES_URL=postgresql+psycopg://test_user:test_pass@localhost:5432/test_db
```

4) Run Postgres tests:
```
make postgres
```

Note: integration tests truncate Postgres tables per test to keep runs isolated.
Note: integration tests force a per-test SQLite DB when `DATABASE_URL` is SQLite or unset.

## Rate Limiting (Defaults)
- Local dev: set `RATE_LIMIT_MAX=0` to disable throttling for tests/perf.
- Staging: `RATE_LIMIT_MAX=60`, `RATE_LIMIT_WINDOW=60`.
- Production: tune per traffic profile.

## Key Files
- `app/main.py`: FastAPI routes and orchestration
- `app/services/`: inventory client + order logic + audit writer
- `tests/`: unit, integration, e2e, performance
- `tests/integration/test_etl_validation.py`: CDC/SCD + reconciliation examples
- `tests/integration/test_postgres_etl_validation.py`: Postgres CDC/SCD + reconciliation examples
- `tests/integration/test_api_negative.py`: negative API cases (validation + error mapping)
- `tests/integration/test_api_error_contracts.py`: error response schema validation
- `tests/integration/test_api_inventory_timeout.py`: inventory timeout/network error cases
- `tests/integration/test_api_payload_property.py`: property-based payload validation
- `tests/unit/test_aws_s3_validation.py`: S3 validation with stubbed AWS calls
- `tests/unit/test_api_retry.py`: retry/backoff logic tests
- `tests/unit/test_api_contract_mocked.py`: mocked client + JSON schema checks
- `tests/unit/test_lambda_handler.py`: Lambda handler idempotency + S3 writes
- `tests/unit/test_etl_export_s3.py`: ETL export to S3 (stubbed)
- `tests/unit/test_scheduling.py`: scheduling window + backfill logic
- `pytest.ini`: default marker selection (`unit or integration`)
- `doc/testing_notes.md`: plain-English testing notes with diagrams
- `doc/test_strategy.md`: test strategy for this repo
- `doc/automation_architecture.md`: automation architecture diagram
- `doc/api_reference.md`: QA API reference (endpoints, errors, curl)

## Test Docs (Public)
Plans:
- `testdoc/test_plan_functional.md`
- `testdoc/test_plan_performance.md`
- `testdoc/test_plan_regression.md`
- `testdoc/test_plan_smoke.md`
- `testdoc/test_plan_security.md`

Test cases:
- `testdoc/test_cases_functional.md`
- `testdoc/test_cases_performance.md`
- `testdoc/test_cases_regression.md`
- `testdoc/test_cases_smoke.md`
- `testdoc/test_cases_security.md`

STLC:
- `testdoc/stlc_01_requirements_analysis.md`
- `testdoc/stlc_02_test_planning.md`
- `testdoc/stlc_03_test_design.md`
- `testdoc/stlc_04_test_environment_setup.md`
- `testdoc/stlc_05_test_execution.md`
- `testdoc/stlc_06_defect_management.md`
- `testdoc/stlc_07_test_closure.md`

## CI
GitHub Actions runs unit + integration tests on pushes and PRs:
- Workflow: `.github/workflows/ci.yml`
- Command: `pytest`

### E2E in CI
The workflow includes an `e2e` job that runs on PRs and pushes:

- On PRs/pushes, CI starts a local inventory stub and the orders service, then runs E2E against `http://localhost:8000`.
- Manual run: use **Run workflow** and set `base_url`.
- For remote E2E (staging/App Runner), set repo secret `E2E_BASE_URL` and the job will use it when provided.

The job executes:
- `pytest -m e2e`
