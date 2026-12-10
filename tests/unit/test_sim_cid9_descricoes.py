"""Every `sim_obitos_cid9` field says what the TAB user manual says about it.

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
NOT_LISTED = ["contador", "racacor", "etnia"]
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
    assert sorted([*LISTED, *NOT_LISTED]) == sorted(set(_fields()) - derived)


@pytest.mark.parametrize(("name", "page"), sorted(LISTED.items()))
def test_a_listed_field_cites_its_page(name: str, page: int) -> None:
    column = _fields()[name]
    assert column["field"]["description"]
    claim = _description_claim(column)
    assert claim["evidence"] == [
        {"source_id": MANUAL, "pages": [page], "locator": claim["evidence"][0]["locator"]}
    ]
    assert claim["evidence"][0]["locator"].endswith(", coluna DESCRICAO")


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
