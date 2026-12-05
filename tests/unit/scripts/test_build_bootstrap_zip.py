"""The pure parts of scripts/build_bootstrap_zip.py, on excerpts of the SIGTAP and base
files the build reads (tests/fixtures/FIXTURES.md); the build itself needs the DATASUS
server."""

from __future__ import annotations

import io
import json
import zipfile
from importlib.resources import files
from pathlib import Path

import polars as pl
import pytest
from dbfread2 import DBF
from scripts.build_bootstrap_zip import (
    CID10_FROM_PROTOCOLOS,
    ENCODING,
    NEW_MUNICIPALITIES,
    PROTOCOLOS,
    SIGTAP,
    TABELAS,
    TERRITORIAL,
    _from_territorial,
    _member,
    assemble,
    aux_cid10,
    aux_municipios,
    parse_tb_cid,
    protocolos_cid10,
    sigtap_cid10,
)

from omnisus.metadata import sources_registry

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"
SIGTAP_FIXTURES = FIXTURES / "sigtap"
# tb_cid.txt codes that CID10.DBF (2020) lacks: the 9 of the first review, plus A925, A97,
# C823 to C826 and W460 to W469.
MISSING = [
    "A925", "A97", "C823", "C824", "C825", "C826", "N182", "N183", "N184", "N185", "P354",
    "U09", "U099", "U10", "U109", *[f"W46{n}" for n in range(10)],
]  # fmt: skip


# The six records of tb_municip.dbf in 06-base_territorial_jun26.zip that CADMUN.DBF
# lacks, as dbfread2 reads them with cp1252 (auxiliares/tb_municip_excerpt.dbf).
TB_MUNICIP = {
    r["CO_MUNICIP"]: dict(r)
    for r in DBF(FIXTURES / "auxiliares" / "tb_municip_excerpt.dbf", encoding="cp1252")
}
PINTO_BANDEIRA = TB_MUNICIP["431454"]
NAZARIA = TB_MUNICIP["220672"]  # the one without NU_AREA
# CO_STATUS of the 5725 records: ATIVO 5571, REG ADM 63, TRANS 60, IGNR 27, EXTIN 2,
# IGNOR 2 (evidence/2026-10-31-tb-municip-co-status/). The build takes only the enum of
# aux_municipios.yaml, CADMUN's four.
SITUACAO = ["ATIVO", "EXTIN", "IGNOR", "TRANS"]


def tb_cid_files() -> tuple[list[str], list[str]]:
    layout = (
        (SIGTAP_FIXTURES / "tb_cid_layout_202610.txt").read_text(encoding="latin-1").splitlines()
    )
    lines = (SIGTAP_FIXTURES / "tb_cid_202610.txt").read_text(encoding="latin-1").splitlines()
    return layout, lines


def packaged_codes() -> set[str]:
    raw = (files("omnisus.data") / "auxiliares-bootstrap.zip").read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        return set(pl.read_parquet(zf.read("aux_cid10.parquet"))["codigo"])


def test_tb_cid_is_read_with_its_layout() -> None:
    codes = parse_tb_cid(*tb_cid_files())
    assert len(codes) == 14246
    assert codes["N185"] == "Doença renal crônica, estádio 5"
    assert codes["A97"] == "Dengue (AGRAVO DE NOTIFICAÇÃO COMPULSÓRIA)"


def test_a_changed_tb_cid_layout_stops_the_build() -> None:
    """Synthetic layout: the malformed-input case of AGENTS.md rule 2."""
    layout, lines = tb_cid_files()
    layout[2] = "NO_CID,90,5,94,VARCHAR2"
    with pytest.raises(SystemExit, match=r"tb_cid_layout\.txt changed"):
        parse_tb_cid(layout, lines)


def test_sigtap_cid10_is_every_code_the_dbf_lacks() -> None:
    layout, lines = tb_cid_files()
    have = packaged_codes() - set(MISSING)
    found = sigtap_cid10(layout, lines, have)
    assert [c for c, _ in found] == MISSING
    assert dict(found)["W469"] == "Contato com agulha hipodérmica - local não especificado"
    assert sigtap_cid10(layout, lines, packaged_codes()) == []


def test_cid10_dbf_description_must_repeat_its_code() -> None:
    """Synthetic row: the malformed-input case of AGENTS.md rule 2."""
    with pytest.raises(SystemExit, match="A00: DESCR does not start with its code"):
        aux_cid10([{"CID10": "A00", "DESCR": "B00 Colera"}], [], [], [])


