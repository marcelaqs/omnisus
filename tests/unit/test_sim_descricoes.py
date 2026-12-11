"""Every `sim_obitos` field says what the official layout documents say about it (#184).

Four documents of `sources/registry.json` were read page by page: the Estrutura do SIM of
07/2025 (`sim-b4195ac8e0f8`) and of 12/2019 (`sim-b014389eca62`), the structure of the 2006
file (`sim-anterior-13cabba0b9a1`) and the dictionary of the DOM table
(`sim-dom-fb396a277981`). A field with no description before #184 takes the text of the
07/2025 edition with a `/field/description` claim that cites the page; six fields that
edition leaves blank or out take the text of the document that describes them. The reading
was made by an agent; a person then checked every description against the cited page, so
the claims are `verified_in_source` with the reviewer's name (REVIEWED). A field none of the
four describes keeps `description: null` with a `not_found` claim, which needs the same
evidence as a description (AGENTS.md rule 1).
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

import omnisus as sus
from omnisus.metadata import sources_registry
from omnisus.sources.datasus_ftp.datasets import REGISTRY
from omnisus.sources.datasus_ftp.library_columns import library_columns
from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from tests.unit.test_sim_colunas_nao_declaradas import GAINED

ESTRUTURA_2025 = "sim-b4195ac8e0f8"
ESTRUTURA_2019 = "sim-b014389eca62"
ESTRUTURA_2025_OPEN_DATA = "sim-2177e17cf20b"
ESTRUTURA_2006 = "sim-anterior-13cabba0b9a1"
DICIONARIO_DOM = "sim-dom-fb396a277981"
EVERY_PAGE = list(range(1, 10))
CAUSAMAT = Path(__file__).parents[2] / "evidence" / "2026-12-10-sim-causamat" / "registros.csv"
NATURAL = Path(__file__).parents[2] / "evidence" / "2026-12-10-sim-natural"

# Field -> the page of the Estrutura do SIM 2025 whose "Descrição" column describes it.
DESCRIBED = {
    **dict.fromkeys(["tipobito", "dtobito", "horaobito", "natural", "codmunnatu", "dtnasc"], 1),
    **dict.fromkeys(["idade", "sexo", "racacor", "estciv", "esc2010", "seriescfal"], 2),
    **dict.fromkeys(
        [
            "codmunres",
            "lococor",
            "codmunocor",
            "idademae",
            "escmae2010",
            "seriescmae",
            "ocupmae",
            "qtdfilvivo",
            "qtdfilmort",
        ],
        3,
    ),
    **dict.fromkeys(
        [
            "semagestac",
            "gravidez",
            "parto",
            "obitoparto",
            "peso",
            "tpmorteoco",
            "assistmed",
            "necropsia",
        ],
        4,
    ),
    **dict.fromkeys(
        [
            "linhaii",
            "causabas",
            "atestante",
            "comunsvoim",
            "dtatestado",
            "circobito",
            "acidtrab",
            "fonte",
            "esc",
        ],
        5,
    ),
    **dict.fromkeys(
        [
            "escmae",
            "obitograv",
            "obitopuerp",
            "exame",
            "cirurgia",
            "causabas_o",
            "numerolote",
            "dtinvestig",
            "dtcadastro",
            "stcodifica",
            "codificado",
            "versaosist",
            "versaoscb",
            "fonteinv",
            "dtrecebim",
            "atestado",
            "dtrecoriga",
            "opor_do",
            "causamat",
        ],
        6,
    ),
    **dict.fromkeys(
        [
            "escmaeagr1",
            "escfalagr1",
            "stdoepidem",
            "stdonova",
            "difdata",
            "nudiasobco",
            "dtcadinv",
            "dtconinv",
        ],
        7,
    ),
    **dict.fromkeys(
        [
            "fontes",
            "tpresginfo",
            "tpnivelinv",
            "dtcadinf",
            "morteparto",
            "dtconcaso",
            "altcausa",
            "tppos",
        ],
        8,
    ),
    **dict.fromkeys(["gestacao", "cb_alt"], 9),
}

# Blank in the 07/2025 edition (origem, tpobitocor) or absent from it -> the document and
# the page that describe the field.
DESCRIBED_ELSEWHERE = {
    "origem": (ESTRUTURA_2019, 6),
    "tpobitocor": (ESTRUTURA_2019, 8),
    "cb_pre": (ESTRUTURA_2019, 9),
    "numerodo": (ESTRUTURA_2006, 1),
    "ufinform": (ESTRUTURA_2006, 4),
    "nudiasobin": (DICIONARIO_DOM, 2),
}

# Reviewed by a person against the cited page (#184, blocks 1 to 3): the claim becomes
# verified_in_source with the reviewer's name. Some texts were completed in the review
# with what another column or field of the same document says (REWORDED); the locator
# says which.
REVIEWED = [
    "numerodo", "origem", "tipobito", "dtobito", "horaobito", "natural", "codmunnatu",
    "dtnasc", "idade", "sexo", "racacor", "estciv", "esc", "esc2010", "seriescfal",
    "escfalagr1", "codmunres", "lococor", "codmunocor", "idademae", "escmae2010",
    "seriescmae", "escmae", "escmaeagr1", "ocupmae", "qtdfilvivo", "qtdfilmort",
    "semagestac", "gestacao",
    # block 2
    "gravidez", "parto", "obitoparto", "peso", "tpmorteoco", "obitograv", "obitopuerp",
    "assistmed", "exame", "cirurgia", "necropsia", "linhaii", "causabas", "atestante",
    "comunsvoim", "dtatestado", "circobito", "acidtrab", "fonte",
    # block 3
    "tpobitocor", "tppos", "dtinvestig", "causabas_o", "fonteinv", "dtcadinv", "dtconinv",
    "fontes", "tpresginfo", "tpnivelinv", "dtcadinf", "morteparto", "dtconcaso", "altcausa",
    "causamat", "numerolote", "dtcadastro", "stcodifica", "codificado", "versaosist",
    "versaoscb", "dtrecebim", "atestado", "dtrecoriga", "opor_do", "ufinform", "cb_pre",
    "stdoepidem", "stdonova", "difdata", "nudiasobco", "nudiasobin", "cb_alt",
]  # fmt: skip
REVIEWER = "marcelaqs"
REWORDED = {
    "qtdfilvivo": "Número de filhos tidos nascidos vivos.",
    "qtdfilmort": "Número de filhos tidos mortos (perdas fetais e abortos). Não incluir a "
    "criança cujo óbito se notifica na respectiva DO.",
    "gestacao": "Faixas de semanas de gestação (formulário antigo).",
    "fonte": "Fonte de informação utilizada para o preenchimento dos campos 48 e 49 da DO: "
    "tipo de morte não natural (CIRCOBITO) e acidente de trabalho (ACIDTRAB).",
    "causabas": "Causa básica da DO, após a resseleção. A causa básica informada antes da "
    "resseleção está em CAUSABAS_O.",
    "tpmorteoco": "Situação gestacional ou pós-gestacional em que ocorreu o óbito. Deve ser "
    "preenchido no óbito de mulher em idade fértil.",
    "stcodifica": "Status de instalação: se a instalação é codificadora (S) ou não (N).",
    "tpobitocor": "Momento da ocorrência do óbito, registrado na ficha de investigação de "
    "óbito materno.",
}

# In no row of the four documents.
NOT_LISTED = ["contador", "estabdescr", "fontesinf", "nudiasinf"]

# Described before #184 in the maintainers' words, with no claim. Each says something the
# documents do not (the CBO eras, the `aux_cnes` lookup, the `*J189*A419` form), so it stays.
AUTHORED_BEFORE = ["ocup", "codestab", "linhaa", "linhab", "linhac", "linhad"]

# Published in some years and declared from 2026-12-10, with the SVS Dicionário de dados da
# tabela DO and the CGIAE Estrutura: tests/unit/test_sim_colunas_nao_declaradas.py.
DECLARED_FROM_THE_HEADERS = GAINED["sim_obitos"]

# Columns the import adds; the document is about the DBF.
ADDED_BY_THE_IMPORT = [c.name for c in library_columns(REGISTRY["sim_obitos"])]


def _columns() -> dict[str, dict]:
    return {c["field"]["name"]: c for c in sus.describe_dataset("sim_obitos")["fields"]}


def _description_claim(column: dict) -> dict:
    (claim,) = [c for c in column["claims"] if c["target"] == "/field/description"]
    return claim


def test_every_field_is_in_exactly_one_group() -> None:
    groups = [
        *DESCRIBED,
        *DESCRIBED_ELSEWHERE,
        "tp_altera",
        *NOT_LISTED,
        *AUTHORED_BEFORE,
        *DECLARED_FROM_THE_HEADERS,
        *ADDED_BY_THE_IMPORT,
    ]
    assert sorted(groups) == sorted(_columns())


@pytest.mark.parametrize(
    ("name", "source", "page"),
    [
        *((name, ESTRUTURA_2025, page) for name, page in sorted(DESCRIBED.items())),
        *((name, *where) for name, where in sorted(DESCRIBED_ELSEWHERE.items())),
    ],
)
def test_a_described_field_cites_the_page_and_says_who_reviewed_it(name, source, page) -> None:
    column = _columns()[name]
    claim = _description_claim(column)
    assert column["field"]["description"]
    if name in REVIEWED:
        assert (claim["status"], claim["reviewer"]) == ("verified_in_source", REVIEWER)
        assert claim["checked_at"] == "2026-12-03" and REVIEWER in claim["note"]
    else:
        assert (claim["status"], claim["reviewer"]) == ("unreviewed", None)
    assert [(e["source_id"], e["pages"]) for e in claim["evidence"]] == [(source, [page])]


@pytest.mark.parametrize(("name", "text"), sorted(REWORDED.items()))
def test_a_reworded_description_says_where_the_added_words_come_from(name, text) -> None:
    claim = _description_claim(_columns()[name])
    assert _columns()[name]["field"]["description"] == text
    assert claim["evidence"][0]["locator"] != f"{name.upper()}, coluna Descrição"


def test_causamat_keeps_the_document_text_with_an_issue() -> None:
    """The documents describe CAUSAMAT as the external cause associated with a maternal
    cause; the DOM tabulation name ("Matern Assoc C Ext") and CAUSAMAT1.cnv, which lists
    only maternal codes, say the reverse."""
    issue = _open_issue("causamat", "causamat-descricao-diverge-do-cnv")["description"]
    assert "Matern Assoc C Ext" in issue and "CAUSAMAT1.cnv" in issue
    assert "evidence/2026-12-10-sim-causamat/" in issue


def test_causamat_holds_the_o93_marker_of_an_external_cause() -> None:
    """Real data (evidence/2026-12-10-sim-causamat/registros.csv, read from DOMAT 1996-2024,
    DOBR 2010, 2014, 2019 and 2023 and DOEXT21): every value of CAUSAMAT is an O93 code. In
    the DOBR and DOEXT files the underlying cause is always an external cause (V01-Y98)
    and, but for three records, the O93 code is the one the Protocolos of 2013 (PDF p. 15)
    give its group."""
    with CAUSAMAT.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 109
    assert all(r["causamat"].startswith("O93") for r in rows)
    outside = [r for r in rows if not r["arquivo"].startswith("DOMAT")]
    assert len(outside) == 106
    assert all("V01" <= r["causabas"][:3] <= "Y98" for r in outside)
    assert sum(r["igual"] == "True" for r in outside) == 103


def test_the_maternal_subset_has_no_external_underlying_cause() -> None:
    """Real data (evidence/2026-12-10-sim-causamat/arquivos.csv): no DOMAT of 1996 to 2024
    has an external underlying cause, so the maternal deaths associated with an external
    cause, whose underlying cause stays the external one, are only in DO and DOEXT."""
    with (CAUSAMAT.parent / "arquivos.csv").open(encoding="utf-8") as f:
        files = {r["arquivo"]: r for r in csv.DictReader(f)}
    domat = [r for name, r in files.items() if name.startswith("DOMAT")]
    assert len(domat) == 29
    assert all(r["causabas_externa"] == "0" for r in domat)
    assert files["DOEXT21.dbc"]["com_causamat"] == "29"


def test_every_described_field_was_reviewed() -> None:
    """#184 is closed for descriptions: no `/field/description` claim is left unreviewed."""
    assert sorted(REVIEWED) == sorted([*DESCRIBED, *DESCRIBED_ELSEWHERE])


