"""How the DOFET files of 1996 to 2024 write their eight dates (issues
``formato-sem-documento`` of ``sim_obitos_fetais``).

    uv run --locked python evidence/2026-12-10-sim-dofet-datas/medir.py DOFET96.dbc ...

Every file comes from ``SIM/CID10/DOFET`` of the DATASUS server. The script writes, next
to itself:

- ``arquivos.csv``: each file with its SHA-256, bytes and records;
- ``datas.csv``: for each file and date field, whether the file has the field, the filled
  values, those that read as a whole ``ddmmaaaa`` date, those that read only as
  ``aaaammdd``, and the others with their lengths (``4:n`` is n values of 4 characters).
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import sys
from collections import Counter
from pathlib import Path

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe

HERE = Path(__file__).parent
FIELDS = [
    "dtobito", "dtatestado", "dtinvestig", "dtcadastro", "dtrecebim", "dtrecoriga",
    "dtcadinf", "dtconcaso",
]  # fmt: skip


def reads(value: str, fmt: str) -> bool:
    try:
        datetime.datetime.strptime(value, fmt)
    except ValueError:
        return False
    return len(value) == 8 and value.isdigit()


def main() -> int:
    arquivos, datas = [], []
    for arg in sys.argv[1:]:
        path = Path(arg)
        data = path.read_bytes()
        frame = dbc_bytes_to_lazyframe(data, dataset="sim_obitos_fetais").collect()
        arquivos.append([path.name, hashlib.sha256(data).hexdigest(), len(data), frame.height])
        for field in FIELDS:
            if field not in frame.columns:
                datas.append([path.name, field, False, 0, 0, 0, ""])
                continue
            values = [v.strip() for v in frame[field].fill_null("").to_list() if v.strip()]
            dmy = sum(reads(v, "%d%m%Y") for v in values)
            ymd = sum(reads(v, "%Y%m%d") and not reads(v, "%d%m%Y") for v in values)
            others = Counter(len(v) for v in values if not reads(v, "%d%m%Y"))
            others.subtract({8: ymd})
            text = " ".join(f"{k}:{n}" for k, n in sorted(others.items()) if n)
            datas.append([path.name, field, True, len(values), dmy, ymd, text])
    for name, header, lines in (
        ("arquivos.csv", ["arquivo", "sha256", "bytes", "registros"], arquivos),
        (
            "datas.csv",
            ["arquivo", "campo", "tem_campo", "preenchidos", "ddmmaaaa", "so_aaaammdd", "outros"],
            datas,
        ),
    ):
        with (HERE / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            w.writerows(lines)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
