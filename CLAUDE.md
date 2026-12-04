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

# Run the MCP server (stdio). Claude Code starts this itself once registered.
python -m toolkit.mcp_server
```

## MCP server

`src/toolkit/mcp_server.py` exposes two tools: `profile_csv(path)` and `find_duplicates(path)`. It uses the official MCP SDK, v2 API (`from mcp.server import MCPServer`).

- Privacy: results hold only counts, rates, column names, row numbers and IDs. Never names, emails, phones or full rows.
- Size: lists of rows, IDs and pairs stop at 50 entries, with `total` and `truncated`.
- Access: only CSVs inside this project folder. Set `VOLUNTEER_TOOLKIT_DATA_DIR` to allow one more folder. Relative paths start at the project folder.
- Never `print()` in the server. Stdout is the MCP transport.
- It is registered with Claude Code at local scope as `volunteer-toolkit`.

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
