"""csv_excerpt cuts a CSV member of a DATASUS zip down to chosen records, byte for byte (#161).

The input is the committed excerpt of tbEstabelecimento202312.csv
(tests/fixtures/FIXTURES.md, cnes_base/); tests/integration/test_csv_excerpt_real.py
cuts the server's whole file.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

import pytest
from scripts.csv_excerpt import excerpt_csv

from tests.unit.test_fixture_provenance import load_fixture_rows

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "cnes_base"
ZIP = FIXTURE / "BASE_DE_DADOS_CNES_202312.ZIP"
MEMBER = "tbEstabelecimento202312.csv"


def _csv() -> bytes:
    with zipfile.ZipFile(ZIP) as zf:
        return zf.read(MEMBER)


def _note() -> str:
    (row,) = [r for r in load_fixture_rows() if r["file"] == f"cnes_base/{ZIP.name}"]
    return row["note"]


def _line(code: str) -> bytes:
    (line,) = [ln for ln in _csv().splitlines(keepends=True) if f'";"{code}";"'.encode() in ln]
    return line


def test_cutting_the_excerpt_again_by_its_note_changes_nothing() -> None:
    """The codes and the ``blanked:`` list of FIXTURES.md give back the committed CSV."""
    note = _note()
    codes = re.findall(r"\b\d{7}\b", note.split(";")[0])
    blanks = note.split("blanked: ")[1].split(", ")
    assert len(codes) == 6
    assert excerpt_csv(_csv().splitlines(keepends=True), "CO_CNES", codes, blanks) == _csv()


def test_the_chosen_records_keep_their_bytes_in_the_order_of_the_values() -> None:
    header = _csv().splitlines(keepends=True)[0]
    got = excerpt_csv(_csv().splitlines(keepends=True), "CO_CNES", ["4339517", "2319659"], [])
    assert got == header + _line("4339517") + _line("2319659")


def test_a_blank_with_a_condition_empties_only_the_matching_records() -> None:
    lines = _csv().splitlines(keepends=True)
    codes = ["2320886", "0860638"]
    got = excerpt_csv(lines, "CO_CNES", codes, ["NO_FANTASIA:CO_CNES=0860638"])
    header, kept, blanked = got.splitlines(keepends=True)
    assert kept == _line("2320886")
    fantasia = header.decode("latin-1").strip().split(";").index('"NO_FANTASIA"')
    before = _line("0860638").decode("latin-1").split(";")
    after = blanked.decode("latin-1").split(";")
    assert before[fantasia] != '""'
    assert after == [*before[:fantasia], '""', *before[fantasia + 1 :]]


def test_a_code_the_file_lacks_fails() -> None:
    with pytest.raises(ValueError, match="no record with CO_CNES 9999999"):
        excerpt_csv(_csv().splitlines(keepends=True), "CO_CNES", ["2320886", "9999999"], [])
