import pandas as pd
import pytest

from toolkit.cleaning import email_key, find_id_column, find_phone_column, phone_key


# --- phone_key ---


@pytest.mark.parametrize("raw", [
    "555-123-4567",
    "(555) 123-4567",
    "555.123.4567",
    "+1 555 123 4567",
    "1-555-123-4567",
])
def test_phone_key_cleans_formats_to_ten_digits(raw: str) -> None:
    df = pd.DataFrame({"phone": [raw]})

    assert phone_key(df).iloc[0] == "5551234567"


def test_phone_key_keeps_eleven_digits_not_starting_with_1() -> None:
    df = pd.DataFrame({"phone": ["+44 20 7946 0958"]})

    assert phone_key(df).iloc[0] == "442079460958"


def test_phone_key_blank_and_punctuation_only_become_null() -> None:
    df = pd.DataFrame({"phone": [None, "--", "555-0001"]})

    key = phone_key(df)

    assert key.isna().tolist() == [True, True, False]


def test_phone_key_none_without_phone_column() -> None:
    assert phone_key(pd.DataFrame({"name": ["Ana"]})) is None


# --- email_key ---


def test_email_key_normalizes_case_and_spaces() -> None:
    df = pd.DataFrame({"email": [" ANA@Example.org "]})

    assert email_key(df).iloc[0] == "ana@example.org"


def test_email_key_nulls_blank_and_invalid() -> None:
    df = pd.DataFrame({"email": [None, "n/a", "ana@@example.org", "ana@example.org"]})

    key = email_key(df)

    assert key.isna().tolist() == [True, True, True, False]


def test_email_key_none_without_email_column() -> None:
    assert email_key(pd.DataFrame({"name": ["Ana"]})) is None


# --- find_phone_column ---


def test_find_phone_column_by_header() -> None:
    df = pd.DataFrame({"name": [], "Mobile Phone": []})

    assert find_phone_column(df) == "Mobile Phone"


# --- find_id_column ---


@pytest.mark.parametrize("header", ["volunteer_id", "Volunteer ID", "ID", "member_id"])
def test_find_id_column_known_headers(header: str) -> None:
    df = pd.DataFrame({"name": [], header: []})

    assert find_id_column(df) == header


def test_find_id_column_prefers_known_header_over_other_ids() -> None:
    df = pd.DataFrame({"role_id": [], "volunteer_id": []})

    assert find_id_column(df) == "volunteer_id"


def test_find_id_column_falls_back_to_any_underscore_id() -> None:
    df = pd.DataFrame({"name": [], "signup_id": []})

    assert find_id_column(df) == "signup_id"


@pytest.mark.parametrize("header", ["paid", "valid_email", "idea"])
def test_find_id_column_ignores_headers_that_only_contain_id(header: str) -> None:
    df = pd.DataFrame({header: []})

    assert find_id_column(df) is None
