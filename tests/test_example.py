import pandas as pd

from toolkit.example import count_missing


def test_count_missing_counts_nulls_per_column() -> None:
    df = pd.DataFrame({"name": ["Ana", None, "Ben"], "hours": [2.0, 3.0, None]})

    result = count_missing(df)

    assert result["name"] == 1
    assert result["hours"] == 1


def test_count_missing_returns_zero_when_complete() -> None:
    df = pd.DataFrame({"name": ["Ana"], "hours": [2.0]})

    assert count_missing(df).sum() == 0
