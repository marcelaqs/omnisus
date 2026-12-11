"""What the SIM writes in ``causamat`` (open issue ``causamat-descricao-diverge-do-cnv``).

    uv run --locked python evidence/2026-12-10-sim-causamat/medir.py DOMAT96.DBC ...

Every file comes from the DATASUS server (``SIM/CID10/DOFET`` for DOMAT and DOEXT,
``SIM/CID10/DORES`` for DOBR). For every record whose ``causamat`` is not blank the script writes, next to
itself:

- ``arquivos.csv``: each file with its SHA-256, bytes, records, the records whose
  ``causabas`` is an external cause (``V01`` to ``Y98``), whether it has the field
  ``causamat`` and the records where it is not blank;
- ``registros.csv``: one line per such record: the file, ``causamat``, ``causabas``,
  the group of ``causabas`` in the table of the Protocolos of 2013 (PDF page 15), the
  ``O93`` code that table gives that group, whether it equals ``causamat``, and whether
  ``atestado`` holds ``causamat`` and holds it after ``causabas``.

The groups are the table's: transport V01-V99 (O930), falls W00-W19 (O931), drowning
W66-W74 (O932), burns X00-X19 (O933), accidental poisoning X20-X29 and X40-X49 (O934),
medical and surgical care Y40-Y84 (O935), suicide X60-X84 (O936), homicide X85-Y09 (O937),
other accidents W20-W64, W75-W99, X30-X39 and X50-X75 (O938), undetermined intent
Y10-Y34 (O939). A ``causabas`` outside them gets the group ``fora``.
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe

HERE = Path(__file__).parent
GROUPS = [
    ("V01", "V99", "O930"),
    ("W00", "W19", "O931"),
    ("W66", "W74", "O932"),
    ("X00", "X19", "O933"),
    ("X20", "X29", "O934"),
    ("X40", "X49", "O934"),
    ("Y40", "Y84", "O935"),
    ("X60", "X84", "O936"),
    ("X85", "Y09", "O937"),
    ("W20", "W64", "O938"),
    ("W75", "W99", "O938"),
    ("X30", "X39", "O938"),
    ("X50", "X75", "O938"),
    ("Y10", "Y34", "O939"),
]


def group(causabas: str) -> str:
    cat = causabas[:3]
    for low, high, code in GROUPS:
        if low <= cat <= high:
            return code
    return "fora"


def main() -> int:
    arquivos, registros = [], []
    for arg in sys.argv[1:]:
        path = Path(arg)
        data = path.read_bytes()
        frame = dbc_bytes_to_lazyframe(data, dataset="sim_obitos").collect()
        cat = frame["causabas"].fill_null("").str.slice(0, 3)
        externa = ((cat >= "V01") & (cat <= "Y98")).sum()
        head = [path.name, hashlib.sha256(data).hexdigest(), len(data), frame.height, externa]
        if "causamat" not in frame.columns:
            arquivos.append([*head, False, 0])
            continue
        cols = [c for c in ("causabas", "causamat", "atestado") if c in frame.columns]
        rows = frame.select(cols).fill_null("").filter(frame["causamat"].fill_null("") != "")
        arquivos.append([*head, True, rows.height])
        for row in rows.iter_rows(named=True):
            mat, bas, ates = row["causamat"], row["causabas"], row.get("atestado", "")
            esperado = group(bas)
            no_atestado = mat in ates
            depois = no_atestado and bas in ates and ates.index(bas) < ates.index(mat)
            registros.append(
                [path.name, mat, bas, esperado, esperado == mat, "atestado" in row,
                 no_atestado, depois]
            )  # fmt: skip
    with (HERE / "arquivos.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["arquivo", "sha256", "bytes", "registros", "causabas_externa", "tem_campo",
             "com_causamat"]
        )  # fmt: skip
        w.writerows(arquivos)
    with (HERE / "registros.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["arquivo", "causamat", "causabas", "o93_do_grupo", "igual", "tem_atestado",
             "causamat_no_atestado", "depois_da_causabas"]
        )  # fmt: skip
        w.writerows(registros)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
