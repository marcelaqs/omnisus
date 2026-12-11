"""What 186 DO files of ten states hold in the fields a decision of #184 rests on.

`evidence/2026-11-18-sim-valores-do/` counts the values of every coded field of
`sim_obitos`, and the shape of a few others, in the files of AC, AP, DF, RR, SE and TO of
every year from 1996 to 2024 and of BA, PA, RS and SP of 2006, 2015 and 2023: 2,557,540
records, each file listed with its SHA-256. Most tests here pin the committed table: they
fail when the table is measured again and differs, or when a map or an issue stops agreeing
with it.
"""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

import pytest

import omnisus as sus
from omnisus.metadata import sources_registry

EVIDENCE = Path(__file__).resolve().parents[2] / "evidence/2026-11-18-sim-valores-do"
CITATION = "evidence/2026-11-18-sim-valores-do"

# Values the files hold and the map does not label, by field: {value: records}.
NOT_IN_THE_MAP = {
    "acidtrab": {"0": 20, "3": 135, "4": 2},
    "assistmed": {"0": 16},
    "atestante": {"0": 4},
    "circobito": {"0": 18},
    "cirurgia": {"0": 4},
    "esc": {"0": 3330, "8": 3836, "A": 4958},
    "escmae": {"0": 364, "8": 1125, "A": 1007},
    "exame": {"0": 4},
    "fonte": {"0": 18},
    "gestacao": {"0": 35, "7": 21, "8": 3214, "A": 2},
    "gravidez": {"0": 35},
    "necropsia": {"0": 4},
    "obitograv": {"0": 35},
    "obitopuerp": {"8": 108},
    "parto": {"0": 35},
    "tpmorteoco": {"6": 1},
    "versaoscb": {"4.880": 53},
}


def _counts(kind: str) -> dict[str, Counter[str]]:
    found: dict[str, Counter[str]] = {}
    with (EVIDENCE / "valores.csv").open(encoding="utf-8", newline="") as rows:
        for row in csv.DictReader(rows):
            if row["kind"] == kind:
                found.setdefault(row["field"], Counter())[row["value"]] += int(row["records"])
    return found


def _fields() -> dict[str, dict]:
    return {c["field"]["name"]: c for c in sus.describe_dataset("sim_obitos")["fields"]}


def _issue(name: str, issue: str) -> str:
    (found,) = [i for i in _fields()[name]["issues"] if i["id"] == issue]
    return found["description"]


def test_the_files_are_listed_with_their_hash() -> None:
    with (EVIDENCE / "arquivos.csv").open(encoding="utf-8", newline="") as rows:
        files = list(csv.DictReader(rows))
    assert len(files) == 186 and all(len(f["sha256"]) == 64 for f in files)
    assert sum(int(f["records"]) for f in files) == 2_557_540
    assert Counter(f["file"].upper()[2:4] for f in files) == {
        **dict.fromkeys(["AC", "AP", "DF", "RR", "SE", "TO"], 29),
        **dict.fromkeys(["BA", "PA", "RS", "SP"], 3),
    }


def test_every_value_outside_a_map_is_listed_here() -> None:
    """A value with no label stays as published (AGENTS.md invariant); this is the full list."""
    fields = _fields()
    outside = {}
    for name, counts in _counts("value").items():
        labelled = {c["value"] for c in fields[name]["field"]["codes"]}
        extra = {v: n for v, n in counts.items() if v.strip() and v not in labelled}
        if extra:
            outside[name] = extra
    assert outside == NOT_IN_THE_MAP


def _pt(records: int) -> str:
    return f"{records:,}".replace(",", ".")


@pytest.mark.parametrize("name", sorted(NOT_IN_THE_MAP))
def test_a_field_with_values_outside_its_map_has_an_issue_that_lists_them(name) -> None:
    """D11 of #309: no label is invented; the field says which values its files hold."""
    text = _issue(name, "valores-fora-do-mapa")
    assert CITATION in text
    for value, records in NOT_IN_THE_MAP[name].items():
        assert f"'{value}' ({_pt(records)} registro" in text


