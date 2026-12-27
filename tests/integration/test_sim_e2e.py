"""End-to-end: fixture DBC -> import_dataset("sim_obitos") -> lake -> query."""

from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
from typing import Literal

import pytest

import omnisus as sus
from omnisus.lake import Lake
from omnisus.sources._base import ScopeKey
from omnisus.sources.datasus_ftp import _runner
from omnisus.sources.datasus_ftp._ftp import ftp_host
from omnisus.sources.datasus_ftp.datasets import Release, resolve
from tests.support import fake_datasus


@pytest.mark.integration
def test_import_sim_e2e_with_fixture(monkeypatch, tmp_path: Path, dbc_fixture) -> None:
    fixture = dbc_fixture("sim_rr_2023_mini")
    fixture_bytes = fixture.read_bytes()
    fake_datasus.serve(monkeypatch, "sim_obitos", {ScopeKey(uf="RR", ano=2023): fixture_bytes})

    target = f"ducklake:{tmp_path}/test.ducklake"
    report = sus.import_dataset(
        "sim_obitos", scopes=sus.scopes_for("sim_obitos", years=[2023], ufs=["RR"]), target=target
    )
    assert not report.failed, report.failed
    assert report.rows > 0

    lake = Lake.local(target)
    n = (
        lake.connect()
        .execute("SELECT count(*) FROM lake.sim_obitos WHERE ano=2023 AND uf='RR'")
        .fetchone()[0]
    )
    assert n > 0
    lake.close()


@pytest.mark.parametrize("entry_point", ["registered", "relative", "preliminary"])
def test_import_sim_fetal_excludes_attesting_physician_identifiers(
    monkeypatch,
    tmp_path: Path,
    dbc_fixture,
    entry_point: Literal["registered", "relative", "preliminary"],
) -> None:
    """The DOFET14 excerpt preserves the source header (AGENTS.md rules 1, 2 and 3)."""
    dataset = resolve("sim_obitos_fetais")
    release: Release = "final"
    if entry_point != "registered":
        dictionary = files("omnisus.data.dicionarios") / "sim_obitos_fetais.yaml"
        dataset = replace(dataset, name="obitos_copia", dictionary=Path(str(dictionary)))
    if entry_point == "relative":
        dataset = replace(dataset, ftp_dir=dataset.ftp_dir.lstrip("/"))
    if entry_point == "preliminary":
        dataset = replace(
            dataset,
            ftp_dir=resolve("sia_producao_ambulatorial").ftp_dir,
            prelim_dir=dataset.ftp_dir,
        )
        release = "prelim"
    raw = dbc_fixture("sim_dofet_br_2014_excerpt").read_bytes()
    scope = ScopeKey(uf=None, ano=2014)
    fetched = fake_datasus.serve(monkeypatch, dataset, {scope: raw}, release=release)

    target = f"ducklake:{tmp_path}/sim.ducklake"
    report = sus.import_dataset(dataset, scopes=[scope], target=target)
    assert not report.failed, report.failed
    assert report.rows == 5

    columns = set(sus.read(dataset, target=target).columns)
    assert not {"crm", "medico"} & columns
    with Lake.local(target) as lake:
        (publication,) = lake.publications()
    assert publication["source_uri"] == (
        f"ftp://{ftp_host()}/dissemin/publicos/SIM/CID10/DOFET/DOFET14.dbc"
    )
    assert publication["source_sha256"] == sha256(raw).hexdigest()

    again = sus.import_dataset(dataset, scopes=[scope], target=target, policy="skip_same")
    assert again.outcomes[0].code == "unchanged"
    assert len(fetched) == 1


def test_sim_skip_same_refuses_a_scope_written_before_the_privacy_filter(
    monkeypatch, tmp_path: Path, dbc_fixture
) -> None:
    dataset = "sim_obitos_fetais"
    scope = ScopeKey(uf=None, ano=2014)
    raw = dbc_fixture("sim_dofet_br_2014_excerpt").read_bytes()
    fetched = fake_datasus.serve(monkeypatch, dataset, {scope: raw})
    target = f"ducklake:{tmp_path}/sim.ducklake"

    # Reproduce the preceding parser on the sanitized fixture, in a disposable lake.
    with monkeypatch.context() as legacy:
        legacy.setattr(_runner, "_excluded_fields", lambda _directory: ())
        imported = sus.import_dataset(dataset, scopes=[scope], target=target)
    assert not imported.failed, imported.failed
    with Lake.local(target) as lake:
        before = lake.publications()

    report = sus.import_dataset(dataset, scopes=[scope], target=target, policy="skip_same")
    (failure,) = report.failed
    assert "same file, imported by another parser version" in failure.reason
    assert len(fetched) == 2
    with Lake.local(target) as lake:
        assert lake.publications() == before
