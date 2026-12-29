"""Build src/omnisus/data/auxiliares-bootstrap.zip from hashed DATASUS files.

    uv run python scripts/build_bootstrap_zip.py

Every source is a file of ``SIM/CID10/TABELAS`` registered in
``sources/registry.json``, plus the TabWin members ``sources/cnv/sim/CBO2002.CNV`` and
``sources/cnv/sim/CID10-grup_d.cnv`` of the repository root, and ``DBF/CBO.dbf`` of
the registered ``TAB_SIH.zip``, which complements ``CBO2002.CNV``. Two newer files
fill what the TABELAS (CADMUN of 2011, CID10 of 2020) lack: ``NEW_MUNICIPALITIES``, from
``tb_municip.dbf`` of the DATASUS territorial base, and every CID-10 code of
``tb_cid.txt`` of the SIGTAP that ``CID10.DBF`` does not have. ``tb_cid.txt`` and its
layout are read from ``sources/sigtap/`` of the repository root, not from the server: the
DATASUS replaces a ``TabelaUnificada_AAAAMM_vNNNN.zip`` when it republishes the month, and
the old name then answers 550 (#162). Each download must match its registered SHA-256,
and each member of ``sources/`` the SHA-256 of ``vinculos.json`` or ``membros.json``,
else the build stops. A CID-10 code
that the SIM writes and neither table has enters with the description of a registered
document, read by a person (``CID10_FROM_DOCUMENTS``). The zip carries
one Parquet file per table and ``manifest.json`` (table -> rows and sources).

``main`` downloads the other sources from the server; :func:`assemble` builds the zip from sources
already read, which is what the tests run on the fixtures.
"""

from __future__ import annotations

import ftplib
import hashlib
import io
import json
import tempfile
import zipfile
from importlib.resources import files
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import polars as pl
import yaml
from dbfread2 import DBF

