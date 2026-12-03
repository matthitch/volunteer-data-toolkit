"""Find likely duplicate people in a roster CSV, in pairs, with reasons.

Two rows are a confirmed duplicate when they share:
- the same email (after cleanup, valid-shaped only), or
- the same name and the same phone (after cleanup).

Rows that share only a name are listed separately as possible
duplicates. A person should decide those, not the code. Blank emails
and blank phones never match anything.

Confirmed pairs get a group number. Chains are linked, so if A matches
B and B matches C, all three share one group.

Usage:
    python -m toolkit.dedupe path/to/file.csv
"""

import argparse
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Hashable

import pandas as pd

from toolkit.cleaning import (
    FIRST_NAME_HEADERS,
    FULL_NAME_HEADERS,
    LAST_NAME_HEADERS,
    _find_column,
    email_key,
    find_email_column,
    find_id_column,
    find_phone_column,
    full_name_key,
    load_csv,
    phone_key,
)

Pair = tuple[Hashable, Hashable]

REASON_EMAIL = "email"
REASON_NAME_PHONE = "name+phone"
REASON_NAME_ONLY = "name only"


def _pairs_sharing_key(key: pd.Series) -> set[Pair]:
    """Return every pair of rows whose non-null key is the same."""
    pairs: set[Pair] = set()
    for rows in key.dropna().groupby(key.dropna()).groups.values():
        pairs.update(combinations(sorted(rows), 2))
    return pairs


def _name_phone_key(df: pd.DataFrame) -> pd.Series | None:
    """Join cleaned name and phone. Null if either part is missing."""
    names = full_name_key(df)
    phones = phone_key(df)
    if names is None or phones is None:
        return None
    return names.str.cat(phones, sep="|")


def _confirmed_reasons(df: pd.DataFrame) -> dict[Pair, list[str]]:
    """Map each confirmed pair to the reasons it matched."""
    reasons: dict[Pair, list[str]] = defaultdict(list)
    for label, key in [(REASON_EMAIL, email_key(df)), (REASON_NAME_PHONE, _name_phone_key(df))]:
        if key is not None:
            for pair in _pairs_sharing_key(key):
                reasons[pair].append(label)
    return dict(reasons)


def _assign_groups(pairs: list[Pair]) -> dict[Hashable, int]:
    """Link rows connected by any chain of pairs into numbered groups.

    Groups are numbered from 1, in order of each group's lowest row.
    """
    parent: dict[Hashable, Hashable] = {}

    def root(row: Hashable) -> Hashable:
        while parent.setdefault(row, row) != row:
            row = parent[row]
        return row

    for a, b in pairs:
        ra, rb = root(a), root(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    numbers: dict[Hashable, int] = {}
    groups: dict[Hashable, int] = {}
    for row in sorted(parent):
        groups[row] = numbers.setdefault(root(row), len(numbers) + 1)
    return groups


def _display_name(df: pd.DataFrame) -> pd.Series | None:
    """Return each row's name as typed, for a reviewer to read."""
    first = _find_column(df, FIRST_NAME_HEADERS)
    last = _find_column(df, LAST_NAME_HEADERS)
    if first and last:
        return (df[first].fillna("") + " " + df[last].fillna("")).str.strip()
    full = _find_column(df, FULL_NAME_HEADERS)
    return df[full] if full else None


def _side_values(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Return the values shown for each side of a pair, in display order.

    The ID comes first when the CSV has one. The row number is always
    there as a fallback.
    """
    values: dict[str, pd.Series] = {}
    id_column = find_id_column(df)
    if id_column:
        values["id"] = df[id_column]
    values["row"] = pd.Series(df.index, index=df.index)
    name = _display_name(df)
    if name is not None:
        values["name"] = name
    email_column = find_email_column(df)
    if email_column:
        values["email"] = df[email_column]
    phone_column = find_phone_column(df)
    if phone_column:
        values["phone"] = df[phone_column]
    return values


def _pair_frame(df: pd.DataFrame, pairs: list[Pair], reasons: list[str]) -> pd.DataFrame:
    """Build one table row per pair, with each side's values next to each other."""
    rows_a = [a for a, _ in pairs]
    rows_b = [b for _, b in pairs]
    data: dict[str, list] = {}
    for label, values in _side_values(df).items():
        data[f"{label}_a"] = values.loc[rows_a].tolist()
        data[f"{label}_b"] = values.loc[rows_b].tolist()
        if label == "row":
            data["reason"] = list(reasons)
    return pd.DataFrame(data, columns=list(data))


def find_duplicate_pairs(df: pd.DataFrame) -> pd.DataFrame:
    """Return confirmed duplicate pairs: same email, or same name and phone.

    One row per pair. `reason` says which rules matched. `group` links
    chains of pairs that are all the same person.
    """
    confirmed = _confirmed_reasons(df)
    pairs = sorted(confirmed)
    groups = _assign_groups(pairs)
    frame = _pair_frame(df, pairs, [", ".join(confirmed[p]) for p in pairs])
    frame.insert(0, "group", [groups[a] for a, _ in pairs])
    return frame.sort_values(["group", "row_a", "row_b"], kind="stable", ignore_index=True)


def find_possible_pairs(df: pd.DataFrame) -> pd.DataFrame:
    """Return pairs that share only a name. A person should review these.

    Pairs already linked in one confirmed group are left out.
    """
    names = full_name_key(df)
    confirmed = _confirmed_reasons(df)
    groups = _assign_groups(sorted(confirmed))
    pairs = []
    if names is not None:
        for a, b in sorted(_pairs_sharing_key(names)):
            same_group = a in groups and groups.get(a) == groups.get(b)
            if (a, b) not in confirmed and not same_group:
                pairs.append((a, b))
    return _pair_frame(df, pairs, [REASON_NAME_ONLY] * len(pairs))


def _count(n: int, word: str) -> str:
    """Return '1 pair' or '3 pairs'."""
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def print_duplicates(df: pd.DataFrame) -> None:
    """Print confirmed and possible duplicate pairs."""
    has_names = full_name_key(df) is not None
    if not has_names and find_email_column(df) is None:
        print("  Skipped: no name or email columns found.")
        return
    if has_names and find_phone_column(df) is None:
        print("  Note: no phone column, so name+phone matching was skipped.")
    print("  row_a and row_b count from 0. CSV line = row + 2.")

    confirmed = find_duplicate_pairs(df)
    print("\nConfirmed duplicates (same email, or same name and phone):")
    if confirmed.empty:
        print("  None found.")
    else:
        groups = confirmed["group"].nunique()
        print(f"  {_count(len(confirmed), 'pair')} in {_count(groups, 'group')}")
        print(confirmed.to_string(index=False))

    possible = find_possible_pairs(df)
    print("\nPossible duplicates, needs review (same name only):")
    if possible.empty:
        print("  None found.")
    else:
        print(f"  {_count(len(possible), 'pair')}")
        print(possible.to_string(index=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="Find likely duplicate people in a CSV.")
    parser.add_argument("csv_path", type=Path, help="Path to the CSV file to check.")
    args = parser.parse_args()

    df = load_csv(args.csv_path)
    print(f"Duplicate check of {args.csv_path}")
    print_duplicates(df)


if __name__ == "__main__":
    main()
