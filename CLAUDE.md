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

# Install dependencies
pip install -r requirements.txt

# Code lives in src/, so point Python at it (each new terminal)
$env:PYTHONPATH = "src"

# Run all tests
pytest

# Run one test file, or one test
pytest tests/test_example.py
pytest tests/test_example.py::test_name

# Run a script as a module
python -m toolkit.example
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
