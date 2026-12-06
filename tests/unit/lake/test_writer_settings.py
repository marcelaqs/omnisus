"""The writer's DuckDB limits come from ``OMNISUS_DUCKDB_*`` variables (#147).

Unset, DuckDB keeps its own defaults. The combination in ``MEASURED`` is the one the
issue measured on ``DENGBR23.dbc`` (2026-10-25) as the only one that fitted a 3 GiB
cgroup; these tests check that it reaches the connection and that an import still
loads the same rows, not the memory figure.

Real data: ``sinan_chagas_br_2023.dbc`` (``CHAGBR23.dbc``, see
``tests/fixtures/FIXTURES.md``), served by the fake DATASUS listing.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl
import pytest

import omnisus as sus
from omnisus.sources._base import ScopeKey
from tests.support.lake_rows import load_fixture

MEASURED = {
    "OMNISUS_DUCKDB_MEMORY_LIMIT": "2GB",
    "OMNISUS_DUCKDB_THREADS": "1",
    "OMNISUS_DUCKDB_PRESERVE_INSERTION_ORDER": "false",
}
SETTINGS = "SELECT current_setting('memory_limit'), current_setting('threads'), current_setting('preserve_insertion_order')"


def _writer_settings(target: str) -> tuple:
    with sus.Lake.local(target) as lake:
        row = lake.connect().execute(SETTINGS).fetchone()
    assert row is not None
    return row


def test_unset_variables_keep_duckdb_defaults(tmp_path: Path, monkeypatch) -> None:
    for variable in MEASURED:
        monkeypatch.delenv(variable, raising=False)

    assert _writer_settings(f"ducklake:{tmp_path}/lake.ducklake") == (
        duckdb.connect().execute(SETTINGS).fetchone()
    )


def test_the_variables_set_the_writer_connection(tmp_path: Path, monkeypatch) -> None:
    for variable, value in MEASURED.items():
        monkeypatch.setenv(variable, value)
    target = f"ducklake:{tmp_path}/lake.ducklake"

    # DuckDB shows 2GB (10^9 bytes) in GiB.
    assert _writer_settings(target) == ("1.8 GiB", 1, False)
    with sus.LakeReader(target) as reader:
        assert reader.connect().execute(SETTINGS).fetchone() == (
            duckdb.connect().execute(SETTINGS).fetchone()
        )


def test_an_invalid_value_names_its_variable_and_frees_the_lake(
    tmp_path: Path, monkeypatch
) -> None:
    """Synthetic value: not DATASUS data, only the variable's parsing."""
    monkeypatch.setenv("OMNISUS_DUCKDB_THREADS", "um")
    target = f"ducklake:{tmp_path}/lake.ducklake"

    with pytest.raises(ValueError, match="OMNISUS_DUCKDB_THREADS"):
        sus.Lake.local(target)
    monkeypatch.delenv("OMNISUS_DUCKDB_THREADS")
    with sus.Lake.local(target):  # the writer lock was released
        pass


def test_an_import_with_the_measured_limits_loads_the_same_rows(
    tmp_path: Path, monkeypatch
) -> None:
    """Compared sorted: with ``preserve_insertion_order=false`` DuckDB does not promise
    to write the rows in the staging file's order, and the lake never promised it."""
    scope = ScopeKey(uf=None, ano=2023)
    for variable in MEASURED:
        monkeypatch.delenv(variable, raising=False)
    with pytest.warns(UserWarning, match="harmonised"):
        default = load_fixture("sinan_chagas", "sinan_chagas_br_2023", scope, tmp_path / "a")
    for variable, value in MEASURED.items():
        monkeypatch.setenv(variable, value)
    with pytest.warns(UserWarning, match="harmonised"):
        limited = load_fixture("sinan_chagas", "sinan_chagas_br_2023", scope, tmp_path / "b")

    assert limited.height == default.height == 6253
    assert limited.sort(pl.all()).equals(default.sort(pl.all()))
