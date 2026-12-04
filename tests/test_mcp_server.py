import json
from pathlib import Path

import pandas as pd
import pytest

from toolkit import mcp_server
from toolkit.mcp_server import DATA_DIR_ENV, MAX_ITEMS, find_duplicates, profile_csv

ROSTER = pd.DataFrame({
    "volunteer_id": ["V1", "V2", "V3", "V4", "V5"],
    "first_name": ["Ana", "ANA", "Ben", "Cara", "Ben"],
    "last_name": ["Lopez", "lopez", "Okafor", "Smith", "Okafor"],
    "email": ["ana@example.org", " ANA@example.org", "ben@example.org", "not-an-email", None],
    "phone": ["555-0101", "555-0102", "555-0103", "555-0104", "555-0199"],
})

PERSONAL_VALUES = [
    "Ana", "Lopez", "Ben", "Okafor", "Cara", "Smith",
    "ana@example.org", "ben@example.org", "not-an-email", "555-01",
]


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Use a temp folder as the project folder, with no extra data folder."""
    folder = tmp_path / "project"
    folder.mkdir()
    monkeypatch.setattr(mcp_server, "PROJECT_DIR", folder)
    monkeypatch.delenv(DATA_DIR_ENV, raising=False)
    return folder


def write_csv(folder: Path, df: pd.DataFrame, name: str = "roster.csv") -> Path:
    path = folder / name
    df.to_csv(path, index=False)
    return path


# --- profile_csv ---


def test_profile_reports_rows_columns_and_null_rates(project: Path) -> None:
    path = write_csv(project, ROSTER)

    result = profile_csv(str(path))

    assert result["rows"] == 5
    assert result["columns"] == list(ROSTER.columns)
    assert result["null_rates"]["email"] == 0.2
    assert result["null_rates"]["volunteer_id"] == 0.0


def test_profile_reports_invalid_emails_by_row_and_id(project: Path) -> None:
    path = write_csv(project, ROSTER)

    invalid = profile_csv(str(path))["invalid_emails"]

    assert invalid["checked"] is True
    assert invalid["count"] == 1
    assert invalid["rows"]["items"] == [3]
    assert invalid["ids"]["items"] == ["V4"]
    assert invalid["rows"]["truncated"] is False


def test_profile_reports_duplicate_counts(project: Path) -> None:
    path = write_csv(project, ROSTER)

    duplicates = profile_csv(str(path))["duplicates"]

    assert duplicates == {"confirmed_pairs": 1, "confirmed_groups": 1, "possible_pairs": 1}


def test_profile_without_email_column_skips_email_check(project: Path) -> None:
    path = write_csv(project, ROSTER.drop(columns="email"))

    invalid = profile_csv(str(path))["invalid_emails"]

    assert invalid["checked"] is False
    assert invalid["count"] == 0


# --- find_duplicates ---


def test_find_duplicates_returns_confirmed_pair_with_rows_and_ids(project: Path) -> None:
    path = write_csv(project, ROSTER)

    confirmed = find_duplicates(str(path))["confirmed"]

    assert confirmed["pair_count"] == 1
    assert confirmed["group_count"] == 1
    assert confirmed["pairs"]["items"] == [
        {"group": 1, "row_a": 0, "row_b": 1, "id_a": "V1", "id_b": "V2", "reason": "email"},
    ]


def test_find_duplicates_returns_name_only_pair_for_review(project: Path) -> None:
    path = write_csv(project, ROSTER)

    possible = find_duplicates(str(path))["possible"]

    assert possible["pair_count"] == 1
    assert possible["pairs"]["items"] == [
        {
            "group_a": None, "group_b": None,
            "row_a": 2, "row_b": 4, "id_a": "V3", "id_b": "V5",
            "reason": "name only",
        },
    ]


def test_find_duplicates_without_id_column_still_gives_rows(project: Path) -> None:
    path = write_csv(project, ROSTER.drop(columns="volunteer_id"))

    pair = find_duplicates(str(path))["confirmed"]["pairs"]["items"][0]

    assert (pair["row_a"], pair["row_b"]) == (0, 1)
    assert pair["id_a"] is None and pair["id_b"] is None


def test_find_duplicates_notes_missing_phone_column(project: Path) -> None:
    path = write_csv(project, ROSTER.drop(columns="phone"))

    notes = find_duplicates(str(path))["notes"]

    assert notes == ["No phone column, so name+phone matching was skipped."]


# --- privacy ---


def test_results_never_contain_names_emails_or_phones(project: Path) -> None:
    path = write_csv(project, ROSTER)

    for result in [profile_csv(str(path)), find_duplicates(str(path))]:
        text = json.dumps(result)
        for value in PERSONAL_VALUES:
            assert value not in text, value


# --- list caps ---


def test_long_lists_are_capped_with_total_and_truncated_flag(project: Path) -> None:
    n = MAX_ITEMS + 10
    rows = range(2 * n)
    # Rows 2i and 2i+1 share a name and phone, so there are n pairs.
    # Every email is badly shaped, so there are 2n invalid emails.
    df = pd.DataFrame({
        "volunteer_id": [f"V{i}" for i in rows],
        "name": [f"Person {i // 2}" for i in rows],
        "phone": [f"555-{i // 2:04d}" for i in rows],
        "email": [f"bad{i}" for i in rows],
    })
    path = write_csv(project, df)

    pairs = find_duplicates(str(path))["confirmed"]["pairs"]
    invalid = profile_csv(str(path))["invalid_emails"]

    assert pairs["total"] == n
    assert len(pairs["items"]) == MAX_ITEMS
    assert pairs["truncated"] is True
    assert invalid["count"] == 2 * n
    assert len(invalid["rows"]["items"]) == MAX_ITEMS
    assert len(invalid["ids"]["items"]) == MAX_ITEMS
    assert invalid["rows"]["truncated"] is True


# --- allowed folders ---


def test_relative_path_resolves_inside_project_folder(project: Path) -> None:
    (project / "data").mkdir()
    write_csv(project / "data", ROSTER)

    assert profile_csv("data/roster.csv")["rows"] == 5


def test_file_outside_project_is_refused(project: Path, tmp_path: Path) -> None:
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    path = write_csv(outside, ROSTER)

    with pytest.raises(ValueError, match="outside the allowed folders"):
        profile_csv(str(path))


def test_dot_dot_escape_is_refused(project: Path, tmp_path: Path) -> None:
    write_csv(tmp_path, ROSTER)

    with pytest.raises(ValueError, match="outside the allowed folders"):
        find_duplicates("../roster.csv")


def test_env_var_allows_one_extra_folder(
    project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    allowed = tmp_path / "allowed"
    other = tmp_path / "other"
    allowed.mkdir()
    other.mkdir()
    monkeypatch.setenv(DATA_DIR_ENV, str(allowed))

    assert profile_csv(str(write_csv(allowed, ROSTER)))["rows"] == 5
    with pytest.raises(ValueError, match="outside the allowed folders"):
        profile_csv(str(write_csv(other, ROSTER)))


def test_missing_file_is_refused(project: Path) -> None:
    with pytest.raises(ValueError, match="does not exist"):
        profile_csv("missing.csv")


def test_non_csv_file_is_refused(project: Path) -> None:
    (project / "notes.txt").write_text("hello")

    with pytest.raises(ValueError, match="not a .csv"):
        find_duplicates("notes.txt")
