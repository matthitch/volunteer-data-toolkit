import re
from pathlib import Path

import pandas as pd
import pytest

from toolkit.profile import (
    find_duplicate_people,
    find_invalid_emails,
    load_csv,
    main,
    null_rates,
)


def write_csv(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "roster.csv"
    path.write_text(text, encoding="utf-8")
    return path


# --- load_csv and null_rates ---


def test_load_csv_treats_blank_and_whitespace_as_null(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "name,phone\nAna,\nBen,   \nCarla,555-1234\n")

    df = load_csv(path)

    assert df["phone"].isna().sum() == 2


def test_load_csv_keeps_values_as_text(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "zip\n02134\n")

    df = load_csv(path)

    assert df["zip"].iloc[0] == "02134"


def test_null_rates_returns_share_per_column() -> None:
    df = pd.DataFrame({"a": ["x", None, None, "y"], "b": ["1", "2", "3", "4"]})

    rates = null_rates(df)

    assert rates["a"] == 0.5
    assert rates["b"] == 0.0


# --- find_duplicate_people ---


def test_duplicates_match_names_despite_casing_and_spaces() -> None:
    df = pd.DataFrame({
        "first_name": ["Ana", "ANA ", "Ben"],
        "last_name": ["Lopez", "lopez", "Smith"],
        "email": ["a1@example.org", "a2@example.org", "b@example.org"],
    })

    dupes = find_duplicate_people(df)
    by_name = dupes[dupes["matched_on"] == "name"]

    assert sorted(by_name.index) == [0, 1]
    assert set(by_name["match_key"]) == {"ana lopez"}


def test_duplicates_match_emails_despite_casing() -> None:
    df = pd.DataFrame({
        "first_name": ["Ana", "Anna"],
        "last_name": ["Lopez", "Lopez"],
        "email": ["ana@example.org", "ANA@Example.org"],
    })

    dupes = find_duplicate_people(df)
    by_email = dupes[dupes["matched_on"] == "email"]

    assert sorted(by_email.index) == [0, 1]


def test_duplicates_work_with_single_full_name_column() -> None:
    df = pd.DataFrame({"Full Name": ["Ana Lopez", "ana  lopez", "Ben Smith"]})

    dupes = find_duplicate_people(df)

    assert sorted(dupes.index) == [0, 1]


def test_duplicates_ignore_blank_keys() -> None:
    df = pd.DataFrame({"name": ["Ana", None, None], "email": [None, None, "b@example.org"]})

    assert find_duplicate_people(df).empty


def test_duplicates_empty_when_everyone_is_unique() -> None:
    df = pd.DataFrame({
        "first_name": ["Ana", "Ben"],
        "last_name": ["Lopez", "Smith"],
        "email": ["ana@example.org", "ben@example.org"],
    })

    assert find_duplicate_people(df).empty


def test_duplicates_empty_without_name_or_email_columns() -> None:
    df = pd.DataFrame({"hours": ["1", "1"]})

    assert find_duplicate_people(df).empty


# --- find_invalid_emails ---


@pytest.mark.parametrize("bad", [
    "ana.example.org",
    "ana@",
    "ana@@example.org",
    "ana @example.org",
    "ana@example",
])
def test_invalid_emails_are_flagged(bad: str) -> None:
    df = pd.DataFrame({"email": ["good@example.org", bad]})

    invalid = find_invalid_emails(df)

    assert invalid["email"].tolist() == [bad]


def test_valid_emails_pass_even_with_caps_or_padding() -> None:
    df = pd.DataFrame({"email": ["ANA@EXAMPLE.ORG", " ben.s+tag@example.co.uk "]})

    assert find_invalid_emails(df).empty


def test_blank_emails_are_not_flagged_as_invalid() -> None:
    df = pd.DataFrame({"email": ["good@example.org", None]})

    assert find_invalid_emails(df).empty


def test_invalid_emails_finds_column_by_header() -> None:
    df = pd.DataFrame({"Contact Email": ["not-an-email"]})

    assert len(find_invalid_emails(df)) == 1


# --- main (command line) ---


def test_main_prints_full_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write_csv(
        tmp_path,
        "first_name,last_name,email,phone\n"
        "Ana,Lopez,ana@example.org,555-0001\n"
        "ANA,lopez,ana@example.org,\n"
        "Ben,Smith,ben@@example.org,555-0002\n",
    )
    monkeypatch.setattr("sys.argv", ["profile", str(path)])

    main()
    out = capsys.readouterr().out

    assert "Rows: 3" in out
    assert re.search(r"^phone\s+33\.3%$", out, re.MULTILINE)
    assert "4 rows flagged" in out  # 2 by name + 2 by email
    assert "ben@@example.org" in out


def test_main_skips_checks_when_columns_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write_csv(tmp_path, "hours\n1\n2\n")
    monkeypatch.setattr("sys.argv", ["profile", str(path)])

    main()
    out = capsys.readouterr().out

    assert "Skipped: no name or email columns found." in out
    assert "Skipped: no email column found." in out
