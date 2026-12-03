"""Shared helpers for loading CSVs and building cleaned match keys.

Columns are found by their headers, so these work on any CSV.
"""

import re
from pathlib import Path

import pandas as pd

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

FIRST_NAME_HEADERS = {"first_name", "firstname", "first", "given_name"}
LAST_NAME_HEADERS = {"last_name", "lastname", "last", "surname", "family_name"}
FULL_NAME_HEADERS = {"name", "full_name", "fullname"}


def load_csv(path: str | Path) -> pd.DataFrame:
    """Read a CSV as text and treat blank or whitespace-only cells as null."""
    df = pd.read_csv(path, dtype=str)
    return df.replace(r"^\s*$", pd.NA, regex=True)


def _find_column(df: pd.DataFrame, headers: set[str]) -> str | None:
    """Return the first column whose cleaned header is in `headers`."""
    for column in df.columns:
        if column.strip().lower().replace(" ", "_") in headers:
            return column
    return None


def find_email_column(df: pd.DataFrame) -> str | None:
    """Return the first column with 'email' in its header, if any."""
    for column in df.columns:
        if "email" in column.lower():
            return column
    return None


def _normalize(values: pd.Series) -> pd.Series:
    """Lowercase, trim, and collapse inner spaces so near-matches line up."""
    return values.str.lower().str.strip().str.replace(r"\s+", " ", regex=True)


def full_name_key(df: pd.DataFrame) -> pd.Series | None:
    """Build a cleaned full-name key per row, or None if no name columns."""
    first = _find_column(df, FIRST_NAME_HEADERS)
    last = _find_column(df, LAST_NAME_HEADERS)
    if first and last:
        return _normalize(df[first] + " " + df[last])
    full = _find_column(df, FULL_NAME_HEADERS)
    if full:
        return _normalize(df[full])
    return None
