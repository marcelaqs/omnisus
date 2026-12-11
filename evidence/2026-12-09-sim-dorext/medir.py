"""Who the deaths of DOREXT21 and DOEXT21 are: residence, cause and overlap (D10 of #309).

    uv run --locked python evidence/2026-12-09-sim-dorext/medir.py DOREXT21.dbc DOEXT21.dbc

Both files come from `SIM/CID10/DOFET` on the DATASUS server. The script writes, next to
itself, `contagens.csv`: for each file its SHA-256, records, records whose `codmunres`
starts with `90` (residence abroad), records whose `causabas` is in chapter XX of the
CID-10 (`V01` to `Y98`, letters V, W, X and Y) and records that the other file also holds,
matched on `dtobito`, `dtnasc`, `sexo`, `causabas` and `codmunocor`.
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe

HERE = Path(__file__).parent
KEY = ("dtobito", "dtnasc", "sexo", "causabas", "codmunocor")


def main() -> int:
    read = {}
    for arg in sys.argv[1:3]:
        path = Path(arg)
        data = path.read_bytes()
        frame = dbc_bytes_to_lazyframe(data, dataset="sim_obitos").collect()
        read[path.name] = (hashlib.sha256(data).hexdigest(), frame)
    keys = {
        name: set(frame.select(KEY).fill_null("").iter_rows()) for name, (_, frame) in read.items()
    }
    rows = []
    for name, (sha256, frame) in read.items():
        (other,) = [k for n, k in keys.items() if n != name]
        rows.append(
            [
                name,
                sha256,
                frame.height,
                sum(str(v or "").startswith("90") for v in frame["codmunres"].to_list()),
                sum(str(v or "")[:1] in {"V", "W", "X", "Y"} for v in frame["causabas"].to_list()),
                sum(k in other for k in frame.select(KEY).fill_null("").iter_rows()),
            ]
        )
    with (HERE / "contagens.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "file",
                "sha256",
                "records",
                "residentes_no_exterior",
                "causa_externa",
                "tambem_no_outro",
            ]
        )
        writer.writerows(rows)
    print(f"{len(rows)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
