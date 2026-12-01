"""Run a .sql file with DuckDB and print the result.

If the file has several statements, they all run in order and the
result of the last one is printed. Relative paths inside the SQL
(like 'data/file.csv') resolve from the folder you run the command in.

Usage:
    python -m toolkit.run_sql drill.sql
"""

import argparse
import sys
from pathlib import Path

import duckdb


def run_sql_file(path: str | Path) -> str:
    """Run the SQL in `path` and return the result as a printable table."""
    sql = Path(path).read_text(encoding="utf-8")
    with duckdb.connect() as con:
        return str(con.sql(sql))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a .sql file with DuckDB and print the result.")
    parser.add_argument("sql_path", type=Path, help="Path to the .sql file to run.")
    args = parser.parse_args()

    if not args.sql_path.is_file():
        sys.exit(f"File not found: {args.sql_path}")

    try:
        print(run_sql_file(args.sql_path))
    except duckdb.Error as error:
        sys.exit(f"DuckDB error in {args.sql_path}:\n{error}")


if __name__ == "__main__":
    main()
