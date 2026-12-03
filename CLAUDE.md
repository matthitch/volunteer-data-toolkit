# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

Reusable data quality and automation tools for nonprofit volunteer projects.

## Stack

- Python 3
- pandas
- DuckDB
- pytest

## Commands

Run these from the repo root in Windows PowerShell.

```powershell
# Set up a virtual environment (first time only)
python -m venv .venv

# Activate it (each new terminal)
.\.venv\Scripts\Activate.ps1

# Install the package in editable mode, plus dev tools (first time only)
# Dependencies live in pyproject.toml. Code edits apply without reinstalling.
pip install -e ".[dev]"

# Run all tests
pytest

# Run one test file, or one test
pytest tests/test_profile.py
pytest tests/test_profile.py::test_null_rates_returns_share_per_column

# Generate the fake messy roster (writes data/volunteer_roster_sample.csv)
python -m toolkit.make_sample
python -m toolkit.make_sample --rows 500 --seed 7

# Profile any CSV for data quality problems
python -m toolkit.profile data/volunteer_roster_sample.csv

# Find duplicate people in pairs, with the reason each pair matched
python -m toolkit.dedupe data/volunteer_roster_sample.csv

# Run a .sql file with DuckDB and print the result
python -m toolkit.run_sql sql/drills/day1_dedupe.sql
```

## Layout

- `src/toolkit/`: Code.
- `tests/`: Tests.
- `data/`: Local sample files. Ignored by git.

## Code

- Use Python with pandas for data work.
- Add type hints.
- Keep functions small and focused.
- Write tests with pytest.
- Every script must be runnable from the command line.

## Rules

- Never commit real data.
- Keep `data/` in `.gitignore`.
- Use only fake or public sample data.
