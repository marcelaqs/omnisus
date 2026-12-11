"""Every `sim_obitos_cid9` field says what the TAB user manual says about it, and its codes
come from the TabWin package of the CID-9 era.

`MTAB16M.pdf` (`sim-163079b12443`, `SIM/CID9/DOCS` of the DATASUS server) gives, on PDF
pages 80 to 84, the fields of the mortality files of 1979 to 1995 (DOFET, DOR and DOI),
and on page 86 how their dates are written. A field the manual lists takes its
"DESCRICAO" with a `/field/description` claim that cites the page; a field it does not
list keeps `description: null` with a `not_found` claim (AGENTS.md rule 1).
"""

from __future__ import annotations

import pytest

import omnisus as sus
from omnisus.metadata import sources_registry

MANUAL = "sim-163079b12443"
LISTED = {
    **dict.fromkeys(
        ["cartorio", "registro", "datareg", "tipobito", "dataobito", "estcivil", "sexo",
         "datanasc"],
        80,
    ),
    **dict.fromkeys(
        ["idade", "lococor", "codigo", "muniocor", "munires", "baires", "areares", "ocupacao",
         "natural", "instrucao"],
        81,
    ),
    **dict.fromkeys(
        ["ocuppai", "instrpai", "ocupmae", "idademae", "instrmae", "filhvivos", "filhmort",
         "semangest", "tipograv", "tipoparto", "pesonasc", "assistmed", "atestante"],
        82,
    ),
    **dict.fromkeys(
        ["exame", "cirurgia", "necropsia", "obitofe1", "obitofe2", "causabas", "tipoviol",
         "tipoacid", "fontinfo", "acidtrab"],
        83,
    ),
    **dict.fromkeys(["locacid", "critica", "numexport", "crsocor", "crsres", "ufinform"], 84),
}  # fmt: skip
NOT_LISTED = ["contador"]
# MORT98.HLP, the help file of the 1979-1998 CD-ROM (same SIM/CID9/DOCS), lists the same
# layout with RACACOR (field 48) and ETNIA (field 49) before UFINFORM.
HELP = "sim-057f761988f5"
LISTED_IN_HELP = {"racacor": "RACACOR", "etnia": "ETNIA"}
DATES = {"datareg": "data-aammdd-sem-seculo", "dataobito": "data-aammdd-sem-seculo",
         "datanasc": "data-incompleta"}  # fmt: skip


def _fields() -> dict[str, dict]:
    return {c["field"]["name"]: c for c in sus.describe_dataset("sim_obitos_cid9")["fields"]}


def _description_claim(column: dict) -> dict:
    (claim,) = [c for c in column["claims"] if c["target"] == "/field/description"]
    return claim


def test_the_manual_is_a_registered_official_document() -> None:
    (source,) = [s for s in sources_registry()["sources"] if s["id"] == MANUAL]
    assert source["authority"] == "official"
    assert source["url"].endswith("/SIM/CID9/DOCS/MTAB16M.pdf")


def test_every_physical_field_is_listed_or_not_found() -> None:
    derived = {"ano", "uf", "_source_release"}
    assert sorted([*LISTED, *LISTED_IN_HELP, *NOT_LISTED]) == sorted(set(_fields()) - derived)


@pytest.mark.parametrize(("name", "page"), sorted(LISTED.items()))
def test_a_listed_field_cites_its_page(name: str, page: int) -> None:
    column = _fields()[name]
    assert column["field"]["description"]
    claim = _description_claim(column)
    assert claim["evidence"] == [
        {"source_id": MANUAL, "pages": [page], "locator": claim["evidence"][0]["locator"]}
    ]
    assert claim["evidence"][0]["locator"].endswith(", coluna DESCRICAO")
    assert (claim["status"], claim["reviewer"]) == ("verified_in_source", "marcelaqs")


@pytest.mark.parametrize(("name", "doc_name"), sorted(LISTED_IN_HELP.items()))
def test_racacor_and_etnia_come_from_the_help_file(name: str, doc_name: str) -> None:
    column = _fields()[name]
    assert column["field"]["description"]
    claim = _description_claim(column)
    assert [e["source_id"] for e in claim["evidence"]] == [HELP]
    assert claim["evidence"][0]["locator"].startswith(f"{doc_name}, ")
    assert (claim["status"], claim["reviewer"]) == ("verified_in_source", "marcelaqs")


