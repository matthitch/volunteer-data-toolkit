"""MCP server that exposes the profile and dedupe checks as tools.

Tools:
- profile_csv(path): row count, columns, null rates, invalid emails,
  and duplicate counts.
- find_duplicates(path): confirmed and possible duplicate pairs.

Privacy: results hold only counts, rates, column names, row numbers
and IDs. They never hold names, emails, phones or full rows, because
real rosters contain personal info.

Size: every list of rows, IDs or pairs stops at MAX_ITEMS entries. It
comes with the full total and a `truncated` flag.

Access: only CSVs inside this project folder can be read. Set the env
var VOLUNTEER_TOOLKIT_DATA_DIR to allow one more folder.

Usage (stdio transport, for Claude Code):
    python -m toolkit.mcp_server
"""

import os
from pathlib import Path
from typing import Any, Hashable

import pandas as pd
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from typing_extensions import TypedDict

from toolkit.cleaning import (
    find_email_column,
    find_id_column,
    find_phone_column,
    full_name_key,
    load_csv,
)
from toolkit.dedupe import find_duplicate_pairs, find_possible_pairs
from toolkit.profile import find_invalid_emails, null_rates

MAX_ITEMS = 50
DATA_DIR_ENV = "VOLUNTEER_TOOLKIT_DATA_DIR"
PROJECT_DIR = Path(__file__).resolve().parents[2]

# The only pair-table columns that may leave the server.
SAFE_PAIR_COLUMNS = ("group", "group_a", "group_b", "row_a", "row_b", "id_a", "id_b", "reason")

server = MCPServer(
    "volunteer-data-toolkit",
    instructions=(
        "Data quality checks for volunteer roster CSVs. Results hold counts, "
        "row numbers and IDs only, never personal details. Rows count from 0; "
        "CSV line = row + 2."
    ),
)


# --- result shapes ---


class Capped(TypedDict):
    total: int
    items: list[Any]
    truncated: bool


class InvalidEmails(TypedDict):
    checked: bool
    count: int
    rows: Capped
    ids: Capped


class DuplicateCounts(TypedDict):
    confirmed_pairs: int
    confirmed_groups: int
    possible_pairs: int


class ProfileResult(TypedDict):
    path: str
    rows: int
    columns: list[str]
    null_rates: dict[str, float]
    invalid_emails: InvalidEmails
    duplicates: DuplicateCounts


class ConfirmedDuplicates(TypedDict):
    pair_count: int
    group_count: int
    pairs: Capped


class PossibleDuplicates(TypedDict):
    pair_count: int
    pairs: Capped


class DuplicatesResult(TypedDict):
    path: str
    notes: list[str]
    confirmed: ConfirmedDuplicates
    possible: PossibleDuplicates


# --- helpers ---


def _allowed_roots() -> list[Path]:
    """Return the folders the tools may read from."""
    roots = [PROJECT_DIR]
    extra = os.environ.get(DATA_DIR_ENV)
    if extra:
        roots.append(Path(extra).resolve())
    return roots


def _resolve_csv(path: str) -> Path:
    """Return the full path of a readable CSV, or raise ValueError.

    Relative paths start at the project folder. The resolved path must
    sit inside an allowed folder, exist, and end in .csv.
    """
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = PROJECT_DIR / candidate
    resolved = candidate.resolve()
    if not any(resolved.is_relative_to(root) for root in _allowed_roots()):
        raise ValueError(
            f"{path} is outside the allowed folders. Allowed: the project folder, "
            f"plus the folder in {DATA_DIR_ENV} if set."
        )
    if resolved.suffix.lower() != ".csv":
        raise ValueError(f"{path} is not a .csv file.")
    if not resolved.is_file():
        raise ValueError(f"{path} does not exist.")
    return resolved


