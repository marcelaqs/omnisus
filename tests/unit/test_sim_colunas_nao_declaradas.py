"""DO columns the server publishes in some years and the SIM dictionaries did not declare.

`evidence/2026-11-18-sim-colunas-do/colunas.csv` has the columns of every DO file on the
server. Twelve of them were missing from `sim_obitos` and its subsets: the cartório columns
and `dtrecorig` (2011 to 2013), `codbaires` and `codbaiocor` (to 2010), `crm` (2014 to
2018), `numerodn`, `ufinform`, `tpassina` and `expdifdata`. The import already carries every
column of the file, declared or not; declaring them only documents them. The SVS
Dicionário de dados da tabela DO and the CGIAE Estrutura with the first year of each field
describe ten; `tpassina` and `expdifdata` are listed with no description.
`evidence/2026-12-10-sim-colunas-nao-declaradas/` counts how the files at hand fill them;
no value is copied, since `crm` identifies physicians.
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

import pytest

import omnisus as sus
from omnisus.transforms.dictionaries import load_dicionario

ROOT = Path(__file__).resolve().parents[2]
HEADERS = ROOT / "evidence/2026-11-18-sim-colunas-do/colunas.csv"
FILL = ROOT / "evidence/2026-12-10-sim-colunas-nao-declaradas"
DICIONARIO = "sim-tabdo-5d1852acb228"
ESTRUTURA_ANO = "sim-estrutura-ed92a702800e"
DO, SUBSETS = "sim_obitos", ("sim_obitos_infantis", "sim_obitos_maternos", "sim_obitos_externos")

# column -> (description, {source: page}); None when no document describes it.
DOCUMENTED: dict[str, tuple[str, dict[str, int]] | None] = {
    "codcart": ("Código do cartório.", {DICIONARIO: 1, ESTRUTURA_ANO: 1}),
    "codmuncart": ("Código do município do cartório.", {DICIONARIO: 1, ESTRUTURA_ANO: 1}),
    "numregcart": ("Número do registro do cartório.", {DICIONARIO: 1, ESTRUTURA_ANO: 4}),
    "dtregcart": ("Data do registro do cartório.", {DICIONARIO: 1, ESTRUTURA_ANO: 2}),
    "dtrecorig": ("Data do recebimento original.", {DICIONARIO: 6, ESTRUTURA_ANO: 2}),
    "codbaires": ("Código do bairro de residência.", {DICIONARIO: 2, ESTRUTURA_ANO: 1}),
    "codbaiocor": ("Código do bairro de ocorrência.", {DICIONARIO: 3, ESTRUTURA_ANO: 1}),
    "crm": (
        "Número de inscrição do médico atestante no Conselho Regional de Medicina.",
        {DICIONARIO: 4, ESTRUTURA_ANO: 2},
    ),
    "numerodn": ("Número da Declaração de Nascido Vivo.", {DICIONARIO: 3, ESTRUTURA_ANO: 4}),
    "ufinform": ("Código da UF que informou o registro.", {ESTRUTURA_ANO: 7}),
    "tpassina": None,
    "expdifdata": None,
}
# dataset -> the columns of DOCUMENTED it gained in this change.
GAINED = {
    DO: sorted(set(DOCUMENTED) - {"ufinform"}),
    **{s: sorted(set(DOCUMENTED) - {"numerodn"}) for s in SUBSETS},
    "sim_obitos_fetais": ["codbaiocor", "codbaires", "crm", "tpassina", "ufinform"],
}
CASES = [(dataset, name) for dataset, names in GAINED.items() for name in names]


def _family(row: dict[str, str]) -> str | None:
    if row["directory"].endswith("/DORES"):
        return "DO<UF>"
    match = re.match(r"DO(EXT|FET|INF|MAT)\d", row["file"].upper())
    return f"DO{match.group(1)}" if match else None


def _year(file: str) -> int:
    digits = re.search(r"(\d{4}|\d{2})\.", file).group(1)
    year = int(digits)
    return year if year > 99 else (1900 + year if year > 90 else 2000 + year)


def _headers() -> dict[str, dict[str, list[int]]]:
    """Column -> {family: years of the files whose header has it}."""
    with HEADERS.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        family = _family(row)
        if family is None:
            continue
        for column in {c.lower() for c in row["columns"].split()} & set(DOCUMENTED):
            out[column][family].append(_year(row["file"]))
    return out


def _filled() -> dict[str, dict[str, tuple[int, int]]]:
    """Column -> {DOBR/DOMAT/DOFET/DOEXT: (filled, records)} over the files measured."""
    with (FILL / "colunas.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        t = out[r["campo"]][r["arquivo"][:5].upper().rstrip("0123456789")]
        t[0] += int(r["preenchidos"])
        t[1] += int(r["registros"])
    return {c: {k: (v[0], v[1]) for k, v in fam.items()} for c, fam in out.items()}


def _br(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _field(dataset: str, name: str) -> dict:
    fields = load_dicionario(dataset).raw["schema"]["fields"]
    return next(f for f in fields if f["name"] == name)


def _issue(dataset: str, name: str, issue_id: str) -> dict:
    column = next(c for c in sus.describe_dataset(dataset)["fields"] if c["field"]["name"] == name)
    (issue,) = [i for i in column["issues"] if i["id"] == issue_id]
    return issue


def test_the_measured_files_are_text_in_every_column() -> None:
    with (FILL / "arquivos.csv").open(encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == 63
    with (FILL / "colunas.csv").open(encoding="utf-8") as f:
        assert {r["tipo"] for r in csv.DictReader(f)} == {"string"}


@pytest.mark.parametrize(("dataset", "name"), CASES)
def test_each_published_column_is_declared_as_text(dataset: str, name: str) -> None:
    assert _headers()[name], name
    assert _field(dataset, name)["type"] == "string"


@pytest.mark.parametrize(("dataset", "name"), CASES)
def test_the_description_comes_from_the_documents(dataset: str, name: str) -> None:
    field = _field(dataset, name)
    if name == "ufinform" and dataset != "sim_obitos_fetais":
        return  # sim_obitos already had it, reviewed from the Estrutura of 2006.
    if DOCUMENTED[name] is None:
        assert not field.get("description")
        issue = _issue(dataset, name, "sem-descricao")
        assert issue["status"] == "open" and ESTRUTURA_ANO in issue["description"]
        return
    description, pages = DOCUMENTED[name]
    assert field["description"] == description
    (claim,) = [c for c in field["x-metadata"]["claims"] if c["target"] == "/field/description"]
    assert (claim["method"], claim["status"], claim["reviewer"]) == (
        "page-read",
        "verified_in_source",
        "marcelaqs",
    )
    assert {e["source_id"]: e["pages"] for e in claim["evidence"]} == {
        source: [page] for source, page in pages.items()
    }


@pytest.mark.parametrize(("dataset", "name"), CASES)
def test_the_issue_says_in_which_years_the_server_has_the_column(dataset, name) -> None:
    if name == "ufinform" and dataset != "sim_obitos_fetais":
        return
    issue = _issue(dataset, name, "so-em-alguns-anos")
    assert issue["status"] == "open"
    text = issue["description"]
    assert "evidence/2026-11-18-sim-colunas-do/" in text
    for family, years in _headers()[name].items():
        assert f"{len(years)} arquivos {family}, de {min(years)} a {max(years)}" in text
    assert "evidence/2026-12-10-sim-colunas-nao-declaradas/" in text
    for filled, records in _filled().get(name, {}).values():
        assert f"{_br(filled)} de {_br(records)} registros" in text


@pytest.mark.parametrize("dataset", list(GAINED))
def test_crm_identifies_the_physician(dataset: str) -> None:
    issue = _issue(dataset, "crm", "identificador-de-pessoa")
    assert issue["status"] == "open"
    filled, records = _filled()["crm"]["DOBR"]
    assert (filled, records) == (1_183_152, 1_227_039)
    assert _br(filled) in issue["description"]
