"""TUBEBR19 publishes one-character codes right-aligned, and the stage keeps them so (#146).

Codes stay as published (AGENTS.md, invariants): ``' 2'`` is stored with its space, so a
filter on ``'2'`` misses it, and only the label, which strips the space, reads it as
``'2'``. ``docs/sources/sinan_tuberculose.md`` ("Armadilhas") tells the researcher; the
counts of the whole file are in ``evidence/2026-11-29-sinan-codigos-alinhados/``.
"""

from __future__ import annotations

import polars as pl

from omnisus.sources.datasus_ftp.staging import dbc_bytes_to_parquet
from omnisus.transforms.dictionaries import load_dicionario


def test_tubebr19_stores_situa_ence_with_the_space_and_labels_it(dbc_fixture, tmp_path):
    raw = dbc_fixture("sinan_tuberculose_br_2019_excerpt").read_bytes()
    dbc_bytes_to_parquet(raw, tmp_path / "s.parquet", dataset="sinan_tuberculose", ano=2019)
    stored = pl.read_parquet(tmp_path / "s.parquet")["situa_ence"].value_counts()
    counts = dict(stored.rows())
    assert counts[" 2"] == 122 and counts[" 3"] == 13 and counts["10"] == 1
    assert "2" not in counts and "3" not in counts

    tb = load_dicionario("sinan_tuberculose")
    assert tb.decode("situa_ence", " 2") == tb.decode("situa_ence", "2") == "Abandono"
    assert tb.decode("situa_ence", " 3") == "Óbito por TB"
