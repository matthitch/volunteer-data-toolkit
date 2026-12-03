"""Profile any CSV for common data quality problems.

Prints:
- Row count.
- Null rate per column (blank and whitespace-only cells count as null).
- Likely duplicate people, in pairs with reasons (see toolkit.dedupe).
  Confirmed on same email, or same name plus phone. Name-only matches
  are listed separately for review.
- Invalid emails.

Name and email columns are found by their headers, so this works on
any CSV. Checks that need a missing column are skipped with a note.

Usage:
    python -m toolkit.profile path/to/file.csv
"""

import argparse
from pathlib import Path

import pandas as pd

from toolkit.cleaning import EMAIL_PATTERN, find_email_column, load_csv
from toolkit.dedupe import print_duplicates


def null_rates(df: pd.DataFrame) -> pd.Series:
    """Return the share of null cells in each column, from 0.0 to 1.0."""
    return df.isna().mean()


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
    print_duplicates(df)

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
