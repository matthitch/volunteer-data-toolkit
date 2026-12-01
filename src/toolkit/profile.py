"""Profile any CSV for common data quality problems.

Prints:
- Row count.
- Null rate per column (blank and whitespace-only cells count as null).
- Likely duplicate people, matched on name or email after cleanup.
- Invalid emails.

Name and email columns are found by their headers, so this works on
any CSV. Checks that need a missing column are skipped with a note.

Usage:
    python -m toolkit.profile path/to/file.csv
"""

import argparse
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


def null_rates(df: pd.DataFrame) -> pd.Series:
    """Return the share of null cells in each column, from 0.0 to 1.0."""
    return df.isna().mean()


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


def _rows_sharing_key(df: pd.DataFrame, key: pd.Series, label: str) -> pd.DataFrame:
    """Return rows whose non-null key appears more than once."""
    repeated = key.notna() & key.duplicated(keep=False)
    matches = df[repeated].copy()
    matches.insert(0, "match_key", key[repeated])
    matches.insert(0, "matched_on", label)
    return matches


def find_duplicate_people(df: pd.DataFrame) -> pd.DataFrame:
    """Return rows that likely belong to the same person.

    A row is flagged if its cleaned full name or cleaned email matches
    another row. Each match type is listed separately, so one row can
    appear twice (once for name, once for email). Same name with a
    different email may be two different people, so review by hand.
    """
    groups = []
    name_key = full_name_key(df)
    if name_key is not None:
        groups.append(_rows_sharing_key(df, name_key, "name"))
    email_column = find_email_column(df)
    if email_column:
        groups.append(_rows_sharing_key(df, _normalize(df[email_column]), "email"))
    if not groups:
        return pd.DataFrame(columns=["matched_on", "match_key", *df.columns])
    result = pd.concat(groups)
    return result.sort_values(["matched_on", "match_key"], kind="stable")


def find_invalid_emails(df: pd.DataFrame) -> pd.DataFrame:
    """Return rows whose email is present but not a valid shape.

    Blank emails are not flagged here. They show up in the null rates.
    """
    email_column = find_email_column(df)
    if email_column is None:
        return pd.DataFrame(columns=df.columns)
    emails = df[email_column].str.strip()
    invalid = emails.notna() & ~emails.fillna("").str.match(EMAIL_PATTERN)
    return df[invalid]


def print_report(df: pd.DataFrame, path: str | Path) -> None:
    """Print the full profile report for one CSV."""
    print(f"Profile of {path}")
    print(f"\nRows: {len(df)}")

    print("\nNull rate per column:")
    print(null_rates(df).map("{:.1%}".format).to_string())

    print("\nLikely duplicate people:")
    if full_name_key(df) is None and find_email_column(df) is None:
        print("  Skipped: no name or email columns found.")
    else:
        duplicates = find_duplicate_people(df)
        if duplicates.empty:
            print("  None found.")
        else:
            print(f"  {len(duplicates)} rows flagged")
            print(duplicates.to_string(index=False))

    print("\nInvalid emails:")
    if find_email_column(df) is None:
        print("  Skipped: no email column found.")
    else:
        invalid = find_invalid_emails(df)
        if invalid.empty:
            print("  None found.")
        else:
            print(f"  {len(invalid)} rows flagged")
            print(invalid.to_string(index=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="Profile a CSV for data quality problems.")
    parser.add_argument("csv_path", type=Path, help="Path to the CSV file to profile.")
    args = parser.parse_args()

    df = load_csv(args.csv_path)
    print_report(df, args.csv_path)


if __name__ == "__main__":
    main()
