"""DOINF, DOMAT and DOEXT records are DO records, so they read with sim_obitos' fields."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

from omnisus.sources.datasus_ftp.library_columns import is_library_field
from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.dictionaries import load_dicionario

ROOT = Path(__file__).resolve().parents[3]
SUBSETS = [
    ("sim_obitos_infantis", "sim_doinf_br_2023_excerpt"),
    ("sim_obitos_maternos", "sim_domat_br_2023_mini"),
    ("sim_obitos_externos", "sim_doext_br_2023_excerpt"),
]


def _load(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    script = ROOT / "scripts" / "metadados" / "gerar_subconjuntos_sim.py"
    spec = importlib.util.spec_from_file_location("gerar_subconjuntos_sim", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "gerar_subconjuntos_sim", module)
    spec.loader.exec_module(module)
    return module


def _physical(fields):
    """The fields the DBF publishes, without the columns the import adds."""
    return [f for f in fields if not is_library_field(f)]


def test_generator_output_is_committed(monkeypatch):
    for path, text in _load(monkeypatch).generate().items():
        assert path.read_text(encoding="utf-8") == text, path.name


VALIDATED = {
    "sim_obitos_infantis": "8634319e3555",
    "sim_obitos_maternos": "8d27be60f635",
    "sim_obitos_externos": "a201fd5911c3",
}


@pytest.mark.parametrize(("dataset", "fixture"), SUBSETS)
def test_each_subset_takes_sim_obitos_fields_and_rules_whole(dataset, fixture):
    """#177: each subset has its own validated source (DOINF23, DOMAT23, DOEXT23), so it keeps
    the age derivation and the applicability of sim_obitos, and the same rules; only the list
    of validated sources is its own."""
    do, sub = load_dicionario("sim_obitos"), load_dicionario(dataset)
    fields = {f["name"]: f for f in _physical(do.fields)}
    assert [f["name"] for f in _physical(sub.fields) if f["name"] not in fields] == []
    assert [f["name"] for f in _physical(sub.fields) if f != fields[f["name"]]] == []
    rules = {k: v for k, v in do.raw["x-analytics"].items() if k != "validated_sources"}
    assert {k: v for k, v in sub.raw["x-analytics"].items() if k != "validated_sources"} == rules
    assert [s["source_sha256"][:12] for s in sub.raw["x-analytics"]["validated_sources"]] == [
        VALIDATED[dataset]
    ]


@pytest.mark.parametrize(("dataset", "fixture"), SUBSETS)
def test_a_subset_record_takes_the_label_of_its_do_record(dbc_fixture, dataset, fixture):
    """The 2023 fixtures hold sexo 1/2 and racacor 1-5, which only sim_obitos decodes."""
    frame = dbc_bytes_to_lazyframe(dbc_fixture(fixture).read_bytes(), dataset=dataset).collect()
    subset, do = load_dicionario(dataset), load_dicionario("sim_obitos")
    for field in ("sexo", "racacor", "estciv", "esc2010"):
        for value in set(frame[field].drop_nulls()):
            assert subset.decode(field, value) == do.decode(field, value), (field, value)
    assert {subset.decode("sexo", v) for v in set(frame["sexo"])} <= {
        "Masculino",
        "Feminino",
        "Ignorado",
    }
