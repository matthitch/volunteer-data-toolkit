"""Example tool: count missing values in each column of a CSV file.

Usage:
    python -m toolkit.example path/to/file.csv
"""

import argparse

import pandas as pd


def count_missing(df: pd.DataFrame) -> pd.Series:
    """Return the number of missing values in each column."""
    return df.isna().sum()


def main() -> None:
    parser = argparse.ArgumentParser(description="Count missing values per column in a CSV.")
    parser.add_argument("csv_path", help="Path to the CSV file to check.")
    args = parser.parse_args()

    df = pd.read_csv(args.csv_path)
    print(count_missing(df).to_string())


if __name__ == "__main__":
    main()