def test_natural_keeps_the_document_text_with_an_issue() -> None:
    """The document describes NATURAL as municipality and state of birth, and declares it
    3 numeric characters; the municipality is in CODMUNNATU."""
    issue = _open_issue("natural", "natural-descricao-diverge-do-tamanho")["description"]
    assert "3" in issue and "CODMUNNATU" in issue
    assert "NAT1213.CNV" in issue and "evidence/2026-12-10-sim-natural/" in issue


def test_natural_is_8_and_the_state_code_or_a_country() -> None:
    """Real data (evidence/2026-12-10-sim-natural/, DOMAT 1996-2024 and DOBR 2010, 2014,
    2019 and 2023): every filled NATURAL is a code NAT1213.CNV lists by itself (800, a
    state 811-853 or a country) but 000, 001 and 999; and where CODMUNNATU is filled, a
    state code ends with the two digits that start CODMUNNATU in all but 1,136 of
    3,746,216 records."""
    with (NATURAL / "outros.csv").open(encoding="utf-8") as f:
        assert {r["natural"] for r in csv.DictReader(f)} == {"000", "001", "999"}
    with (NATURAL / "uf.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    filled = sum(int(r["com_codmunnatu"]) for r in rows)
    same = sum(int(r["mesma_uf"]) for r in rows)
    assert (filled, filled - same) == (3_746_216, 1_136)


@pytest.mark.parametrize(
    ("name", "pages_2025"),
    # tp_altera: page 9 of the 07/2025 edition lists its codes and does not say what it is.
    [("tp_altera", [9]), *((name, EVERY_PAGE) for name in NOT_LISTED)],
)
def test_a_field_no_document_describes_is_not_found(name, pages_2025) -> None:
    column = _columns()[name]
    claim = _description_claim(column)
    assert column["field"]["description"] is None
    assert (claim["status"], claim["reviewer"]) == ("not_found", None)
    assert [(e["source_id"], e["pages"]) for e in claim["evidence"]] == [
        (ESTRUTURA_2025, pages_2025),
        (ESTRUTURA_2019, EVERY_PAGE),
        (ESTRUTURA_2006, list(range(1, 8))),
        (DICIONARIO_DOM, list(range(1, 9))),
    ]


def _open_issue(name: str, issue: str) -> dict:
    (found,) = [i for i in _columns()[name]["issues"] if i["id"] == issue]
    assert found["status"] == "open"
    return found


@pytest.mark.parametrize("fixture", ["sim_rr_2022_mini", "sim_rr_2023_mini"])
def test_horaobito_is_four_digits_where_the_document_says_five_characters(
    dbc_fixture, fixture
) -> None:
    """Real data: DORR2022 and DORR2023 write HHMM, the document says `00:00` in 5 characters."""
    frame = dbc_bytes_to_lazyframe(
        dbc_fixture(fixture).read_bytes(), dataset="sim_obitos"
    ).collect()
    values = {v for v in frame["horaobito"].to_list() if v}
    assert values and all(len(v) == 4 and v.isdigit() for v in values)
    assert "HHMM" in _open_issue("horaobito", "horaobito-formato-diverge-do-pdf")["description"]


def test_nudiasobco_label_says_what_the_documents_say() -> None:
    """Three documents describe NUDIASOBCO as days to the conclusion of the investigation."""
    column = _columns()["nudiasobco"]
    assert column["field"]["label"] == "Dias óbito-conclusão da investigação"
    assert "conclusão da investigação" in column["field"]["description"]
    assert not column["issues"]


SIM_FIXTURES = [
    "sim_rr_2022_mini",
    "sim_rr_2023_mini",
    "sim_doext_br_2023_excerpt",
    "sim_doinf_br_2023_excerpt",
    "sim_domat_br_2023_mini",
]


def _values(dbc_fixture, fixture: str, name: str) -> set[str]:
    frame = dbc_bytes_to_lazyframe(
        dbc_fixture(fixture).read_bytes(), dataset="sim_obitos"
    ).collect()
    return {v for v in frame[name].to_list() if v}


@pytest.mark.parametrize("fixture", SIM_FIXTURES)
def test_tppos_is_s_or_n_where_the_document_says_1_or_2(dbc_fixture, fixture) -> None:
    """Real data: the files write the keys of INVESTIG.CNV, not the codes of the document."""
    assert _values(dbc_fixture, fixture, "tppos") == {"S", "N"}
    codes = {c["value"] for c in _columns()["tppos"]["field"]["codes"]}
    assert {"S", "N"} <= codes and not {"1", "2"} & codes
    (issue,) = [
        i for i in _columns()["tppos"]["issues"] if i["id"] == "tppos-codigos-divergem-do-pdf"
    ]
    assert "INVESTIG.CNV" in issue["description"]


@pytest.mark.parametrize("fixture", SIM_FIXTURES)
def test_codestab_is_seven_digits_where_the_document_says_eight(dbc_fixture, fixture) -> None:
    """Real data: every CODESTAB that is filled has 7 digits; the document declares 8."""
    values = _values(dbc_fixture, fixture, "codestab")
    assert values and all(len(v) == 7 and v.isdigit() for v in values)
    issue = _open_issue("codestab", "codestab-tamanho-diverge-do-pdf")["description"]
    assert "8 caracteres" in issue and "C(07)" in issue


def test_origem_codes_cite_the_edition_that_writes_them_as_the_map_does() -> None:
    """The 12/2019 edition writes 1, 2, 3 and 9; those of 06/2025 and 07/2025 write 01, 02, 03."""
    (claim,) = [c for c in _columns()["origem"]["claims"] if c["target"] == "/field/codes"]
    assert [(e["source_id"], e["pages"]) for e in claim["evidence"]] == [
        (ESTRUTURA_2019, [6]),
        (ESTRUTURA_2025, [5]),
        (ESTRUTURA_2025_OPEN_DATA, [6]),
    ]
    assert (claim["status"], claim["reviewer"]) == ("verified_in_source", "marcelaqs")
    editions = {s["id"]: s["edition"] for s in sources_registry()["sources"]}
    assert all(editions[e["source_id"]] in claim["note"] for e in claim["evidence"])


def test_the_open_data_edition_is_registered_with_the_month_it_declares() -> None:
    """Every page of Dicionario_SIM_2025.pdf says "Arquivo atualizado em 06/2025"."""
    (source,) = [s for s in sources_registry()["sources"] if s["id"] == ESTRUTURA_2025_OPEN_DATA]
    assert source["edition"] == "06/2025"


def test_the_2006_structure_is_registered_with_both_layouts() -> None:
    """Estrutura_SIM_Anterior.pdf holds the 2006 layout (p. 1-4) and the one up to 2005 (p. 5-7)."""
    (source,) = [s for s in sources_registry()["sources"] if s["id"] == ESTRUTURA_2006]
    assert "2005" in source["title"] and "2006" in source["title"]
    assert source["edition"] == "2006 e até 2005"


# Keys of tabdo/VERSAO.CNV (SHA-256 8106841f1f362fc7b3eab040d29b4acad55ab6b0be9d581e0202e072f950f097),
# a member of OBITOS_CID10_TAB.zip (sim-tab-bb1c9f02668e) that Obito_1996_CID10.def binds
# to VERSAOSIST. Not packaged: the dictionary does not use it (D4 of #309).
VERSAO_CNV = {
    "1.8.02", "1.8.03", "1.8.04", "1.8.04a", "1.8.05", "1.8.06", "1.8.07", "1.8.08",
    "1.8.09", "1.8.10", "1.8.11", "1.8.12", "1.9.00", "2.0.00", "2.0.01", "2.2.00",
    "2.2.01", "2.2.02", "2.2.03", "2.2.04", "2.2.05", "2.2.06", "2.2.07", "2.2.08",
    "2.2.09", "3.0.00", "3.2.00", "3.2.01",
}  # fmt: skip


@pytest.mark.parametrize("fixture", SIM_FIXTURES)
def test_versaosist_has_no_map_because_versao_cnv_stops_at_3_2_01(dbc_fixture, fixture) -> None:
    """D4 of #309: the versions the files write are not keys of the CNV the DEF binds."""
    values = _values(dbc_fixture, fixture, "versaosist")
    assert "3.2.30" in values and not {"3.2.30", "3.2.50", "3.2.02"} & VERSAO_CNV
    assert not _columns()["versaosist"]["field"]["codes"]
    text = _open_issue("versaosist", "versao-cnv-nao-cobre-os-arquivos")["description"]
    assert "sim-tab-bb1c9f02668e" in text and "3.2.01" in text and "3.2.30" in text
