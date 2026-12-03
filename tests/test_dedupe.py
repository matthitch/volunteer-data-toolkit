from pathlib import Path

import pandas as pd
import pytest

from toolkit.dedupe import find_duplicate_pairs, find_possible_pairs, main


def pairs_of(frame: pd.DataFrame) -> list[tuple[int, int]]:
    return list(zip(frame["row_a"], frame["row_b"]))


# --- confirmed matches ---


def test_same_email_despite_casing_is_confirmed() -> None:
    df = pd.DataFrame({
        "name": ["Ana Lopez", "Anna Lopez"],
        "email": ["ana@example.org", " ANA@Example.org"],
        "phone": ["555-0001", "555-0002"],
    })

    confirmed = find_duplicate_pairs(df)

    assert pairs_of(confirmed) == [(0, 1)]
    assert confirmed["reason"].tolist() == ["email"]


def test_same_name_and_phone_despite_formatting_is_confirmed() -> None:
    df = pd.DataFrame({
        "first_name": ["Ana", "ANA "],
        "last_name": ["Lopez", "lopez"],
        "email": ["ana1@example.org", "ana2@example.org"],
        "phone": ["+1 (555) 123-4567", "555.123.4567"],
    })

    confirmed = find_duplicate_pairs(df)

    assert pairs_of(confirmed) == [(0, 1)]
    assert confirmed["reason"].tolist() == ["name+phone"]


def test_both_rules_give_one_row_with_both_reasons() -> None:
    df = pd.DataFrame({
        "name": ["Ana Lopez", "ana lopez"],
        "email": ["ana@example.org", "ANA@example.org"],
        "phone": ["555-123-4567", "5551234567"],
    })

    confirmed = find_duplicate_pairs(df)

    assert len(confirmed) == 1
    assert confirmed["reason"].iloc[0] == "email, name+phone"


# --- the bug: shared names alone are not confirmed ---


def test_same_name_different_phone_and_email_is_only_possible() -> None:
    df = pd.DataFrame({
        "name": ["Ana Lopez", "Ana Lopez"],
        "email": ["ana1@example.org", "ana2@example.org"],
        "phone": ["555-0001", "555-0002"],
    })

    assert find_duplicate_pairs(df).empty
    possible = find_possible_pairs(df)
    assert pairs_of(possible) == [(0, 1)]
    assert possible["reason"].tolist() == ["name only"]


def test_same_name_with_blank_phones_is_only_possible() -> None:
    df = pd.DataFrame({
        "name": ["Ana Lopez", "Ana Lopez"],
        "email": ["ana1@example.org", None],
        "phone": [None, None],
    })

    assert find_duplicate_pairs(df).empty
    assert pairs_of(find_possible_pairs(df)) == [(0, 1)]


def test_different_names_with_blank_phones_match_nothing() -> None:
    df = pd.DataFrame({
        "name": ["Ana Lopez", "Ben Smith"],
        "email": [None, None],
        "phone": [None, ""],
    })

    assert find_duplicate_pairs(df).empty
    assert find_possible_pairs(df).empty


def test_same_phone_different_names_match_nothing() -> None:
    df = pd.DataFrame({
        "name": ["Ana Lopez", "Ben Lopez"],
        "email": ["ana@example.org", "ben@example.org"],
        "phone": ["555-0001", "555-0001"],
    })

    assert find_duplicate_pairs(df).empty
    assert find_possible_pairs(df).empty


@pytest.mark.parametrize("email", [None, "n/a", "ana@@example.org"])
def test_blank_or_invalid_emails_never_match(email: str | None) -> None:
    df = pd.DataFrame({"name": ["Ana Lopez", "Ben Smith"], "email": [email, email]})

    assert find_duplicate_pairs(df).empty


# --- groups ---


def test_chained_pairs_share_one_group() -> None:
    df = pd.DataFrame({
        "name": ["Ana Lopez", "Ana Lopez", "Ana Lopez", "Ben Smith", "Ben Smith"],
        "email": ["ana@example.org", "ana@example.org", "a.l@example.com",
                  "ben@example.org", "ben@example.org"],
        "phone": ["555-0009", "555-0001", "555-0001", None, None],
    })

    confirmed = find_duplicate_pairs(df)

    assert pairs_of(confirmed) == [(0, 1), (1, 2), (3, 4)]
    assert confirmed["group"].tolist() == [1, 1, 2]
    assert confirmed["reason"].tolist() == ["email", "name+phone", "email"]


def test_name_only_pair_inside_a_confirmed_group_is_not_listed() -> None:
    # Rows 0 and 2 share only a name, but both already link to row 1.
    df = pd.DataFrame({
        "name": ["Ana Lopez", "Ana Lopez", "Ana Lopez"],
        "email": ["ana@example.org", "ana@example.org", "a.l@example.com"],
        "phone": ["555-0009", "555-0001", "555-0001"],
    })

    assert find_possible_pairs(df).empty