from omnisus.metadata import sources_registry
from omnisus.transforms.cnv import cnv_map, parse_cnv

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "src" / "omnisus" / "data" / "auxiliares-bootstrap.zip"
CNV_MEMBERS = ROOT / "sources" / "cnv" / "vinculos.json"
CBO_MEMBER = "sih/DBF/CBO.dbf"
SIGTAP_MEMBERS = ROOT / "sources" / "sigtap" / "membros.json"
TABELAS = "ftp://ftp.datasus.gov.br/dissemin/publicos/SIM/CID10/TABELAS/"
TERRITORIAL = "ftp://ftp.datasus.gov.br/territorio/tabelas/2026/06-base_territorial_jun26.zip"
PROTOCOLOS = (
    "https://www.gov.br/saude/pt-br/centrais-de-conteudo/publicacoes/svsa/"
    "doencas-cronicas-nao-transmissiveis-dcnt/protocolos-de-codificacoes-especiais-em-mortalidade.pdf"
)
BOLETIM_28 = "https://svs.aids.gov.br/download/SIM/70_VOL_28_JANEIRO_DEZEMBRO_2010_N_UNICO.pdf"
CID10_FROM_DOCUMENTS = (
    (
        "O987",
        "Doença causada pelo vírus da imunodeficiência humana [HIV] complicando a gravidez, "
        "o parto e o puerpério",
        PROTOCOLOS,
    ),
    ("L890", "Úlcera de decúbito e área de pressão, estadio I", BOLETIM_28),
    ("L899", "Úlcera de decúbito e área de pressão, não especificada", BOLETIM_28),
    ("N181", "Doença renal crônica, estadio 1", BOLETIM_28),
    ("O142", "Síndrome HELLP", BOLETIM_28),
    (
        "O969",
        "Morte materna que ocorre depois de 42 dias, mas antes de um ano, devida a causa "
        "obstétrica não especificada",
        BOLETIM_28,
    ),
    ("O970", "Morte materna por seqüelas de causa obstétrica direta", BOLETIM_28),
    ("R263", "Imobilidade", BOLETIM_28),
    ("R572", "Choque séptico", BOLETIM_28),
    (
        "R650",
        "Síndrome de resposta inflamatória sistêmica de origem infecciosa sem "
        "insuficiência orgânica",
        BOLETIM_28,
    ),
    (
        "R651",
        "Síndrome de resposta inflamatória sistêmica de origem infecciosa com "
        "insuficiência orgânica",
        BOLETIM_28,
    ),
    (
        "R652",
        "Síndrome de resposta inflamatória sistêmica de origem não infecciosa sem "
        "insuficiência orgânica",
        BOLETIM_28,
    ),
    (
        "R653",
        "Síndrome de resposta inflamatória sistêmica de origem não infecciosa com "
        "insuficiência orgânica",
        BOLETIM_28,
    ),
    ("R659", "Síndrome de resposta inflamatória sistêmica, não especificada", BOLETIM_28),
)
"""CID-10 codes the SIM writes that neither CID10.DBF (2020) nor tb_cid.txt has, with the
description of a registered document and its URL, read by a person, not parsed: the build
does not download the documents (issue #151). O987: the Protocolos de codificações
especiais em mortalidade of the Ministry of Health, 1st revised edition, 2026
(``PROTOCOLOS``), Quadro 7 of the CID-10 2019 updates (p. 33 of the PDF) and Annex A
(p. 104). The others: the Boletim of the CBCD, vol. 28, 2010 (``BOLETIM_28``), which lists
the CID-10 update in force from January 2009 and 2010, titles as printed: L890, L899 and
N181 on p. 9, O142, O969, O970, R263 and R572 on p. 10, R650 to R659 on p. 11. Only the
codes of that update that the SIM files hold enter
(``evidence/2026-12-09-cid10-codigos-de-2010/``)."""
NEW_MUNICIPALITIES = ("150475", "220672", "421265", "422000", "431454", "500627")
"""Municipalities that CADMUN.DBF (2011) lacks and that a file read of the SIH, SIM or SINASC
codes: a code enters when one of those systems writes it (#180). tb_municip.dbf has 74 codes
that CADMUN lacks, 7 of them ATIVO: these six and 510183 Boa Esperança do Norte (MT). No file
read of the SIH, SIM or SINASC writes 510183: not ``br_municgestor.cnv`` nor three months of
the RD of MT (``evidence/2026-11-29-tb-municip-fora-do-cadmun/``), nor DOMT2024 nor DNMT2024
(``evidence/2026-12-16-sim-sinasc-mt-2024-510183/``). The SI-PNI coverage file does write it,
from 2023 on (``evidence/2026-12-19-sipni-cobertura-residencia.md``), and is outside the rule.
It enters by the same rule when a published file of one of the three systems writes it."""
# The DBF headers do not state these reliably (CID10 declares none); read from the text.
ENCODING = {
    "TABUF.DBF": "ascii",
    "CADMUN.DBF": "cp850",
    "CID10.DBF": "cp1252",
    "CIDCAP10.DBF": "ascii",
    "TABOCUP.DBF": "cp850",
    "TABPAIS.DBF": "ascii",
}


def fetch(url: str) -> tuple[bytes, dict[str, str]]:
    """The bytes of one registered file, after checking them against the registry."""
    entry = next(s for s in sources_registry()["sources"] if s["url"] == url)
    parsed = urlparse(url)
    raw = bytearray()
    with ftplib.FTP(parsed.hostname or "", timeout=120) as ftp:
        ftp.login()
        ftp.retrbinary(f"RETR {parsed.path}", raw.extend)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != entry["sha256"]:
        raise SystemExit(f"{url}: SHA-256 {digest} differs from the registry's {entry['sha256']}")
    return bytes(raw), {"url": url, "sha256": digest}


def download(name: str, into: Path) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Records of one TABELAS file, after checking its bytes against the registry."""
    raw, source = fetch(TABELAS + name)
    path = into / name
    path.write_bytes(raw)
    return [dict(r) for r in DBF(path, encoding=ENCODING[name])], source


def territorial_municipalities(into: Path) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Records of tb_municip.dbf of the territorial base."""
    raw, source = fetch(TERRITORIAL)
    path = into / "tb_municip.dbf"
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        path.write_bytes(zf.read("tb_municip.dbf"))
    return [dict(r) for r in DBF(path, encoding="cp1252")], source


