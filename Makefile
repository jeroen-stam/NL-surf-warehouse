.PHONY: setup lint format test ingest ingest-fixtures dbt-deps dbt-build dbt-rebuild docs all

PYTHON ?= python3
VENV_BIN := .venv/bin
VENV_PYTHON := $(VENV_BIN)/python
RUFF := $(VENV_BIN)/ruff
SQLFLUFF := $(VENV_BIN)/sqlfluff
PYTEST := $(VENV_BIN)/pytest
DBT ?= $(VENV_BIN)/dbt
DBT_PROJECT_DIR := dbt_project
DBT_PROFILE_DIR := dbt_project

setup:
	@if [ ! -x $(VENV_PYTHON) ]; then $(PYTHON) -m venv .venv; fi
	$(VENV_PYTHON) -m ensurepip --upgrade
	$(VENV_PYTHON) -m pip install -e ".[dev]"
	@if [ ! -f $(DBT_PROJECT_DIR)/profiles.yml ]; then cp $(DBT_PROJECT_DIR)/profiles.yml.example $(DBT_PROJECT_DIR)/profiles.yml; fi
	$(VENV_PYTHON) -m ingestion.load_raw --source all --start 2026-12-14 --end 2026-12-14 --fixtures

lint:
	$(RUFF) check ingestion tests scripts
	$(SQLFLUFF) lint --dialect duckdb dbt_project/models dbt_project/macros dbt_project/tests

format:
	$(RUFF) format ingestion tests scripts
	$(SQLFLUFF) format --dialect duckdb dbt_project/models dbt_project/macros dbt_project/tests

test:
	$(PYTEST)

# Live ingestion, e.g. make ingest START=2026-11-01 END=2026-11-30
ingest:
	@if [ -z "$(START)" ] || [ -z "$(END)" ]; then echo "Usage: make ingest START=YYYY-MM-DD END=YYYY-MM-DD"; exit 1; fi
	$(VENV_PYTHON) -m ingestion.load_raw --source all --start $(START) --end $(END)

ingest-fixtures:
	$(VENV_PYTHON) -m ingestion.load_raw --source all --start 2026-12-14 --end 2026-12-14 --fixtures

dbt-deps:
	$(DBT) deps --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)

dbt-build:
	$(DBT) seed --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)
	$(DBT) build --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)

# Rebuild everything, including the incremental fact table. Needed after a
# seed change (spots, sectors, rules): an incremental run only reprocesses
# the last 3 days.
dbt-rebuild:
	$(DBT) seed --full-refresh --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)
	$(DBT) build --full-refresh --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)

docs:
	$(DBT) docs generate --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)

all: lint test ingest-fixtures dbt-deps dbt-build
