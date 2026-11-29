"""RD 1998-2007: marca_uti takes the map of the era's MARCAUTI.CNV (issue #12, decision 5).

Real data: ``sih_199201_199712/MARCAUTI.CNV``, read from TAB_SIH_199201-199712.zip and
byte-identical in the two other era packages
(``evidence/2026-11-29-rd-1992-2007-cnv-da-era/members.csv``); the three packaged RD.DEF,
which bind MARCA_UTI to it at position 1; the census
(``evidence/2026-10-01-rd-1992-2007-layouts/census.csv``), C2 in every file of 1998-01 to
2007-12; and the two RR fixtures of the era.

The era's map is not the one of 2008 (the issue's first comment): ``00`` is "UTI tipo I ou
não utilizou UTI" here.
"""

from __future__ import annotations

import csv
import hashlib
import json
from importlib.resources import files
from pathlib import Path

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.cnv import cnv_map, parse_cnv
from omnisus.transforms.dictionaries import load_dicionario

ROOT = Path(__file__).resolve().parents[3]
CNV = files("omnisus.data.dicionarios") / "sources" / "cnv"
EVIDENCE = ROOT / "evidence/2026-11-29-rd-1992-2007-cnv-da-era/members.csv"
ERA2 = "sih_aih_reduzida_1998_2007"
MEMBER = "sih_199201_199712/MARCAUTI.CNV"
PACKAGES = {
    "TAB_SIH_199201-199712.zip": "sih_199201_199712",
    "TAB_SIH_199801-200307.zip": "sih_199801_200307",
    "TAB_SIH_200308-200712.zip": "sih_200308_200712",
}


def _field() -> dict:
    return next(
        f for f in load_dicionario(ERA2).raw["schema"]["fields"] if f["name"] == "marca_uti"
    )


def test_the_packaged_member_has_the_bytes_the_three_packages_publish() -> None:
    raw = (CNV / MEMBER).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    with EVIDENCE.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["member"] == "MARCAUTI.CNV"]
    assert {r["zip"] for r in rows} == set(PACKAGES)
    assert {r["sha256"] for r in rows} == {digest}
    membros = json.loads((CNV / "vinculos.json").read_text(encoding="utf-8"))["membros"]
    for package in PACKAGES.values():
        assert membros[f"{package}/MARCAUTI.CNV"]["sha256"] == digest


def test_marca_uti_of_1998_2007_is_the_map_of_marcauti_cnv() -> None:
    field = _field()
    table = cnv_map(parse_cnv((CNV / MEMBER).read_bytes().decode("latin-1")))
    assert field["x-decode"] == table
    assert field["x-decode"]["00"] == "UTI tipo I ou não utilizou UTI"
    (claim,) = field["x-metadata"]["claims"]
    assert (claim["target"], claim["method"]) == ("/field/codes", "cnv-parse")
    assert [e["source_id"] for e in claim["evidence"]] == [
        "sih-tab-b433310785e0",
        "sih-tab-171271844c06",
        "sih-tab-80582969071f",
    ]


def test_every_marca_uti_of_the_era_fixtures_has_a_label_and_two_characters(dbc_fixture) -> None:
    with (ROOT / "evidence/2026-10-01-rd-1992-2007-layouts/census.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        specs = set()
        for row in csv.DictReader(f):
            if row["month"] >= "1998-01":
                words = row["fields"].split(" ")
                specs.add(dict(zip(words[::2], words[1::2], strict=True))["MARCA_UTI"])
    assert specs == {"C2.0"}
    labels = _field()["x-decode"]
    for fixture in ("sih_rd_rr_2004_07_excerpt", "sih_rd_rr_2007_12_mini"):
        raw = dbc_fixture(fixture).read_bytes()
        values = set(dbc_bytes_to_lazyframe(raw, dataset=ERA2).collect()["marca_uti"])
        assert values <= set(labels), fixture