def new_municipalities(territorial: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The tb_municip records of ``NEW_MUNICIPALITIES``; the build stops if one is missing."""
    rows = [r for r in territorial if r["CO_MUNICIP"] in NEW_MUNICIPALITIES]
    if sorted(r["CO_MUNICIP"] for r in rows) != sorted(NEW_MUNICIPALITIES):
        raise SystemExit(f"tb_municip.dbf lacks some of {NEW_MUNICIPALITIES}")
    return rows


def parse_tb_cid(layout: list[str], lines: list[str]) -> dict[str, str]:
    """code -> description of each line of tb_cid.txt, read with its layout file
    (CO_CID in columns 1-4, NO_CID in 5-104)."""
    if layout[1:3] != ["CO_CID,4,1,4,VARCHAR2", "NO_CID,100,5,104,VARCHAR2"]:
        raise SystemExit(f"tb_cid_layout.txt changed: {layout[:3]}")
    return {line[:4].strip(): line[4:104].strip() for line in lines}


def sigtap_cid10(layout: list[str], lines: list[str], have: set[str]) -> list[tuple[str, str]]:
    """(code, description) of every tb_cid code that ``have`` (CID10.DBF) lacks."""
    codes = parse_tb_cid(layout, lines)
    return [(c, d) for c, d in codes.items() if c not in have]


def documented_cid10(have: set[str]) -> list[tuple[str, str]]:
    """``CID10_FROM_DOCUMENTS``; the build stops if ``have`` (CID10.DBF and tb_cid.txt)
    already lists one of its codes, whose text is then the table's."""
    for code, _, _ in CID10_FROM_DOCUMENTS:
        if code in have:
            raise SystemExit(f"{code} is already in CID10.DBF or tb_cid.txt")
    return [(code, description) for code, description, _ in CID10_FROM_DOCUMENTS]


def registered(url: str) -> dict[str, str]:
    """The source the manifest names for a registered document the build does not read."""
    entry = next(s for s in sources_registry()["sources"] if s["url"] == url)
    return {"url": url, "sha256": entry["sha256"]}


def sigtap_tb_cid() -> tuple[list[str], list[str], dict[str, str]]:
    """The layout and the lines of tb_cid.txt, members of the registered SIGTAP zip kept
    in sources/sigtap/, and the source the manifest names for them."""
    layout, _ = _member(SIGTAP_MEMBERS, "tb_cid_layout.txt")
    lines, source = _member(SIGTAP_MEMBERS, "tb_cid.txt")
    return layout.decode("latin-1").splitlines(), lines.decode("latin-1").splitlines(), source


def aux_uf(rows: list[dict[str, Any]]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "codigo_ibge": [r["CODIGO"] for r in rows],
            "sigla": [r["SIGLA_UF"] for r in rows],
            "nome": [r["DESCRICAO"] for r in rows],
        }
    )


def _year(value: str) -> int | None:
    return int(value) if value.strip() else None


def _decimal(value: str) -> float | None:
    """A tb_municip number: comma as decimal separator, empty when unknown."""
    return float(value.replace(",", ".")) if value.strip() else None


def _situacao() -> tuple[str, ...]:
    """The ``situacao`` values aux_municipios.yaml accepts (CADMUN's ATIVO, EXTIN, IGNOR and
    TRANS). tb_municip.dbf also writes REG ADM and IGNR
    (evidence/2026-10-31-tb-municip-co-status/); the build takes none outside the enum."""
    doc = yaml.safe_load(
        (files("omnisus.data") / "dicionarios" / "aux_municipios.yaml").read_text("utf-8")
    )
    (field,) = [f for f in doc["schema"]["fields"] if f["name"] == "situacao"]
    return tuple(field["constraints"]["enum"])


