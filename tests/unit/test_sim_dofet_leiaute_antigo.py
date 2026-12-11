"""The 23 columns of the 1996 and 1998 DOFET layout, which `sim_obitos_fetais` did not declare.

The dictionary was built from `DOFET23`. Of the 1,011 DO files whose headers were read on
2026-11-18 (`evidence/2026-11-18-sim-colunas-do/`), only `DOFET96` and `DOFET98` carry these
columns, from the layout of before 1996; the import already staged them as published. The
CGIAE Estrutura with the first year of each field (`sim-estrutura-ed92a702800e`) describes
twenty and lists `areares`, `etnia` and `fontinfo` with no description. Nine have a code
table in that document; the dictionary does not apply it, since the values of the two files
were not compared with it. `evidence/2026-12-10-sim-dofet-leiaute-antigo/` counts how the
two files fill each column; no value is copied.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

import omnisus as sus
from omnisus.transforms.dictionaries import load_dicionario

ROOT = Path(__file__).resolve().parents[2]
HEADERS = ROOT / "evidence/2026-11-18-sim-colunas-do/colunas.csv"
FILL = ROOT / "evidence/2026-12-10-sim-dofet-leiaute-antigo"
ESTRUTURA_ANO = "sim-estrutura-ed92a702800e"
DATASET = "sim_obitos_fetais"

# column -> (page of the CGIAE Estrutura, description); description None when it has none.
COLUMNS: dict[str, tuple[int, str | None]] = {
    "areares": (1, None),
    "baires": (
        1,
        "Bairro de residência. Este código é atribuído por cada estado e/ou município, não "
        "fazendo parte da base nacional.",
    ),
    "codigo": (
        1,
        "Código do estabelecimento onde ocorreu o óbito, se LOCOCOR = 1. Este código é "
        "atribuído por cada estado e/ou município, não fazendo parte da base nacional.",
    ),
    "critica": (2, "Dado para controle interno."),
    "crsocor": (
        2,
        "Regional de Saúde de ocorrência. Este código é atribuído por cada estado e/ou "
        "município, não fazendo parte da base nacional.",
    ),
    "crsres": (
        2,
        "Regional de Saúde de residência. Este código é atribuído por cada estado e/ou "
        "município, não fazendo parte da base nacional.",
    ),
    "etnia": (3, None),
    "filhmort": (
        3,
        "Número de filhos mortos ignorados, não incluindo o próprio. O valor zero corresponde "
        "a nenhum filho morto e está codificado como XX.",
    ),
    "filhvivos": (
        3,
        "Número de filhos vivos. O valor zero corresponde a ignorado. Nenhum filho vivo está "
        "codificado como XX.",
    ),
    "fontinfo": (3, None),
    "instrmae": (3, "Instrução da mãe, conforme a codificação de INSTRUCAO."),
    "instrpai": (3, "Instrução do pai, conforme a codificação de INSTRUCAO."),
    "instrucao": (3, "Instrução, conforme a tabela do documento."),
    "locacid": (4, "Indica o local do acidente, se cabível, conforme a tabela do documento."),
    "numexport": (4, "Dado para controle interno."),
    "ocupacao": (5, "Ocupação, conforme a Classificação Brasileira de Ocupações (CBO)."),
    "ocuppai": (5, "Ocupação do pai, conforme a codificação de OCUPACAO."),
    "pesonasc": (5, "Peso ao nascer, em gramas."),
    "semangest": (5, "Semanas de gestação, conforme as tabelas do documento."),
    "tipoacid": (6, "Indica o tipo de acidente, se cabível, conforme a tabela do documento."),
    "tipograv": (6, "Tipo de gravidez, conforme a tabela do documento."),
    "tipoparto": (6, "Tipo de parto, conforme a tabela do documento."),
    "tipoviol": (
        6,
        "Indica o tipo de violência, se cabível, conforme a tabela do documento.",
    ),
}
WITH_A_CODE_TABLE = [
    "instrmae", "instrpai", "instrucao", "locacid", "semangest", "tipoacid", "tipograv",
    "tipoparto", "tipoviol",
]  # fmt: skip


def _files_with(name: str) -> list[str]:
    with HEADERS.open(encoding="utf-8") as f:
        return [
            r["file"] for r in csv.DictReader(f) if name.upper() in r["columns"].upper().split()
        ]


def _filled() -> dict[str, dict[str, tuple[int, int]]]:
    with (FILL / "colunas.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out: dict[str, dict[str, tuple[int, int]]] = {}
    for r in rows:
        out.setdefault(r["campo"], {})[r["arquivo"]] = (int(r["preenchidos"]), int(r["distintos"]))
    return out


def _br(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _field(name: str) -> dict:
    return next(f for f in load_dicionario(DATASET).raw["schema"]["fields"] if f["name"] == name)


def _issue(name: str, issue_id: str) -> dict:
    column = next(c for c in sus.describe_dataset(DATASET)["fields"] if c["field"]["name"] == name)
    (issue,) = [i for i in column["issues"] if i["id"] == issue_id]
    return issue


def test_only_dofet96_and_dofet98_have_the_columns() -> None:
    assert {f for name in COLUMNS for f in _files_with(name)} == {"DOFET96.dbc", "DOFET98.dbc"}
    assert _files_with("tipoparto") == ["DOFET96.dbc"]
    with (FILL / "colunas.csv").open(encoding="utf-8") as f:
        assert {r["tipo"] for r in csv.DictReader(f)} == {"string"}


@pytest.mark.parametrize("name", sorted(COLUMNS))
def test_the_column_is_declared_with_the_cgiae_description(name: str) -> None:
    page, description = COLUMNS[name]
    field = _field(name)
    assert field["type"] == "string"
    if description is None:
        assert not field.get("description")
        issue = _issue(name, "sem-descricao")
        assert issue["status"] == "open" and f"{ESTRUTURA_ANO}, p. {page}" in issue["description"]
        return
    assert field["description"] == description
    (claim,) = [c for c in field["x-metadata"]["claims"] if c["target"] == "/field/description"]
    assert (claim["method"], claim["status"], claim["reviewer"]) == (
        "page-read",
        "verified_in_source",
        "marcelaqs",
    )
    assert [(e["source_id"], e["pages"]) for e in claim["evidence"]] == [(ESTRUTURA_ANO, [page])]


@pytest.mark.parametrize("name", sorted(COLUMNS))
def test_the_issue_says_only_the_two_files_have_it_and_how_full(name: str) -> None:
    issue = _issue(name, "so-em-alguns-anos")
    assert issue["status"] == "open"
    text = issue["description"]
    assert "evidence/2026-11-18-sim-colunas-do/" in text
    assert "evidence/2026-12-10-sim-dofet-leiaute-antigo/" in text
    for file, (filled, _) in _filled()[name].items():
        assert f"{file.split('.')[0]}, {_br(filled)} valores" in text


@pytest.mark.parametrize("name", WITH_A_CODE_TABLE)
def test_a_code_table_of_the_document_is_named_but_not_applied(name: str) -> None:
    assert "x-decode" not in _field(name)
    issue = _issue(name, "tabela-nao-aplicada")
    assert issue["status"] == "open" and ESTRUTURA_ANO in issue["description"]


def test_semangest_names_the_two_tables_of_the_document() -> None:
    """The CGIAE Estrutura (p. 5) gives SEMANGEST one table for 1979 to 1994 and another
    from 1995; the issue must not speak of a single table."""
    text = _issue("semangest", "tabela-nao-aplicada")["description"]
    assert "1979 a 1994" in text and "a partir de 1995" in text


@pytest.mark.parametrize(
    "name", [n for n in WITH_A_CODE_TABLE if n not in {"instrmae", "instrpai"}]
)
def test_the_note_says_the_code_table_was_summarised(name: str) -> None:
    """The document prints a code table after "conforme a tabela:"; the description refers
    to it instead of transcribing it, which is more than a spelling fix."""
    claims = _field(name)["x-metadata"]["claims"]
    (note,) = [c["note"] for c in claims if c["target"] == "/field/description"]
    assert "tabela" in note
