"""A local lake copied to another folder is refused, not read from the old one (#87).

The catalog records the storage the lake was created with (``ducklake_settings``'s
``data_path``), and DuckLake reads the Parquet files there, whatever folder the
catalog was opened from. Each test imports DORR2022.dbc (`sim_rr_2022_mini`,
`tests/fixtures/FIXTURES.md`) through the fake server, as a researcher would.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from unittest.mock import Mock

import pytest

import omnisus as sus
from omnisus.lake import CatalogAttachError, StorageMismatchError
from omnisus.lake.connection import storage_mismatch
from omnisus.sources._base import ScopeKey
from tests.support import fake_datasus

ARQUIVO = Path(__file__).resolve().parents[2] / "fixtures" / "dbc" / "sim_rr_2022_mini.dbc"
ESCOPO = ScopeKey(uf="RR", ano=2022)


def _target(folder: Path) -> str:
    return f"ducklake:{folder / 'omnisus.ducklake'}"


@pytest.fixture
def original(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[Path, int]:
    """A lake in ``tmp_path/A`` holding one real scope, and its row count."""
    folder = tmp_path / "A"
    fake_datasus.serve(monkeypatch, "sim_obitos", {ESCOPO: ARQUIVO.read_bytes()})
    sus.import_dataset("sim_obitos", scopes=[ESCOPO], target=_target(folder))
    return folder, sus.read("sim_obitos", target=_target(folder)).height


def test_reader_refuses_a_copy_instead_of_reading_the_original(original, tmp_path) -> None:
    """Before #87 this read the Parquet files of A/ without a word."""
    folder, _ = original
    copy = tmp_path / "B"
    shutil.copytree(folder, copy)

    with pytest.raises(StorageMismatchError) as caught:
        sus.LakeReader(_target(copy))

    message = str(caught.value)
    assert str(folder / "omnisus.ducklake") in message
    assert str(copy / "omnisus.ducklake") in message
    assert "OVERRIDE_DATA_PATH" not in message
    assert caught.value.recorded == str(folder / "omnisus.ducklake")
    assert caught.value.requested == str(copy / "omnisus.ducklake")
    # Typed under the error every caller already handles for a catalog it cannot open.
    assert isinstance(caught.value, CatalogAttachError)
    assert caught.value.stage == "attach"
    # `sus.read` and `sus.load` open the same reader.
    with pytest.raises(StorageMismatchError):
        sus.read("sim_obitos", target=_target(copy))


def test_reader_refuses_a_copy_whose_original_is_gone(original, tmp_path) -> None:
    """Before #87 the catalog answered `count(*)` and the data query failed with an
    IOException naming files of A/."""
    folder, _ = original
    copy = tmp_path / "B"
    shutil.copytree(folder, copy)
    shutil.rmtree(folder)

    with pytest.raises(StorageMismatchError):
        sus.LakeReader(_target(copy))


def test_writer_refuses_a_copy_with_the_same_error(original, tmp_path) -> None:
    folder, _ = original
    copy = tmp_path / "B"
    shutil.copytree(folder, copy)

    with pytest.raises(StorageMismatchError) as caught:
        sus.Lake.local(_target(copy))

    assert caught.value.recorded == str(folder / "omnisus.ducklake")
    assert caught.value.requested == str(copy / "omnisus.ducklake")
    # DuckDB's own text suggests OVERRIDE_DATA_PATH, which omnisus does not support.
    assert caught.value.__cause__ is None and caught.value.__suppress_context__
    assert "OVERRIDE_DATA_PATH" not in str(caught.value)


def test_a_copy_put_back_at_the_original_path_opens(original, tmp_path) -> None:
    folder, rows = original
    copy = tmp_path / "B"
    shutil.copytree(folder, copy)
    shutil.rmtree(folder)
    shutil.copytree(copy, folder)

    assert sus.read("sim_obitos", target=_target(folder)).height == rows
    with sus.Lake.local(_target(folder)) as lake:
        assert "sim_obitos" in lake.tables()


def test_an_equivalent_spelling_of_the_same_folder_opens(
    original, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A relative path, or one through a symlink (as macOS's /tmp is to /private/tmp),
    names the folder the lake was created in."""
    folder, rows = original
    monkeypatch.chdir(tmp_path)
    relative = f"ducklake:{os.path.join('A', 'omnisus.ducklake')}"
    (tmp_path / "link").symlink_to(folder, target_is_directory=True)

    assert sus.read("sim_obitos", target=relative).height == rows
    assert sus.read("sim_obitos", target=_target(tmp_path / "link")).height == rows


@pytest.mark.parametrize(
    ("catalog_uri", "storage_root"),
    [
        ("postgresql://user:dummy@localhost/lake", "/srv/lake"),
        ("sqlite:/srv/lake-catalog.sqlite", "s3://bucket/lake"),
    ],
)
def test_a_remote_catalog_or_object_storage_is_not_compared(catalog_uri, storage_root) -> None:
    """Only a local catalog with local storage is tied to a folder: for a PostgreSQL
    catalog or object storage the catalog is not even asked."""
    con = Mock()
    assert (
        storage_mismatch(con, alias="lake", catalog_uri=catalog_uri, storage_root=storage_root)
        is None
    )
    con.execute.assert_not_called()