def _from_territorial(r: dict[str, Any]) -> dict[str, Any]:
    """A tb_municip record in CADMUN's columns. The base codes health regions in another
    scheme than CADMUN's RSAUDCOD and MSAUDCOD, so those stay empty."""
    if r["CO_STATUS"] not in _situacao():
        raise SystemExit(
            f"tb_municip {r['CO_MUNICIP']}: CO_STATUS {r['CO_STATUS']!r} is not in the "
            f"situacao enum of aux_municipios.yaml {_situacao()}"
        )
    altitude = _decimal(r["NU_ALTITUD"])
    if altitude is not None and not altitude.is_integer():
        raise SystemExit(
            f"tb_municip {r['CO_MUNICIP']}: NU_ALTITUD {r['NU_ALTITUD']!r} is not whole; "
            "the column is an integer"
        )
    return {
        "MUNCODDV": r["CO_MUNICDV"],
        "MUNCOD": r["CO_MUNICIP"],
        "MUNNOME": r["DS_NOME"],
        "UFCOD": r["CO_UF"],
        "SITUACAO": r["CO_STATUS"],
        "ANOINST": r["DT_INSTAL"],
        "ANOEXT": r["DT_EXTIN"],
        "SUCESSOR": r["CO_SUCESS"],
        "LATITUDE": _decimal(r["NU_LATITUD"]),
        "LONGITUDE": _decimal(r["NU_LONGIT"]),
        "ALTITUDE": None if altitude is None else int(altitude),
        "AREA": _decimal(r["NU_AREA"]),
        "RSAUDCOD": None,
        "MSAUDCOD": None,
    }


def aux_municipios(rows: list[dict[str, Any]], territorial: list[dict[str, Any]]) -> pl.DataFrame:
    if clash := {r["CO_MUNICIP"] for r in territorial} & {r["MUNCOD"] for r in rows}:
        raise SystemExit(f"CADMUN already has {sorted(clash)}")
    rows = rows + [_from_territorial(r) for r in territorial]

    def coordinate(r: dict[str, Any], key: str) -> float | None:
        # CADMUN writes 0/0 where it has no position; 0°, 0° is in the Atlantic.
        return None if r["LATITUDE"] == 0 and r["LONGITUDE"] == 0 else r[key]

    return pl.DataFrame(
        {
            "codigo_ibge": [r["MUNCODDV"] for r in rows],
            "codigo_6": [r["MUNCOD"] for r in rows],
            "nome": [r["MUNNOME"] for r in rows],
            "uf_codigo": [r["UFCOD"] for r in rows],
            "situacao": [r["SITUACAO"] for r in rows],
            "ano_instalacao": [_year(r["ANOINST"]) for r in rows],
            "ano_extincao": [_year(r["ANOEXT"]) for r in rows],
            "sucessor": [r["SUCESSOR"] or None for r in rows],
            "latitude": [coordinate(r, "LATITUDE") for r in rows],
            "longitude": [coordinate(r, "LONGITUDE") for r in rows],
            "altitude": [r["ALTITUDE"] for r in rows],
            "area": [r["AREA"] for r in rows],
            "regiao_saude": [r["RSAUDCOD"] for r in rows],
            "macrorregiao_saude": [r["MSAUDCOD"] for r in rows],
        },
        schema_overrides={"ano_instalacao": pl.Int32, "ano_extincao": pl.Int32},
    )


def _member(members: Path, path: str) -> tuple[bytes, dict[str, str]]:
    """A member kept beside ``members`` (vinculos.json or membros.json) after checking it
    against the SHA-256 recorded there, with its manifest source."""
    raw = (members.parent / path).read_bytes()
    member = json.loads(members.read_text(encoding="utf-8"))["membros"][path]
    if hashlib.sha256(raw).hexdigest() != member["sha256"]:
        raise SystemExit(f"{path} differs from {members.name}")
    archive = next(s for s in sources_registry()["sources"] if s["id"] == member["fonte"])
    source = {
        "url": archive["url"],
        "sha256": archive["sha256"],
        "member": member["membro"],
        "member_sha256": member["sha256"],
    }
    return raw, source


def _in_range(code: str, first_last: str) -> bool:
    """Whether a CID-10 code's category lies in ``A00-B99``: its first three characters,
    compared as text, as CIDCAP10 and the TabWin CNV write their ranges."""
    first, last = first_last.split("-")
    return first <= code[:3] <= last