# The DO form of version 09/98-01, in use while the files write 8 and A, reproduced in the
# 2006 edition of "A Declaração de Óbito: documento necessário e importante" (pp. 38 and 39
# of the PDF): field -> (number on the form, the options it prints).
DO_9801 = "sim-manual-3ce919884f5f"
DO_1208 = "sim-manual-308b6fa78dc0"
MANUAL_DO_2011 = "sim-manual-74dd9dff7d89"
# The same form, as Anexo I of the FUNASA "Manual de Procedimentos do SIM" of August 2001,
# on a server of the Ministério da Saúde (p. 27 of the PDF).
PROCEDIMENTOS_2001 = "sim-manual-e0dadd257137"
FORM_9801 = {
    "esc": ("19", "1 a 5 e 9"),
    "escmae": ("34", "1 a 5 e 9"),
    "gestacao": ("37", "1 a 6 e 9"),
    "gravidez": ("38", "1, 2, 3 e 9"),
    "parto": ("39", "1, 2 e 9"),
    "obitograv": ("43", "1, 2 e 9"),
    "obitopuerp": ("44", "1, 2, 3 e 9"),
    "assistmed": ("45", "1, 2 e 9"),
    "exame": ("46", "1, 2 e 9"),
    "cirurgia": ("47", "1, 2 e 9"),
    "necropsia": ("48", "1, 2 e 9"),
    "atestante": ("52", "1 a 5"),
    "circobito": ("56", "1 a 4 e 9"),
    "acidtrab": ("57", "1, 2 e 9"),
    "fonte": ("58", "1 a 4 e 9"),
}


@pytest.mark.parametrize("name", sorted(FORM_9801))
def test_the_issue_says_the_do_form_of_the_era_has_no_such_option(name) -> None:
    """Human review of #315: the paper form never offered the values the files hold."""
    number, options = FORM_9801[name]
    text = _issue(name, "valores-fora-do-mapa")
    assert DO_9801 in text and f"campo {number} " in text and f"só {options}" in text


@pytest.mark.parametrize("name", ["esc", "escmae", "gestacao", "obitopuerp", "acidtrab"])
def test_the_issue_says_the_form_of_12_08_agrees(name) -> None:
    assert DO_1208 in _issue(name, "valores-fora-do-mapa")


@pytest.mark.parametrize("name", ["esc", "escmae"])
def test_the_0_of_the_old_schooling_field_points_at_the_new_form_as_a_hypothesis(name) -> None:
    text = _issue(name, "valores-fora-do-mapa")
    assert MANUAL_DO_2011 in text and "hipótese" in text


def test_the_three_do_documents_are_registered_with_their_origin() -> None:
    sources = {s["id"]: s for s in sources_registry()["sources"]}
    assert (sources[DO_9801]["bytes"], sources[DO_9801]["edition"]) == (
        1_825_155,
        "1ª edição, 2006",
    )
    assert "USP" in sources[DO_9801]["publisher"] and "09/98-01" in sources[DO_9801]["title"]
    # marcelaqs compared the PDF with a printed copy (catalogue card: ISBN 85-334-1170-7).
    assert "conferida com o exemplar impresso" in sources[DO_9801]["publisher"]
    assert "ISBN 85-334-1170-7" in sources[DO_9801]["publisher"]
    assert (sources[DO_1208]["bytes"], sources[DO_1208]["edition"]) == (
        1_191_348,
        "3ª edição, 2009",
    )
    assert "SES-DF" in sources[DO_1208]["publisher"] and "12/08" in sources[DO_1208]["title"]
    # marcelaqs compared the copy with her printed copy (ISBN 978-85-334-1614-7).
    assert "conferida com o exemplar impresso" in sources[DO_1208]["publisher"]
    assert "ISBN 978-85-334-1614-7" in sources[DO_1208]["publisher"]
    assert sources[MANUAL_DO_2011]["url"].startswith("https://svs.aids.gov.br/")
    assert all(sources[i]["category"] == "SIM" for i in (DO_9801, DO_1208, MANUAL_DO_2011))


