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


WITHOUT_RULES = [s for s in SUBSETS if s[0] != "sim_obitos_maternos"]


@pytest.mark.parametrize(("dataset", "fixture"), WITHOUT_RULES)
def test_every_shared_field_is_sim_obitos_field(monkeypatch, dataset, fixture):
    """Except what needs validated sources: a subset without `x-analytics` creates no age
    column and confirms no applicability for sim_obitos' validated sources (#177)."""
    copied = _load(monkeypatch).sem_saidas_harmonizadas
    do = {f["name"]: f for f in _physical(load_dicionario("sim_obitos").fields)}
    fields = _physical(load_dicionario(dataset).fields)
    assert [f["name"] for f in fields if f["name"] not in do] == []
    assert [f["name"] for f in fields if f != copied(do[f["name"]])] == []
    differ = [f for f in fields if f != do[f["name"]]]
    assert [f["name"] for f in differ if "derivation" in do[f["name"]]["x-metadata"]] == ["idade"]
    assert {f["x-metadata"]["applicability"]["status"] for f in differ} == {"unknown"}
    assert {do[f["name"]]["x-metadata"]["applicability"]["status"] for f in differ} == {
        "confirmed"
    }
    assert load_dicionario(dataset).raw.get("x-analytics") is None


def test_a_subset_with_validated_sources_takes_sim_obitos_fields_and_rules_whole():
    """#177: sim_obitos_maternos has its own validated source (DOMAT23), so it keeps the age
    derivation and the applicability of sim_obitos, and the same rules; only the list of
    validated sources is its own."""
    do, mat = load_dicionario("sim_obitos"), load_dicionario("sim_obitos_maternos")
    fields = {f["name"]: f for f in _physical(do.fields)}
    assert [f["name"] for f in _physical(mat.fields) if f != fields[f["name"]]] == []
    rules = {k: v for k, v in do.raw["x-analytics"].items() if k != "validated_sources"}
    assert {k: v for k, v in mat.raw["x-analytics"].items() if k != "validated_sources"} == rules
    assert [s["source_sha256"][:12] for s in mat.raw["x-analytics"]["validated_sources"]] == [
        "8d27be60f635"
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