def cid10_blocks() -> tuple[list[tuple[str, str]], dict[str, str]]:
    """(range, description) of each line of CID10-grup_d.cnv, the CID-10 groups the SIM
    DEF binds to CAUSABAS (``xCausa(AGRUP*)``). The TabWin layout (TabWin.pdf p. 90):
    description in columns 10-59, codes from column 61; each description repeats the
    range first, as CID10.DESCR repeats the code."""
    raw, source = _member(CNV_MEMBERS, "sim/CID10-grup_d.cnv")
    header, *lines = [line for line in raw.decode("cp1252").splitlines() if line.strip()]
    blocks = []
    for line in lines:
        first_last, label = line[60:].strip(), line[9:59].strip()
        if not label.startswith(first_last + " "):
            raise SystemExit(f"CID10-grup_d.cnv: {line!r} does not repeat its range")
        blocks.append((first_last, label[len(first_last) :].strip()))
    if len(blocks) != int(header.split()[0]):
        raise SystemExit(
            f"CID10-grup_d.cnv declares {header.split()[0]} groups, has {len(blocks)}"
        )
    return blocks, source


def aux_cid10(
    rows: list[dict[str, Any]],
    chapters: list[dict[str, Any]],
    blocks: list[tuple[str, str]],
    added: list[tuple[str, str]],
) -> pl.DataFrame:
    def display(code: str) -> str:
        return code if len(code) == 3 else f"{code[:3]}.{code[3:]}"

    for r in rows:
        if not r["DESCR"].startswith(display(r["CID10"])):
            raise SystemExit(f"CID-10 {r['CID10']}: DESCR does not start with its code")
    # ``added`` (tb_cid.txt and CID10_FROM_DOCUMENTS) writes the description without the
    # code in front, unlike CID10.DESCR.
    rows = [
        {"CID10": r["CID10"], "DESCR": r["DESCR"][len(display(r["CID10"])) :].strip()}
        for r in rows
    ]
    rows += [{"CID10": c, "DESCR": d} for c, d in added]

    def chapter(code: str) -> int:
        found = [n for n, c in enumerate(chapters, start=1) if _in_range(code, c["CAUSAS"])]
        if len(found) != 1:
            raise SystemExit(f"CID-10 {code} falls in chapters {found}")
        return found[0]

    def block(code: str) -> tuple[str, str] | tuple[None, None]:
        """The code's group; none for a code no group covers (O93, a Brazilian extension)."""
        found = [b for b in blocks if _in_range(code, b[0])]
        if len(found) > 1:
            raise SystemExit(f"CID-10 {code} falls in groups {found}")
        return found[0] if found else (None, None)

    in_chapters: dict[str, set[int]] = {}
    for r in rows:
        first_last = block(r["CID10"])[0]
        if first_last is not None:
            in_chapters.setdefault(first_last, set()).add(chapter(r["CID10"]))
    if spanning := {b: c for b, c in in_chapters.items() if len(c) > 1}:
        raise SystemExit(f"CID-10 groups span chapters: {spanning}")

    return pl.DataFrame(
        {
            "codigo": [r["CID10"] for r in rows],
            "descricao": [r["DESCR"] for r in rows],
            "capitulo": [chapter(r["CID10"]) for r in rows],
            "capitulo_descricao": [chapters[chapter(r["CID10"]) - 1]["DESCRICAO"] for r in rows],
            "bloco": [block(r["CID10"])[0] for r in rows],
            "bloco_descricao": [block(r["CID10"])[1] for r in rows],
        },
        schema_overrides={"capitulo": pl.Int32},
    )


