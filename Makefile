.PHONY: setup lint format test ingest-fixtures dbt-deps dbt-build docs all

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
	$(VENV_PYTHON) -m ingestion.load_raw --source all --start 2024-01-01 --end 2024-01-02 --fixtures

lint:
	$(RUFF) check ingestion tests
	$(SQLFLUFF) lint --dialect duckdb dbt_project/models dbt_project/macros dbt_project/tests

format:
	$(RUFF) format ingestion tests
	$(SQLFLUFF) format --dialect duckdb dbt_project/models dbt_project/macros dbt_project/tests

test:
	$(PYTEST)

ingest-fixtures:
	$(VENV_PYTHON) -m ingestion.load_raw --source all --start 2024-01-01 --end 2024-01-02 --fixtures

dbt-deps:
	$(DBT) deps --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)

dbt-build:
	$(DBT) seed --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)
	$(DBT) build --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)

docs:
	$(DBT) docs generate --project-dir $(DBT_PROJECT_DIR) --profiles-dir $(DBT_PROFILE_DIR)

all: lint test ingest-fixtures dbt-deps dbt-build