@pytest.mark.parametrize("name", sorted(FORM_9801))
def test_the_form_of_9801_is_also_cited_from_the_ministry_server(name) -> None:
    """The FUNASA manual of 2001 prints the form 09/98-01 too, from svs.aids.gov.br."""
    text = _issue(name, "valores-fora-do-mapa")
    assert f"{DO_9801}, p. 38 e 39 do PDF; {PROCEDIMENTOS_2001}, p. 27 do PDF" in text


def test_the_funasa_manual_of_2001_is_registered() -> None:
    source = {s["id"]: s for s in sources_registry()["sources"]}[PROCEDIMENTOS_2001]
    assert source["url"] == (
        "https://svs.aids.gov.br/daent/cgiae/coesv/sistemas-informacao/sim/instrutivos/"
        "manual-de-procedimentos-do-sistema-de-informacoes-sobre-mortalidade.pdf"
    )
    assert source["bytes"] == 974_097 and source["sha256"].startswith("e0dadd257137")
    assert "09/98-01" in source["title"] and source["category"] == "SIM"


COPIES = Path(__file__).resolve().parents[2] / "evidence/2026-12-09-sim-copias-do/comparacoes.csv"


def test_copies_kept_since_2014_and_2017_agree_with_the_registered_documents() -> None:
    """marcelaqs's own copies of the DO documents, kept since 2014 and 2017 (#309).

    The 2011 manual of 2014 is the registered file byte for byte; the 2009 edition saved in
    2017 has the text of the SES-DF copy word for word; the 40-page export of 2009 she kept
    since 2014 differs in the presentation, which another official signs, and in the order
    pdftotext reads two filled-in examples; the form is the same.
    """
    sources = {s["id"]: s for s in sources_registry()["sources"]}
    with COPIES.open(encoding="utf-8") as handle:
        rows = {row["copy"]: row for row in csv.DictReader(handle)}
    registered = {sources[DO_1208]["sha256"], sources[MANUAL_DO_2011]["sha256"]}
    assert {row["reference_sha256"] for row in rows.values()} == registered
    manual = rows["Manual_Instr_Preench_DO_2011_jan.pdf (2014)"]
    assert manual["copy_sha256"] == manual["reference_sha256"]
    web = rows["Declaracao-de-Obito-WEB.pdf (2017)"]
    assert web["copy_sha256"] != web["reference_sha256"] and web["differing_words"] == "0"
    export = rows["MANUAL declaracao_de_obito_final.pdf (2014)"]
    assert export["copy_pages"] == "40" and 0 < int(export["differing_words"]) < 100


CID9_DOCS = "sim-cid9-docs-f12880f8aae5"
ESTRUTURA_DADOS_ABERTOS = "sim-estrutura-ed92a702800e"
ZERO_IN_DORR2002 = sorted(
    n for n, extra in NOT_IN_THE_MAP.items() if extra.get("0") and n not in {"esc", "escmae"}
)


@pytest.mark.parametrize("name", ZERO_IN_DORR2002)
def test_the_0_of_2002_points_at_the_ignorado_of_the_cid9_system_as_a_hypothesis(name) -> None:
    """MORT98.HLP, the help of the 1979-1998 files, gives "0 ou 9: Ignorado" for coded fields."""
    text = _issue(name, "valores-fora-do-mapa")
    assert CID9_DOCS in text and "0 ou 9: Ignorado" in text and "hipótese" in text