def aux_ocupacoes(
    tabocup: list[dict[str, Any]], cbo_dbf: list[dict[str, Any]]
) -> tuple[pl.DataFrame, dict[str, str]]:
    raw, source = _member(CNV_MEMBERS, "sim/CBO2002.CNV")
    cbo = {k: v for k, v in cnv_map(parse_cnv(raw.decode("cp1252"))).items() if k}
    for row in cbo_dbf:
        cbo.setdefault(row["CBO"], row["DS_CBO"])
    frame = pl.DataFrame(
        {
            "esquema": ["cbo2002"] * len(cbo) + ["tabocup"] * len(tabocup),
            "codigo": list(cbo) + [r["CODIGO"] for r in tabocup],
            "descricao": list(cbo.values()) + [r["DESCRICAO"] for r in tabocup],
        }
    )
    return frame, source


def _entry(name: str) -> zipfile.ZipInfo:
    """A fixed timestamp, so rebuilding from the same sources gives the same zip."""
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


Read = tuple[list[dict[str, Any]], dict[str, str]]
"""Records of one source and the source the manifest names."""


def assemble(
    read: dict[str, Read],
    territorial_read: Read,
    tb_cid: tuple[list[str], list[str], dict[str, str]],
    out_path: Path,
) -> None:
    """Write the zip to ``out_path`` from sources already read: ``read`` maps each TABELAS
    file and CBO.dbf to its records and source, ``territorial_read`` holds tb_municip.dbf and
    ``tb_cid`` the layout and lines of the SIGTAP tb_cid.txt."""
    territorial, territorial_source = new_municipalities(territorial_read[0]), territorial_read[1]
    layout, lines, sigtap_source = tb_cid
    cid10 = {r["CID10"] for r in read["CID10.DBF"][0]}
    sigtap = sigtap_cid10(layout, lines, cid10)
    documented = documented_cid10(cid10 | set(parse_tb_cid(layout, lines)))
    ocupacoes, cbo_source = aux_ocupacoes(read["TABOCUP.DBF"][0], read["CBO.dbf"][0])
    blocks, blocks_source = cid10_blocks()
    tables = {
        "aux_uf": (aux_uf(read["TABUF.DBF"][0]), ["TABUF.DBF"]),
        "aux_municipios": (aux_municipios(read["CADMUN.DBF"][0], territorial), ["CADMUN.DBF"]),
        "aux_cid10": (
            aux_cid10(read["CID10.DBF"][0], read["CIDCAP10.DBF"][0], blocks, sigtap + documented),
            ["CID10.DBF", "CIDCAP10.DBF"],
        ),
        "aux_ocupacoes": (ocupacoes, ["TABOCUP.DBF"]),
        "aux_paises": (
            pl.DataFrame(
                {
                    "codigo": [r["CODIGO"] for r in read["TABPAIS.DBF"][0]],
                    "descricao": [r["DESCRICAO"] for r in read["TABPAIS.DBF"][0]],
                }
            ),
            ["TABPAIS.DBF"],
        ),
    }
    manifest: dict[str, Any] = {}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for table, (frame, names) in tables.items():
            buf = io.BytesIO()
            frame.write_parquet(buf, compression="zstd")
            zf.writestr(_entry(f"{table}.parquet"), buf.getvalue())
            sources = [read[n][1] for n in names]
            if table == "aux_ocupacoes":
                sources.extend([cbo_source, read["CBO.dbf"][1]])
            if table == "aux_municipios":
                sources.append(territorial_source)
            if table == "aux_cid10":
                sources.extend([blocks_source, sigtap_source])
                documents = dict.fromkeys(url for _, _, url in CID10_FROM_DOCUMENTS)
                sources.extend(registered(url) for url in documents)
            manifest[table] = {"rows": frame.height, "sources": sources}
            print(f"  {table}: {frame.height} rows")
        zf.writestr(
            _entry("manifest.json"), json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        )
    print(f"wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        into = Path(tmp)
        read = {name: download(name, into) for name in ENCODING}
        cbo_raw, cbo_source = _member(CNV_MEMBERS, CBO_MEMBER)
        cbo_path = into / "CBO.dbf"
        cbo_path.write_bytes(cbo_raw)
        read["CBO.dbf"] = ([dict(r) for r in DBF(cbo_path, encoding="cp1252")], cbo_source)
        territorial = territorial_municipalities(into)
    assemble(read, territorial, sigtap_tb_cid(), OUT_PATH)


if __name__ == "__main__":
    main()
