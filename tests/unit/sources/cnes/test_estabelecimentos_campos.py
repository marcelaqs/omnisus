"""The ST dictionary declares every field the two ST fixtures publish (#70).

STRR2401 and an excerpt of STSP2212 (FIXTURES.md) carry the same 208 fields in the same
order; the dictionary listed 12 of them, and `check_columns` gave the other 199 the rule
"not in dictionary".
"""

from __future__ import annotations

import polars as pl
import pytest
from scripts.gen_dicionario import fields_of

import omnisus as sus
from omnisus.sources.datasus_ftp import dbc
from omnisus.sources.datasus_ftp.library_columns import is_library_field
from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.dictionaries import load_dicionario

FIXTURES = ("cnes_rr_2024_01_mini", "cnes_st_sp_2022_12_excerpt")


@pytest.mark.parametrize("fixture", FIXTURES)
def test_the_dictionary_declares_every_field_of_the_file_in_its_order(dbc_fixture, fixture):
    physical = fields_of(dbc.decompress_bytes(dbc_fixture(fixture).read_bytes()))
    # DT_EXPED is C(8) in the file; the dictionary reads it as a yyyyMMdd date (#279).
    physical = [{**f, "type": "date"} if f["name"] == "dt_exped" else f for f in physical]
    declared = [
        {"name": field["name"], "type": field["type"]}
        for field in load_dicionario("cnes_estabelecimentos").fields
        if not is_library_field(field)
    ]

    assert len(physical) == 208
    assert declared == physical


@pytest.mark.parametrize("fixture", FIXTURES)
def test_check_columns_finds_no_field_outside_the_dictionary(dbc_fixture, fixture):
    raw = dbc_fixture(fixture).read_bytes()
    frame = dbc_bytes_to_lazyframe(raw, dataset="cnes_estabelecimentos").collect()

    report = sus.check_columns("cnes_estabelecimentos", frame)

    assert frame.width == 208
    assert report.filter(pl.col("rule") == "not in dictionary")["column"].to_list() == []
