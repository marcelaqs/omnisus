"""RD 1992-2007: the references each era declares (issue #12, decision 4).

The grouping CNVs the three ``RD.DEF`` bind to these fields (municipality, region, UF,
CID chapters) do not become ``x-decode``; the codes go by reference to the bootstrap
vocabularies instead. Municipalities in both eras; CID-10 only from 1998-01, since
``diag_princ`` holds CID-9 until 1997-12. ``tests/unit/test_references.py`` joins them over
the four RR fixtures of the eras (real data) and lists every value that finds no row.
"""

from __future__ import annotations

import pytest

from omnisus.transforms.dictionaries import load_dicionario

EXPECTED = {
    "sih_aih_reduzida_1992_1997": {
        "munic_res": ("aux_municipios", "codigo_6"),
        "munic_mov": ("aux_municipios", "codigo_6"),
    },
    "sih_aih_reduzida_1998_2007": {
        "munic_res": ("aux_municipios", "codigo_6"),
        "munic_mov": ("aux_municipios", "codigo_6"),
        "diag_princ": ("aux_cid10", "codigo"),
        "diag_secun": ("aux_cid10", "codigo"),
        "cid_notif": ("aux_cid10", "codigo"),
        "cid_asso": ("aux_cid10", "codigo"),
        "cid_morte": ("aux_cid10", "codigo"),
    },
}


@pytest.mark.parametrize("dataset", sorted(EXPECTED))
def test_each_era_declares_exactly_these_references(dataset) -> None:
    declared = {
        f["name"]: (fk["reference"]["resource"], fk["reference"]["fields"])
        for f in load_dicionario(dataset).fields
        for fk in f.get("foreignKeys", [])
    }
    assert declared == EXPECTED[dataset]


def test_the_cid9_columns_of_1992_1997_declare_no_cid10_reference() -> None:
    fields = {f["name"]: f for f in load_dicionario("sih_aih_reduzida_1992_1997").fields}
    assert "foreignKeys" not in fields["diag_princ"]
    assert "foreignKeys" not in fields["diag_sec"]