def test_a_territorial_record_takes_cadmuns_columns() -> None:
    assert _from_territorial(PINTO_BANDEIRA) == {
        "MUNCODDV": "4314548",
        "MUNCOD": "431454",
        "MUNNOME": "Pinto Bandeira",
        "UFCOD": "43",
        "SITUACAO": "ATIVO",
        "ANOINST": "2013",
        "ANOEXT": "",
        "SUCESSOR": "",
        "LATITUDE": -29.09777778,
        "LONGITUDE": -51.45027778,
        "ALTITUDE": 638,
        "AREA": 104.821,
        "RSAUDCOD": None,
        "MSAUDCOD": None,
    }


def test_a_territorial_record_without_area_has_none() -> None:
    nazaria = _from_territorial(NAZARIA)
    assert (nazaria["ANOINST"], nazaria["ALTITUDE"], nazaria["AREA"]) == ("2009", 72, None)


@pytest.mark.parametrize("status", SITUACAO)
def test_every_status_the_dictionary_accepts_is_accepted(status: str) -> None:
    assert _from_territorial({**PINTO_BANDEIRA, "CO_STATUS": status})["SITUACAO"] == status


@pytest.mark.parametrize("status", ["REG ADM", "IGNR", "EM INSTALACAO"])
def test_a_status_outside_the_dictionary_stops_the_build(status: str) -> None:
    """The real record with CO_STATUS changed: the malformed-input case of AGENTS.md rule 2.
    REG ADM and IGNR are in the base but not in the dictionary's enum."""
    with pytest.raises(SystemExit, match=f"CO_STATUS '{status}'"):
        _from_territorial({**PINTO_BANDEIRA, "CO_STATUS": status})


def test_a_decimal_altitude_stops_the_build() -> None:
    """The real record with NU_ALTITUD changed: the malformed-input case of AGENTS.md rule 2.
    The six altitudes are whole; a decimal one would be truncated by int()."""
    with pytest.raises(SystemExit, match="NU_ALTITUD '638,5'"):
        _from_territorial({**PINTO_BANDEIRA, "NU_ALTITUD": "638,5"})


def test_aux_municipios_appends_the_territorial_records() -> None:
    frame = aux_municipios([], [PINTO_BANDEIRA, NAZARIA])
    assert frame.select("codigo_6", "nome", "ano_instalacao", "area").rows() == [
        ("431454", "Pinto Bandeira", 2013, 104.821),
        ("220672", "Nazaria", 2009, None),
    ]


def test_a_territorial_code_cadmun_already_has_stops_the_build() -> None:
    """CADMUN with Pinto Bandeira, built from the real record: the clash the build refuses."""
    with pytest.raises(SystemExit, match=r"CADMUN already has \['431454'\]"):
        aux_municipios([_from_territorial(PINTO_BANDEIRA)], [PINTO_BANDEIRA])


# The build put together from sources already read (#170): the TABELAS files are whole or
# their first records (tests/fixtures/FIXTURES.md, auxiliares/), as the build reads them.
AUXILIARES = FIXTURES / "auxiliares"
TABELAS_FIXTURES = {
    "TABUF.DBF": "TABUF.DBF",
    "CADMUN.DBF": "CADMUN_excerpt.dbf",
    "CID10.DBF": "CID10_excerpt.dbf",
    "CIDCAP10.DBF": "CIDCAP10.DBF",
    "TABOCUP.DBF": "TABOCUP_excerpt.dbf",
    "TABPAIS.DBF": "TABPAIS.DBF",
}


def _registered(url: str) -> dict[str, str]:
    """The source the build records for ``url``: what ``fetch`` returns after its check."""
    entry = next(s for s in sources_registry()["sources"] if s["url"] == url)
    return {"url": url, "sha256": entry["sha256"]}


def _read_tabelas() -> dict:
    return {
        name: (
            [dict(r) for r in DBF(AUXILIARES / fixture, encoding=ENCODING[name])],
            _registered(TABELAS + name),
        )
        for name, fixture in TABELAS_FIXTURES.items()
    }


