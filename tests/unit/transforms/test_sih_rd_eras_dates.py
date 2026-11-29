"""RD 1992-2007: the dates of each era (issue #12, decision 2).

Real data: the four RR fixtures of the two eras (``tests/fixtures/FIXTURES.md``), the three
packaged ``RD.DEF`` (TAB_SIH of 1992-1997, 1998-2003 and 2003-2007, SHA-256 in
``vinculos.json``) and ``evidence/2026-11-18-layout-reduzida-sihd/layout.csv``, the rows of
``Layout_REDUZIDA.pdf`` (``sihsus-f6084d22de30``).

From 1998-01, ``NASC``, ``DT_INTER`` and ``DT_SAIDA`` are C8 and read as ``yyyyMMdd``; the
document gives that format only for layout 19 (2006-04 to 2007-12), so the rest is measured,
as the plan of #9 says. Until 1997-12 they are C6 ``aammdd``: no source gives the century,
so they stay ``string`` with an issue.
"""

from __future__ import annotations

import csv
from importlib.resources import files
from pathlib import Path

import polars as pl
import pytest

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.cnv import parse_def
from omnisus.transforms.dictionaries import load_dicionario
from tests.unit.test_fixture_provenance import load_fixture_rows

ROOT = Path(__file__).resolve().parents[3]
CNV = files("omnisus.data.dicionarios") / "sources" / "cnv"
LAYOUT = ROOT / "evidence/2026-11-18-layout-reduzida-sihd/layout.csv"
CENSUS = ROOT / "evidence/2026-10-01-rd-1992-2007-layouts/census.csv"
ERA1 = "sih_aih_reduzida_1992_1997"
ERA2 = "sih_aih_reduzida_1998_2007"
DATES = ("nasc", "dt_inter", "dt_saida")
ERA1_FIXTURES = ("sih_rd_rr_1994_12_mini", "sih_rd_rr_1997_09_mini")
ERA2_FIXTURES = ("sih_rd_rr_2004_07_excerpt", "sih_rd_rr_2007_12_mini")
# Packaged RD.DEF -> its TAB_SIH source in registry.json.
DEFS = {
    "sih_199201_199712/RD.DEF": "sih-tab-b433310785e0",
    "sih_199801_200307/RD.DEF": "sih-tab-171271844c06",
    "sih_200308_200712/RD.DEF": "sih-tab-80582969071f",
}


def _field(dataset: str, name: str) -> dict:
    return next(f for f in load_dicionario(dataset).raw["schema"]["fields"] if f["name"] == name)


def _filled(dbc_fixture, dataset: str, fixture: str, name: str) -> pl.Series:
    raw = dbc_fixture(fixture).read_bytes()
    values = dbc_bytes_to_lazyframe(raw, dataset=dataset).collect()[name].str.strip_chars()
    return values.filter(values.is_not_null() & (values != ""))


def _def_lines(member: str, name: str) -> list[tuple[int, str, int | None]]:
    """(line number, label, start) of every line of the DEF that binds the field."""
    text = (CNV / member).read_bytes().decode("latin-1")
    out = []
    for number, line in enumerate(text.splitlines(), start=1):
        for b in parse_def(line):
            if b.field == name.upper():
                out.append((number, b.label, b.start))
    return out


def _format_claim(name: str) -> dict:
    claims = _field(ERA2, name)["x-metadata"]["claims"]
    return next(c for c in claims if c["target"] == "/field/format")


@pytest.mark.parametrize("name", DATES)
def test_era_2_dates_are_dates_read_as_yyyymmdd_and_measured(name) -> None:
    field = _field(ERA2, name)
    assert field["type"] == "date" and field["x-format"] == "yyyyMMdd"
    claim = _format_claim(name)
    assert (claim["method"], claim["status"], claim["reviewer"]) == (
        "fixture-measure",
        "unreviewed",
        None,
    )
    (issue,) = [i for i in field["x-metadata"]["issues"] if i["id"] == "formato-sem-documento"]
    assert issue["status"] == "open"
    assert "2006-04 a 2007-12" in issue["description"]


@pytest.mark.parametrize("name", DATES)
def test_each_era_2_fixture_is_an_observation_with_what_it_shows(name, dbc_fixture) -> None:
    observations = _field(ERA2, name)["x-metadata"]["observations"]
    assert [o["scope"].split(",")[0] for o in observations] == [
        f"Fixture {f}" for f in ERA2_FIXTURES
    ]
    rows = {r["file"]: r for r in load_fixture_rows()}
    for fixture, observation in zip(ERA2_FIXTURES, observations, strict=True):
        row = rows[f"dbc/{fixture}.dbc"]
        assert (observation["url"], observation["sha256"]) == (row["source"], row["source_sha256"])
        assert observation["file"] == row["source"].rsplit("/", 1)[1]
        assert (observation["field_name"], observation["uf"]) == (name, "RR")
        values = _filled(dbc_fixture, ERA2, fixture, name)
        assert values.len() == int(row["records"])
        parsed = values.str.strptime(pl.Date, "%Y%m%d")
        both = values.str.strptime(pl.Date, "%d%m%Y", strict=False).drop_nulls().len()
        assert observation["observed"] == {
            "pattern": "yyyyMMdd",
            "filled": values.len(),
            "valid": values.len(),
            "valid_min": parsed.min().isoformat(),
            "valid_max": parsed.max().isoformat(),
            "also_valid_as_ddMMyyyy": both,
        }


