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
ID_HEADERS = {"volunteer_id", "id", "member_id", "person_id"}


def load_csv(path: str | Path) -> pd.DataFrame:
    """Read a CSV as text and treat blank or whitespace-only cells as null."""
    df = pd.read_csv(path, dtype=str)
    return df.replace(r"^\s*$", pd.NA, regex=True)


def _clean_header(column: str) -> str:
    """Lowercase a header and swap spaces for underscores."""
    return column.strip().lower().replace(" ", "_")


def _find_column(df: pd.DataFrame, headers: set[str]) -> str | None:
    """Return the first column whose cleaned header is in `headers`."""
    for column in df.columns:
        if _clean_header(column) in headers:
            return column
    return None


def find_email_column(df: pd.DataFrame) -> str | None:
    """Return the first column with 'email' in its header, if any."""
    for column in df.columns:
        if "email" in column.lower():
            return column
    return None


def find_phone_column(df: pd.DataFrame) -> str | None:
    """Return the first column with 'phone' in its header, if any."""
    for column in df.columns:
        if "phone" in column.lower():
            return column
    return None


def find_id_column(df: pd.DataFrame) -> str | None:
    """Return the volunteer ID column, if any.

    Prefers a known ID header, then the first header ending in '_id'.
    A plain 'id' substring is not enough, so 'paid' never counts.
    """
    known = _find_column(df, ID_HEADERS)
    if known:
        return known
    for column in df.columns:
        if _clean_header(column).endswith("_id"):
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


def email_key(df: pd.DataFrame) -> pd.Series | None:
    """Build a cleaned email key per row, or None if no email column.

    Emails that are not a valid shape become null, so junk like
    'n/a' can never link two people.
    """
    column = find_email_column(df)
    if column is None:
        return None
    emails = _normalize(df[column])
    valid = emails.fillna("").str.match(EMAIL_PATTERN)
    return emails.where(valid)


def phone_key(df: pd.DataFrame) -> pd.Series | None:
    """Build a digits-only phone key per row, or None if no phone column.

    An 11-digit number starting with 1 is treated as US and loses the 1.
    Blank phones become null, so they never match anything.
    """
    column = find_phone_column(df)
    if column is None:
        return None
    digits = df[column].str.replace(r"\D", "", regex=True)
    us_with_country_code = (digits.str.len() == 11) & digits.str.startswith("1")
    digits = digits.mask(us_with_country_code.fillna(False), digits.str[1:])
    return digits.where(digits.fillna("") != "")
