from pathlib import Path

import pytest

from toolkit.run_sql import main, run_sql_file


def write_sql(tmp_path: Path, sql: str) -> Path:
    path = tmp_path / "query.sql"
    path.write_text(sql, encoding="utf-8")
    return path


def test_run_sql_file_returns_query_result(tmp_path: Path) -> None:
    path = write_sql(tmp_path, "SELECT 42 AS answer;")

    result = run_sql_file(path)

    assert "answer" in result
    assert "42" in result


def test_run_sql_file_reads_a_csv(tmp_path: Path) -> None:
    csv_path = tmp_path / "roster.csv"
    csv_path.write_text("name,hours\nAna,3\nBen,5\n", encoding="utf-8")
    sql_path = write_sql(tmp_path, f"SELECT sum(hours) AS total FROM '{csv_path.as_posix()}';")

    assert "8" in run_sql_file(sql_path)


def test_run_sql_file_shows_last_of_several_statements(tmp_path: Path) -> None:
    path = write_sql(
        tmp_path,
        "CREATE TABLE t AS SELECT 1 AS x;\n"
        "INSERT INTO t VALUES (2);\n"
        "SELECT count(*) AS n FROM t;\n",
    )

    result = run_sql_file(path)

    assert "n" in result
    assert "2" in result


def test_run_sql_file_handles_statement_without_rows(tmp_path: Path) -> None:
    path = write_sql(tmp_path, "CREATE TABLE t (x INTEGER);")

    assert isinstance(run_sql_file(path), str)


def test_main_prints_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write_sql(tmp_path, "SELECT 'hello' AS greeting;")
    monkeypatch.setattr("sys.argv", ["run_sql", str(path)])

    main()

    assert "hello" in capsys.readouterr().out


def test_main_exits_with_message_on_sql_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_sql(tmp_path, "SELEC 1;")
    monkeypatch.setattr("sys.argv", ["run_sql", str(path)])

    with pytest.raises(SystemExit) as exit_info:
        main()

    assert "DuckDB error" in str(exit_info.value)


def test_main_exits_with_message_when_file_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.argv", ["run_sql", str(tmp_path / "nope.sql")])

    with pytest.raises(SystemExit) as exit_info:
        main()

    assert "File not found" in str(exit_info.value)