@pytest.mark.parametrize("name", DATES)
def test_layout_reduzida_gives_aaaammdd_and_the_claim_quotes_its_row(name) -> None:
    """Layout 19 only: the README of the evidence ties the document to 2006-04..2007-12."""
    with LAYOUT.open(encoding="utf-8", newline="") as f:
        (row,) = [r for r in csv.reader(f) if r[1] == name.upper()]
    page, physical, kind, width, _, description = row
    assert (page, kind, width) == ("1", "C", "8") and description.endswith("(AAAAMMDD)")
    evidence = _format_claim(name)["evidence"]
    assert evidence[0] == {
        "source_id": "sihsus-f6084d22de30",
        "pages": [1],
        "locator": f'ARQUIVO REDUZIDA - SIHD, linha {physical} C 8: "{description}"',
    }


@pytest.mark.parametrize("name", ["dt_inter", "dt_saida"])
def test_the_three_defs_place_the_year_at_3_and_the_month_at_5_and_no_day(name) -> None:
    """ANO.CNV at 3 and MESES.CNV at 5 fit a C8 yyyyMMdd; the "(92-97)" lines, at 1 and 3,
    fit the C6 of 1992-1997. No line gives the day."""
    evidence = _format_claim(name)["evidence"][1:]
    assert [e["source_id"] for e in evidence] == list(DEFS.values())
    for member, item in zip(DEFS, evidence, strict=True):
        lines = _def_lines(member, name)
        assert {s for _, label, s in lines if "(92-97)" not in label} == {3, 5}
        assert {s for _, label, s in lines if "(92-97)" in label} == {1, 3}
        year, month = [n for n, label, s in lines if "(92-97)" not in label and s in (3, 5)][-2:]
        assert month == year + 1
        assert item["locator"].startswith(f"RD.DEF, linhas {year}-{month}: ")


@pytest.mark.parametrize("name", DATES)
def test_the_census_has_c6_until_1997_12_and_c8_from_1998_01(name) -> None:
    """census.csv: every file of 1992-01 to 1997-12 publishes the field as C6, every file
    of 1998-01 to 2007-12 as C8; each era's issue says so."""
    with CENSUS.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    specs: dict[str, set[str]] = {ERA1: set(), ERA2: set()}
    for row in rows:
        words = row["fields"].split(" ")
        spec = dict(zip(words[::2], words[1::2], strict=True))[name.upper()]
        specs[ERA1 if row["month"] < "1998-01" else ERA2].add(spec)
    assert specs == {ERA1: {"C6.0"}, ERA2: {"C8.0"}}
    era1 = _field(ERA1, name)["x-metadata"]["issues"][0]["description"]
    era2 = next(
        i["description"]
        for i in _field(ERA2, name)["x-metadata"]["issues"]
        if i["id"] == "formato-sem-documento"
    )
    assert "C6 em todos os arquivos de 1992-01 a 1997-12" in era1
    assert "C8 em todos os arquivos de 1998-01 a 2007-12" in era2


def test_no_def_binds_nasc() -> None:
    assert not any(_def_lines(member, "nasc") for member in DEFS)
    assert len(_format_claim("nasc")["evidence"]) == 1


@pytest.mark.parametrize("name", DATES)
def test_era_1_dates_stay_strings_with_six_digits_and_an_issue(name, dbc_fixture) -> None:
    field = _field(ERA1, name)
    assert field["type"] == "string" and "x-format" not in field
    for fixture in ERA1_FIXTURES:
        assert _filled(dbc_fixture, ERA1, fixture, name).str.contains(r"^\d{6}$").all()
    (issue,) = field["x-metadata"]["issues"]
    assert (issue["id"], issue["status"]) == ("data-aammdd-sem-seculo", "open")


def test_read_as_19aa_two_births_of_rdrr9412_come_after_the_admission(dbc_fixture) -> None:
    """The issue's example: in RDRR9412, two records with nasc 9412xx and idade 99 have a
    nasc later than their dt_inter if the year is 19aa; RDRR9709 has none."""
    raw = dbc_fixture("sih_rd_rr_1994_12_mini").read_bytes()
    frame = dbc_bytes_to_lazyframe(raw, dataset=ERA1).collect()
    after = frame.filter(pl.col("nasc") > pl.col("dt_inter")).sort("nasc")
    assert after.select("nasc", "dt_inter", "idade").rows() == [
        ("941202", "941201", 99),
        ("941227", "941222", 99),
    ]
    raw = dbc_fixture("sih_rd_rr_1997_09_mini").read_bytes()
    frame = dbc_bytes_to_lazyframe(raw, dataset=ERA1).collect()
    assert frame.filter(pl.col("nasc") > pl.col("dt_inter")).height == 0
    (issue,) = _field(ERA1, "nasc")["x-metadata"]["issues"]
    assert "'941227'" in issue["description"] and "'941222'" in issue["description"]