def _plain(value: Any) -> Any:
    """Turn numpy and pandas values into plain JSON-safe Python values."""
    if value is None or value is pd.NA or (isinstance(value, float) and pd.isna(value)):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _capped(items: list[Any]) -> Capped:
    """Keep at most MAX_ITEMS entries, with the total and a truncated flag."""
    return {"total": len(items), "items": items[:MAX_ITEMS], "truncated": len(items) > MAX_ITEMS}


def _safe_pairs(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Return pairs as dicts holding only the allow-listed columns.

    id_a and id_b are always present, as None when the CSV has no IDs.
    """
    keep = [c for c in SAFE_PAIR_COLUMNS if c in frame.columns]
    pairs = []
    for record in frame[keep].to_dict("records"):
        pair = {key: _plain(value) for key, value in record.items()}
        pair.setdefault("id_a", None)
        pair.setdefault("id_b", None)
        pairs.append(pair)
    return pairs


def _id_values(df: pd.DataFrame, rows: list[Hashable]) -> list[Any]:
    """Return the ID for each row, or an empty list if there is no ID column."""
    id_column = find_id_column(df)
    if id_column is None:
        return []
    return [_plain(v) for v in df.loc[rows, id_column]]


def _duplicate_notes(df: pd.DataFrame) -> list[str]:
    """Return the same skip notes that dedupe.print_duplicates prints."""
    has_names = full_name_key(df) is not None
    if not has_names and find_email_column(df) is None:
        return ["Skipped: no name or email columns found."]
    if has_names and find_phone_column(df) is None:
        return ["No phone column, so name+phone matching was skipped."]
    return []


# --- tools ---


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def profile_csv(path: str) -> ProfileResult:
    """Profile a CSV for data quality problems.

    Returns the row count, column names, null rate per column (0.0 to
    1.0), invalid emails as row numbers and IDs, and duplicate counts.
    Never returns names, emails, phones or full rows. Lists stop at 50
    entries; see `total` and `truncated`. `path` must be inside the
    project folder, or inside VOLUNTEER_TOOLKIT_DATA_DIR if set.
    """
    resolved = _resolve_csv(path)
    df = load_csv(resolved)

    checked = find_email_column(df) is not None
    invalid_rows = [_plain(r) for r in find_invalid_emails(df).index] if checked else []

    confirmed = find_duplicate_pairs(df)
    possible = find_possible_pairs(df)

    return {
        "path": str(resolved),
        "rows": len(df),
        "columns": [str(c) for c in df.columns],
        "null_rates": {str(c): round(float(r), 4) for c, r in null_rates(df).items()},
        "invalid_emails": {
            "checked": checked,
            "count": len(invalid_rows),
            "rows": _capped(invalid_rows),
            "ids": _capped(_id_values(df, invalid_rows)),
        },
        "duplicates": {
            "confirmed_pairs": len(confirmed),
            "confirmed_groups": int(confirmed["group"].nunique()),
            "possible_pairs": len(possible),
        },
    }


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def find_duplicates(path: str) -> DuplicatesResult:
    """Find likely duplicate people in a CSV, in pairs, with reasons.

    Confirmed pairs share an email, or a name and phone. Chains of
    pairs share a group number. Possible pairs share only a name and
    need a person to review them. Each pair gives row numbers (from 0)
    and IDs, never names, emails or phones. Lists stop at 50 entries;
    see `total` and `truncated`. `path` must be inside the project
    folder, or inside VOLUNTEER_TOOLKIT_DATA_DIR if set.
    """
    resolved = _resolve_csv(path)
    df = load_csv(resolved)

    confirmed = find_duplicate_pairs(df)
    possible = find_possible_pairs(df)

    return {
        "path": str(resolved),
        "notes": _duplicate_notes(df),
        "confirmed": {
            "pair_count": len(confirmed),
            "group_count": int(confirmed["group"].nunique()),
            "pairs": _capped(_safe_pairs(confirmed)),
        },
        "possible": {
            "pair_count": len(possible),
            "pairs": _capped(_safe_pairs(possible)),
        },
    }


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
