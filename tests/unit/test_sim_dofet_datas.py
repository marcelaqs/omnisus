"""The eight dates of ``sim_obitos_fetais`` as the DOFET files of 1996 to 2024 write them.

No registered document describes the DOFET file, so each date keeps its open issue
``formato-sem-documento`` (AGENTS.md rule 1). The issue reports what the 29 files hold:
evidence/2026-12-10-sim-dofet-datas/, read from ``SIM/CID10/DOFET`` of the DATASUS server.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import pytest

import omnisus as sus

EVIDENCE = Path(__file__).parents[1].parent / "evidence" / "2026-12-10-sim-dofet-datas"
FIELDS = ["dtobito", "dtatestado", "dtinvestig", "dtcadastro", "dtrecebim", "dtrecoriga",
          "dtcadinf", "dtconcaso"]  # fmt: skip


def _rows() -> list[dict[str, str]]:
    with (EVIDENCE / "datas.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_the_29_dofet_files_were_read() -> None:
    with (EVIDENCE / "arquivos.csv").open(encoding="utf-8") as f:
        files = list(csv.DictReader(f))
    assert len(files) == 29
    assert sum(int(r["registros"]) for r in files) == 965_292


def test_every_filled_date_is_ddmmaaaa_but_incomplete_dtobito() -> None:
    """No value reads only as aaaammdd. DTOBITO has 468 values of 4 or 6 characters
    (the year, or the month and year), in DOFET96 to DOFET00 and DOFET03."""
    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for r in _rows():
        t = totals[r["campo"]]
        t[0] += int(r["preenchidos"])
        t[1] += int(r["ddmmaaaa"])
        t[2] += int(r["so_aaaammdd"])
    assert all(t[2] == 0 for t in totals.values())
    assert totals["dtobito"][0] - totals["dtobito"][1] == 468
    assert all(t[0] == t[1] for f, t in totals.items() if f != "dtobito")


@pytest.mark.parametrize("name", FIELDS)
def test_the_issue_reports_the_29_files(name: str) -> None:
    column = {c["field"]["name"]: c for c in sus.describe_dataset("sim_obitos_fetais")["fields"]}
    (issue,) = [i for i in column[name]["issues"] if i["id"] == "formato-sem-documento"]
    assert issue["status"] == "open"
    assert "evidence/2026-12-10-sim-dofet-datas/" in issue["description"]