def test_possible_pairs_show_one_line_per_pair_of_people() -> None:
    # Three different Noah Patels: two confirmed groups and one lone row.
    df = pd.DataFrame({
        "name": ["Noah Patel"] * 5,
        "email": ["n1@example.org", "n1@example.org", "n2@example.org",
                  "n2@example.org", "n3@example.org"],
        "phone": ["555-0001", "555-0001", "555-0002", "555-0002", "555-0003"],
    })

    possible = find_possible_pairs(df)

    # 10 row pairs share the name, minus 2 inside groups: 8 would show.
    assert pairs_of(possible) == [(0, 2), (0, 4), (2, 4)]
    assert possible["group_a"].tolist() == [1, 1, 2]
    assert possible["group_b"].isna().tolist() == [False, True, True]


def test_possible_pairs_merge_people_whose_rows_interleave() -> None:
    # Group 1 is rows 0 and 3, group 2 is rows 1 and 2.
    df = pd.DataFrame({
        "name": ["Ana Lopez"] * 4,
        "email": ["a1@example.org", "a2@example.org", "a2@example.org", "a1@example.org"],
    })

    assert pairs_of(find_possible_pairs(df)) == [(0, 1)]


# --- IDs and row numbers ---


def test_pairs_show_volunteer_ids() -> None:
    df = pd.DataFrame({
        "volunteer_id": ["V0001", "V0002", "V0003", "V0004"],
        "name": ["Ana Lopez", "Ben Smith", "Ana Lopez", "Ben Smith"],
        "email": ["ana@example.org", "ben1@example.org", "ana@example.org", "ben2@example.org"],
    })

    confirmed = find_duplicate_pairs(df)
    possible = find_possible_pairs(df)

    assert confirmed[["id_a", "id_b"]].values.tolist() == [["V0001", "V0003"]]
    assert possible[["id_a", "id_b"]].values.tolist() == [["V0002", "V0004"]]


def test_id_column_found_by_header_variant() -> None:
    df = pd.DataFrame({
        "Volunteer ID": ["A1", "A2"],
        "email": ["ana@example.org", "ana@example.org"],
    })

    assert find_duplicate_pairs(df)[["id_a", "id_b"]].values.tolist() == [["A1", "A2"]]


def test_without_id_column_rows_are_the_fallback() -> None:
    df = pd.DataFrame({"paid": ["yes", "no"], "email": ["ana@example.org", "ana@example.org"]})

    confirmed = find_duplicate_pairs(df)

    assert "id_a" not in confirmed.columns
    assert pairs_of(confirmed) == [(0, 1)]


def test_columns_are_in_review_order() -> None:
    df = pd.DataFrame({
        "volunteer_id": ["V1", "V2"],
        "name": ["Ana Lopez", "Ana Lopez"],
        "email": ["ana@example.org", "ana@example.org"],
        "phone": ["555-0001", "555-0002"],
    })

    assert find_duplicate_pairs(df).columns.tolist() == [
        "group", "id_a", "id_b", "row_a", "row_b", "reason",
        "name_a", "name_b", "email_a", "email_b", "phone_a", "phone_b",
    ]


# --- missing columns ---


def test_without_phone_column_shared_names_are_only_possible() -> None:
    df = pd.DataFrame({"name": ["Ana Lopez", "Ana Lopez"]})

    assert find_duplicate_pairs(df).empty
    assert pairs_of(find_possible_pairs(df)) == [(0, 1)]


def test_without_name_or_email_gives_empty_frames_with_columns() -> None:
    df = pd.DataFrame({"hours": ["1", "1"]})

    confirmed = find_duplicate_pairs(df)
    possible = find_possible_pairs(df)

    assert confirmed.empty and possible.empty
    assert confirmed.columns.tolist() == ["group", "row_a", "row_b", "reason"]
    assert possible.columns.tolist() == ["row_a", "row_b", "group_a", "group_b", "reason"]


# --- main (command line) ---


def test_main_prints_both_sections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "roster.csv"
    path.write_text(
        "volunteer_id,first_name,last_name,email,phone\n"
        "V0001,Ana,Lopez,ana@example.org,555-0001\n"
        "V0002,ANA,lopez,ANA@example.org,\n"
        "V0003,Ben,Smith,ben1@example.org,555-0002\n"
        "V0004,Ben,Smith,ben2@example.org,555-0003\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("sys.argv", ["dedupe", str(path)])

    main()
    out = capsys.readouterr().out

    assert "1 pair in 1 group" in out
    assert "Possible duplicates, needs review" in out
    assert "name only" in out
    assert "V0003" in out and "V0004" in out


def test_main_skips_without_name_or_email(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "roster.csv"
    path.write_text("hours\n1\n2\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["dedupe", str(path)])

    main()

    assert "Skipped: no name or email columns found." in capsys.readouterr().out
