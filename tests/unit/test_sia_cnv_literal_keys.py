"""The CNV keys '0-' and ' D' against the files the census of #73 read.

``CARAT_AT.CNV`` (line 12) lists ``0-`` and ``RACA_COR.CNV`` (line 11) lists `` D`` (a
leading space), and the reader keeps both as literal keys of the maps it writes.
``evidence/2026-11-29-sia-catend-racacor/`` counts the raw bytes of the two fields in
the files of the 2026-10-07 census from 2008-01 (PA of RR, AQ and AR of AL): neither
key is published there. Each field that was read and carries the key has an open issue
that says so with the census's reach; the reader and the maps do not change (#73). The
files are not committed: ``PARR2401``, which is, ties the census to real bytes.
"""

from __future__ import annotations

import ast
import csv
from pathlib import Path

import pytest

from omnisus.transforms.dictionaries import load_dicionario
from tests.unit.test_fixture_provenance import load_fixture_rows

FOLDER = "evidence/2026-11-29-sia-catend-racacor"
CENSUS = Path(__file__).resolve().parents[2] / FOLDER
SERIES = {
    "PA": "sia_producao_ambulatorial",
    "AQ": "sia_apac_quimioterapia",
    "AR": "sia_apac_radioterapia",
}
# (series, field, key) for every field read whose map holds the key. AQ's AP_CATEND is
# read but its dictionary has no map, so no key to annotate.
ANNOTATED = [
    ("PA", "PA_CATEND", "0-"),
    ("PA", "PA_RACACOR", " D"),
    ("AQ", "AP_RACACOR", " D"),
    ("AR", "AP_CATEND", "0-"),
    ("AR", "AP_RACACOR", " D"),
]


def _rows(name: str) -> list[dict[str, str]]:
    with (CENSUS / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _published(series: str, field: str) -> dict[str, int]:
    """Value as the DBF stores it (trailing spaces kept) -> records."""
    return {
        ast.literal_eval(r["value"]): int(r["records"])  # census.py writes repr()
        for r in _rows("values.csv")
        if (r["series"], r["field"]) == (series, field)
    }


def _records(series: str) -> int:
    return sum(int(r["records"]) for r in _rows("files.csv") if r["file"].startswith(series))


def test_the_census_reads_one_file_per_month_and_ties_to_a_committed_fixture() -> None:
    files = {r["file"]: r for r in _rows("files.csv")}
    for series in SERIES:
        months = sorted(name[-8:-4] for name in files if name.startswith(series))
        assert len(months) == 223 and (months[0], months[-1]) == ("0801", "2607"), series
    (fixture,) = [r for r in load_fixture_rows() if r["source"].endswith("/PARR2401.dbc")]
    assert files["PARR2401.dbc"]["sha256"] == fixture["source_sha256"]


@pytest.mark.parametrize(("series", "field", "key"), ANNOTATED)
def test_the_key_is_not_published_and_the_field_says_so(series, field, key) -> None:
    published = _published(series, field)
    assert sum(published.values()) == _records(series)
    assert key.ljust(2) not in published
    definition = load_dicionario(SERIES[series]).field_def(field.lower())
    assert key in definition["x-decode"]  # the reader does not change
    (issue,) = [
        i
        for i in definition["x-metadata"].get("issues", [])
        if i["id"] == "chave-do-cnv-nao-publicada"
    ]
    assert issue["status"] == "open"
    text = issue["description"]
    assert FOLDER in text and f"'{key}'" in text
    assert f"{_records(series)} registros" in text
    assert "não diz que a chave nunca é publicada" in text