def test_the_0_of_1999_in_esc_points_at_instrucao_of_the_cid9_system() -> None:
    text = _issue("esc", "valores-fora-do-mapa")
    assert CID9_DOCS in text and "INSTRUCAO" in text


def test_the_7_and_8_of_gestacao_point_at_the_coding_of_1995() -> None:
    """SEMANGEST from 1995: 7 = 37 a 41 semanas, 8 = 42 semanas e mais (two documents agree)."""
    text = _issue("gestacao", "valores-fora-do-mapa")
    assert CID9_DOCS in text and f"{ESTRUTURA_DADOS_ABERTOS}, p. 5" in text
    assert "7 = 37 a 41 semanas" in text and "8 = 42 semanas e mais" in text and "hipótese" in text


def test_the_cid9_docs_and_the_open_data_structure_are_registered() -> None:
    sources = {s["id"]: s for s in sources_registry()["sources"]}
    docs, estrutura = sources[CID9_DOCS], sources[ESTRUTURA_DADOS_ABERTOS]
    assert docs["url"].endswith("/SIM/CID9/DOCS/Docs-Tabs-CID9.zip") and docs["bytes"] == 746_737
    assert "MORT98.HLP" in docs["title"]
    assert estrutura["url"].startswith("https://diaad.s3.") and estrutura["bytes"] == 577_864


def test_tppos_is_never_the_1_or_2_of_the_document() -> None:
    assert set(_counts("value")["tppos"]) == {"", "N", "S"}
    assert CITATION in _issue("tppos", "tppos-codigos-divergem-do-pdf")


@pytest.mark.parametrize("name", ["seriescfal", "seriescmae"])
def test_no_file_holds_the_0_or_9_of_seriefal_cnv(name) -> None:
    assert set(_counts("value")[name]) == {"", *"12345678"}
    assert CITATION in _issue(name, "seriefal-cnv-lista-0-e-9")


def test_horaobito_is_four_digits_and_never_the_form_of_the_document() -> None:
    shapes = _counts("shape")["horaobito"]
    filled = sum(n for shape, n in shapes.items() if shape)
    assert (shapes["9999"], filled - shapes["9999"], shapes["99:99"]) == (2_185_721, 1_324, 0)
    assert (shapes["AAAA"], shapes["99999"], shapes["999"] + shapes["99"]) == (872, 8, 344)
    assert CITATION in _issue("horaobito", "horaobito-formato-diverge-do-pdf")


def test_codestab_is_seven_digits_in_every_year() -> None:
    shapes = _counts("shape")["codestab"]
    assert {s for s in shapes if s} == {"9999999", "AAAAA"} and shapes["AAAAA"] == 1
    assert CITATION in _issue("codestab", "codestab-tamanho-diverge-do-pdf")


def test_origem_is_written_with_one_digit() -> None:
    """`1`, `2` and `3`, as the 12/2019 edition writes them; never `01`, and no `9`."""
    assert set(_counts("value")["origem"]) == {"", "1", "2", "3"}


def test_esc2010_holds_only_the_seven_codes_of_the_document() -> None:
    assert set(_counts("value")["esc2010"]) == {"", *"0123459"}
    assert set(_counts("value")["escmae2010"]) <= {"", *"0123459"}


@pytest.mark.parametrize("name", ["ocup", "ocupmae"])
def test_occupation_changes_from_five_to_six_characters_in_2006(name) -> None:
    by_year: dict[str, set[str]] = {}
    with (EVIDENCE / "valores.csv").open(encoding="utf-8", newline="") as rows:
        for row in csv.DictReader(rows):
            if (row["field"], row["kind"]) == (name, "shape") and row["value"]:
                by_year.setdefault(row["year"], set()).add(row["value"])
    assert all(by_year[str(y)] == {"99999"} for y in range(1996, 2006))
    assert by_year["2006"] == {"99999", "999999"}
    assert all(by_year[str(y)] == {"999999"} for y in range(2007, 2025))
