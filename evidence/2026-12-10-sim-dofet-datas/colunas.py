"""How full the eleven DOFET columns that the Estrutura do SIM does not list are, file by
file (issues ``fora-da-estrutura-do-sim`` of ``sim_obitos_fetais``).

    uv run --locked python evidence/2026-12-10-sim-dofet-datas/colunas.py DOFET96.dbc ...

The same 29 files as ``medir.py`` (``arquivos.csv`` has their SHA-256). Writes
``colunas.csv`` next to itself: for each file and column, whether the file has the column,
how many values are filled, how many of those read as a whole ``ddmmaaaa`` date, and how
many hold only letters and spaces. No value is written: ``medico`` holds names.
"""

from __future__ import annotations

import csv
import datetime
import re
import sys
from pathlib import Path

import polars as pl

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe

HERE = Path(__file__).parent
COLUMNS = [
    "codcart", "codmuncart", "numregcart", "dtregcart", "dtrecorig", "medico",
    "linhaa_o", "linhab_o", "linhac_o", "linhad_o", "linhaii_o",
]  # fmt: skip
FIELDS = ["tem_campo", "preenchidos", "ddmmaaaa", "so_letras"]


def whole_date(value: str) -> bool:
    if len(value) != 8 or not value.isdigit():
        return False
    try:
        datetime.datetime.strptime(value, "%d%m%Y")
    except ValueError:
        return False
    return True


def main(paths: list[str]) -> None:
    rows = []
    for path in sorted(paths, key=lambda p: Path(p).name.upper()):
        name = Path(path).name
        frame = dbc_bytes_to_lazyframe(Path(path).read_bytes(), dataset="sim_obitos_fetais")
        present = set(frame.collect_schema().names())
        values = frame.select([c for c in COLUMNS if c in present]).collect()
        for column in COLUMNS:
            if column not in present:
                rows.append(dict.fromkeys(FIELDS, 0) | {"arquivo": name, "campo": column})
                continue
            text = values[column].cast(pl.String).str.strip_chars()
            filled = [v for v in text.to_list() if v]
            rows.append(
                {
                    "arquivo": name,
                    "campo": column,
                    "tem_campo": 1,
                    "preenchidos": len(filled),
                    "ddmmaaaa": sum(whole_date(v) for v in filled),
                    "so_letras": sum(bool(re.fullmatch(r"[A-Za-z ]+", v)) for v in filled),
                }
            )
    with (HERE / "colunas.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["arquivo", "campo", *FIELDS])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
