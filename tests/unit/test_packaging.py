"""Packaging contract: a base install does not pull the notebook runtime."""

import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def _names(requirements: list[str]) -> set[str]:
    return {re.split(r"[<>=!~;\[ ]", r, maxsplit=1)[0].strip().lower() for r in requirements}


def test_marimo_is_only_an_optional_extra():
    project = PYPROJECT["project"]
    assert "marimo" not in _names(project["dependencies"])
    assert "marimo" in _names(project["optional-dependencies"]["notebooks"])


def test_ipykernel_is_only_the_colab_extra():
    # A library-only install (a server reading the lake) must not pull the Jupyter
    # kernel and its ~25 dependencies (#100).
    project = PYPROJECT["project"]
    assert "ipykernel" not in _names(project["dependencies"])
    assert "ipykernel" in _names(project["optional-dependencies"]["colab"])


def test_dev_installs_the_notebooks_extra():
    # CI syncs only --extra dev, and tests/unit/notebooks imports marimo.
    assert "omnisus[notebooks]" in PYPROJECT["project"]["optional-dependencies"]["dev"]


def test_no_packaged_data_file_is_gitignored():
    """Hatch leaves gitignored files out of the wheel: an unanchored `data/` in
    .gitignore once dropped every dictionary from it while tests on src/ passed."""
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        pytest.skip("needs the git checkout")
    packaged = [
        str(p.relative_to(ROOT))
        for p in (ROOT / "src/omnisus/data").rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    ]
    ignored = subprocess.run(
        ["git", "check-ignore", "--no-index", *packaged], cwd=ROOT, capture_output=True, text=True
    ).stdout.split()
    assert packaged and ignored == []


def test_the_tabwin_tables_stay_out_of_the_wheel():
    """No module of the library reads the TabWin DEF, CNV and DBF members nor the SIGTAP
    tb_cid.txt: the scripts that use them and the tests read them from sources/ at the
    root, so the wheel, which packs src/omnisus, carries none of them (#26, #162)."""
    packaged = [
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "src/omnisus").rglob("*")
        if p.suffix.lower() in {".cnv", ".def", ".dbf"} or p.name.startswith("tb_cid")
    ]
    assert packaged == []
    assert (ROOT / "sources/cnv/vinculos.json").is_file()
    assert (ROOT / "sources/sigtap/membros.json").is_file()


def test_pypi_publish_waits_for_native_parity():
    # release.yml ran `native` beside `gate` and published on `gate` alone, so v0.2.2
    # reached PyPI with `native / wheel` red (#118). The native job fails when the
    # installed wheels lose parity (native.yml, "Require native parity ...").
    workflow = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))
    needs = workflow["jobs"]["publish"]["needs"]
    needs = {needs} if isinstance(needs, str) else set(needs)
    assert {"gate", "native"} <= needs
