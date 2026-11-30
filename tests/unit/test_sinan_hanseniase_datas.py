"""HANSBR26 of 2026-07-06 publishes dates later than the file itself (#278).

The fixture is the whole file. Read as the import reads it, ten date fields hold values
after the day the server dated the file (``tests/fixtures/FIXTURES.md``): ``dt_transrm``
in every filled value (years 4602 to 4616), and nine others in part. The values stay as
published (AGENTS.md rule 1); the dictionary declares the issue ``data-implausivel`` on
exactly those fields, which ``test_every_date_reads_every_fixture_strictly`` reads as
the declared exception; this test adds the counts and that no other field declares it.
The counts of this file and of every ``HANSBR`` on the server are in
``evidence/2026-11-29-hansbr-datas/``.
"""

from __future__ import annotations

from datetime import date

import polars as pl

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.dictionaries import load_dicionario
from tests.unit.test_fixture_provenance import load_fixture_rows

FIXTURE = "sinan_hanseniase_br_2026"
ISSUE = "data-implausivel"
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

    declared = {
        f["name"]
        for f in load_dicionario("sinan_hanseniase").fields
        if ISSUE in {i["id"] for i in f.get("x-metadata", {}).get("issues", [])}
    }
    assert declared == set(LATE)