def test_racacor_warns_that_its_codes_are_not_those_of_sim_obitos() -> None:
    """The help file gives 1 Amarela, 2 Branca, 3 Indígena, 4 Parda, 5 Preta; sim_obitos
    labels 1 Branca, 2 Preta, 3 Amarela, 4 Parda, 5 Indígena."""
    (issue,) = [i for i in _fields()["racacor"]["issues"] if i["id"] == "codigos-diferem-do-cid10"]
    assert issue["status"] == "open" and HELP in issue["description"]


@pytest.mark.parametrize("name", NOT_LISTED)
def test_a_field_the_manual_does_not_list_is_not_found(name: str) -> None:
    column = _fields()[name]
    assert column["field"]["description"] is None
    claim = _description_claim(column)
    assert claim["status"] == "not_found"
    assert claim["evidence"][0]["pages"] == [80, 81, 82, 83, 84]


@pytest.mark.parametrize(("name", "issue"), sorted(DATES.items()))
def test_the_date_issues_cite_the_manual(name: str, issue: str) -> None:
    """The manual (p. 80) gives DATAREG and DATAOBITO as aammdd and DATANASC as aaaammdd,
    and says (p. 86) that a date may hold only the year or the year and month. The issues
    stay open: without the century, or with a part missing, the field is no whole date."""
    (found,) = [i for i in _fields()[name]["issues"] if i["id"] == issue]
    assert found["status"] == "open"
    assert MANUAL in found["description"] and "p. 86" in found["description"]


TAB_CID9 = "sim-tab-bcac6e41514a"
# Field -> CNV that OBITO.DEF of OBITOS_CID9_TAB.zip binds to it, at position 1.
CID9_CNV = {
    "tipobito": "TIPOBITO.CNV", "sexo": "SEXOC.CNV", "estcivil": "ESTCIV.CNV",
    "lococor": "LOCOCOR.CNV", "instrucao": "INSTRUC.CNV", "instrpai": "INSTRUC.CNV",
    "instrmae": "INSTRUC.CNV", "semangest": "SEMANAS.CNV", "tipograv": "GRAVIDEZ.CNV",
    "tipoparto": "PARTO.CNV", "assistmed": "ASSMEDIC.CNV", "atestante": "ATESTANT.CNV",
    "exame": "EXAME.CNV", "cirurgia": "CIRURGIA.CNV", "necropsia": "NECROPS.CNV",
    "obitofe1": "OBITOFE1.CNV", "obitofe2": "OBITOFE2.CNV", "tipoviol": "TIPOVIOL.CNV",
    "tipoacid": "TIPOACID.CNV", "fontinfo": "FONTINFO.CNV", "acidtrab": "ACIDTRAB.CNV",
    "locacid": "LOCACID.CNV",
}  # fmt: skip


@pytest.mark.parametrize(("name", "cnv"), sorted(CID9_CNV.items()))
def test_codes_come_from_the_cid9_tabwin_package(name: str, cnv: str) -> None:
    """OBITOS_CID9_TAB.zip (SIM/CID9/TAB) binds these fields; its CNVs label 0 as ignored,
    as the manual does (MTAB16M.pdf, pp. 80 to 84), where the CID-10 package has no 0."""
    column = _fields()[name]
    assert column["field"]["codes"]
    (claim,) = [c for c in column["claims"] if c["target"] == "/field/codes"]
    assert claim["method"] == "cnv-parse"
    assert [e["source_id"] for e in claim["evidence"]] == [TAB_CID9]
    assert claim["evidence"][0]["locator"].endswith(f"; {cnv}")


def test_estcivil_5_is_other_as_in_the_cid9_era() -> None:
    """The CID-10 ESTCIV.CNV labels 5 'U.Estável'; the CID-9 one and the manual (p. 80),
    'Outro'. DORRR95 has 6 records with 5."""
    codes = {c["value"]: c["label"] for c in _fields()["estcivil"]["field"]["codes"]}
    assert codes["5"] == "Outro" and codes["0"] == "Ignorado"
