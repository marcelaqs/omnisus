"""HANSBR26 of 2026-07-06 publishes dates later than the file itself (#278).

The fixture is the whole file. Read as the import reads it, ten date fields hold values
after the day the server dated the file (``tests/fixtures/FIXTURES.md``): ``dt_transrm``
in every filled value (years 4602 to 4616), and nine others in part. The values stay as
published (AGENTS.md rule 1); the dictionary declares the issue ``data-implausivel`` on
exactly those fields, which ``test_every_date_reads_every_fixture_strictly`` reads as
the declared exception; this test adds the counts and that no other field declares it,
except a field that only the census of the server shows (#285): ``censo.csv`` of
``evidence/2026-11-29-hansbr-datas/`` counts every ``HANSBR`` the server listed on
2026-11-29, and ``dt_digita`` has dates after the file in six of them and none in the
fixture.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import polars as pl

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.dictionaries import load_dicionario
from tests.unit.test_fixture_provenance import load_fixture_rows

FIXTURE = "sinan_hanseniase_br_2026"
ISSUE = "data-implausivel"
CENSUS = Path(__file__).parents[2] / "evidence/2026-11-29-hansbr-datas/censo.csv"
LATE = {
    "dt_transrm": 4762,
    "dtinictrat": 1784,
    "dtultcomp": 1736,
    "dt_transsm": 846,
    "dtalta_n": 129,
    "dt_transus": 85,
    "dtmudesq": 42,
    "dt_transse": 6,
    "dt_transrs": 4,
    "dt_transdm": 1,
}


def test_the_dictionary_declares_the_issue_on_the_fields_with_dates_after_the_file(
    dbc_fixture,
) -> None:
    row = next(r for r in load_fixture_rows() if r["file"] == f"dbc/{FIXTURE}.dbc")
    limit = date.fromisoformat(row["server_modified"][:10])
    frame = dbc_bytes_to_lazyframe(
        dbc_fixture(FIXTURE).read_bytes(), dataset="sinan_hanseniase"
    ).collect()
    late = {
        name: n
        for name, dtype in frame.schema.items()
        if dtype == pl.Date and (n := int((frame[name] > limit).sum()))
    }
    assert late == LATE

    assert _declared().keys() == set(LATE) | {"dt_digita"}


def _declared() -> dict[str, str]:
    return {
        f["name"]: i["description"]
        for f in load_dicionario("sinan_hanseniase").fields
        for i in f.get("x-metadata", {}).get("issues", [])
        if i["id"] == ISSUE
    }


def _pt(n: str) -> str:
    return f"{int(n):,}".replace(",", ".")


def test_a_field_with_dates_after_the_file_only_on_the_server_declares_the_issue_from_the_census() -> (
    None
):
    with CENSUS.open(encoding="utf-8", newline="") as handle:
        late = [row for row in csv.DictReader(handle) if int(row["depois"])]
    only_in_census = {row["campo"] for row in late} - set(LATE)
    assert only_in_census == {"dt_digita"}

    declared = _declared()
    for row in late:
        if row["campo"] not in only_in_census:
            continue
        description = declared.get(row["campo"], "")
        assert "evidence/2026-11-29-hansbr-datas/censo.csv" in description
        # One clause per file: its name and server day, how many of the filled, the latest.
        clause = (
            f"{row['arquivo'].removesuffix('.dbc')} de {row['data_servidor'][:10]}, "
            f"{_pt(row['depois'])} de {_pt(row['preenchidos'])} (até {row['max']})"
        )
        assert clause in description, clause
        assert row["depois_troca_antes"] == "0"


def test_the_fixture_row_says_the_server_now_publishes_another_hansbr26() -> None:
    # The fixture stays as the committed proof of the July file (#286); its row names
    # the file the census read at the same path, so nobody takes it for today's.
    row = next(r for r in load_fixture_rows() if r["file"] == f"dbc/{FIXTURE}.dbc")
    with CENSUS.open(encoding="utf-8", newline="") as handle:
        today = next(r for r in csv.DictReader(handle) if r["arquivo"] == "HANSBR26.dbc")
    assert today["sha256"] != row["source_sha256"]
    assert today["registros"] != row["records"]
    for value in (today["sha256"], today["data_servidor"], today["registros"]):
        assert value in row["note"], value
    assert "evidence/2026-11-29-hansbr-datas" in row["note"]
