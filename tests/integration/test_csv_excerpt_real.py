"""The CNES fixture is cut again from the server's file and comes out the same (#161).

Downloads ``BASE_DE_DADOS_CNES_202312.ZIP`` (576 MB) from the DATASUS FTP, checks it is
the file FIXTURES.md names, and cuts it with ``scripts/csv_excerpt.py`` by the codes
and the ``blanked:`` list of its row.

Run with: uv run pytest tests/integration/test_csv_excerpt_real.py -m integration
"""

from __future__ import annotations

import hashlib
import re
import zipfile
from pathlib import Path

import pytest
from scripts.csv_excerpt import excerpt_csv

from omnisus.sources.cnes.importers.master_ftp import download_base
from tests.unit.test_fixture_provenance import FIXTURES, load_fixture_rows

pytestmark = [pytest.mark.integration, pytest.mark.e2e]

FILE = "cnes_base/BASE_DE_DADOS_CNES_202312.ZIP"
MEMBER = "tbEstabelecimento202312.csv"


def test_the_cnes_fixture_is_the_cut_of_the_server_file(tmp_path: Path) -> None:
    (row,) = [r for r in load_fixture_rows() if r["file"] == FILE]
    codes = re.findall(r"\b\d{7}\b", row["note"].split(";")[0])
    blanks = row["note"].split("blanked: ")[1].split(", ")
    downloaded = download_base("202312", tmp_path, timeout_seconds=600.0)
    digest = hashlib.sha256(downloaded.path.read_bytes()).hexdigest()
    assert digest == row["source_sha256"]
    with zipfile.ZipFile(downloaded.path) as zf, zf.open(MEMBER) as raw:
        cut = excerpt_csv(raw, "CO_CNES", codes, blanks)
    with zipfile.ZipFile(FIXTURES / FILE) as zf:
        assert cut == zf.read(MEMBER)