def _assemble(tmp_path: Path, territorial: list[dict] | None = None) -> zipfile.ZipFile:
    layout, lines = tb_cid_files()
    records = list(TB_MUNICIP.values()) if territorial is None else territorial
    out = tmp_path / "auxiliares-bootstrap.zip"
    assemble(
        _read_tabelas(),
        (records, _registered(TERRITORIAL)),
        (layout, lines, _registered(SIGTAP)),
        out,
    )
    return zipfile.ZipFile(out)


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> zipfile.ZipFile:
    return _assemble(tmp_path_factory.mktemp("build"))


def _table(built: zipfile.ZipFile, table: str) -> pl.DataFrame:
    return pl.read_parquet(built.read(f"{table}.parquet"))


def test_the_built_aux_cid10_holds_every_sigtap_code_cid10_lacks(
    built: zipfile.ZipFile,
) -> None:
    cid10 = {r["CID10"] for r in _read_tabelas()["CID10.DBF"][0]}
    sigtap = set(parse_tb_cid(*tb_cid_files()))
    codes = list(_table(built, "aux_cid10")["codigo"])
    assert len(codes) == len(set(codes))
    assert set(codes) == cid10 | sigtap | {"O987"}
    assert {"A97", "N185", "W469"} <= set(codes) - cid10


def test_the_built_aux_cid10_takes_o987_from_the_protocolos(built: zipfile.ZipFile) -> None:
    """#151: neither CID10.DBF (2020) nor tb_cid.txt (202610) has O987, which the SIM writes
    as the underlying cause of maternal deaths. The Protocolos de codificações especiais em
    mortalidade of the Ministry of Health (2026) gives its description (PDF pp. 33 and 104);
    N181 has no registered document and stays out."""
    rows = _table(built, "aux_cid10").filter(pl.col("codigo").is_in(["O987", "N181"])).rows()
    assert rows == [
        (
            "O987",
            "Doença causada pelo vírus da imunodeficiência humana [HIV] complicando a gravidez, "
            "o parto e o puerpério",
            15,
            "XV. GRAVIDEZ PARTO E PUERPERIO",
            "O94-O99",
            "Outras afeccoes obstetricas NCOP",
        )
    ]


def test_a_protocolos_code_a_table_already_has_stops_the_build() -> None:
    """Once CID10.DBF or the SIGTAP lists O987, the table's text is the one to use."""
    have = {code for code, _ in CID10_FROM_PROTOCOLOS}
    with pytest.raises(SystemExit, match=r"O987 is already in CID10\.DBF or tb_cid\.txt"):
        protocolos_cid10(have)


def test_the_built_aux_municipios_appends_the_six(built: zipfile.ZipFile) -> None:
    codes = list(_table(built, "aux_municipios")["codigo_6"])
    assert len(codes) == 20 + len(NEW_MUNICIPALITIES)  # CADMUN_excerpt.dbf has 20
    assert sorted(codes[20:]) == sorted(NEW_MUNICIPALITIES)


def test_the_manifest_names_the_sources_of_every_table(built: zipfile.ZipFile) -> None:
    tabelas = {name: source for name, (_, source) in _read_tabelas().items()}
    cbo = _member("sim/CBO2002.CNV")[1]
    blocks = _member("sim/CID10-grup_d.cnv")[1]
    manifest = json.loads(built.read("manifest.json"))
    assert {table: entry["sources"] for table, entry in manifest.items()} == {
        "aux_uf": [tabelas["TABUF.DBF"]],
        "aux_municipios": [tabelas["CADMUN.DBF"], _registered(TERRITORIAL)],
        "aux_cid10": [
            tabelas["CID10.DBF"],
            tabelas["CIDCAP10.DBF"],
            blocks,
            _registered(SIGTAP),
            _registered(PROTOCOLOS),
        ],
        "aux_ocupacoes": [tabelas["TABOCUP.DBF"], cbo],
        "aux_paises": [tabelas["TABPAIS.DBF"]],
    }
    assert {table: entry["rows"] for table, entry in manifest.items()} == {
        table: _table(built, table).height for table in manifest
    }


@pytest.mark.parametrize("missing", NEW_MUNICIPALITIES)
def test_a_tb_municip_without_one_of_the_six_stops_the_build(missing: str, tmp_path: Path) -> None:
    territorial = [r for code, r in TB_MUNICIP.items() if code != missing]
    with pytest.raises(SystemExit, match=r"tb_municip\.dbf lacks some of"):
        _assemble(tmp_path, territorial)
    assert not (tmp_path / "auxiliares-bootstrap.zip").exists()
