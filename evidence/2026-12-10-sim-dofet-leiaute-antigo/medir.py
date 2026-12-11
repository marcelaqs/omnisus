"""How full the 23 columns of the 1996 and 1998 DOFET layout are (``sim_obitos_fetais``).

    uv run --locked python evidence/2026-12-10-sim-dofet-leiaute-antigo/medir.py DOFET96.dbc DOFET98.dbc

Both files come from ``SIM/CID10/DOFET`` of the DATASUS server; of the 1,011 DO files
whose headers were read on 2026-11-18 (``evidence/2026-11-18-sim-colunas-do/``), they are
the only ones with these columns. Writes next to itself:

- ``arquivos.csv``: each file with its SHA-256, bytes and records;
- ``colunas.csv``: for each file and column it has, the DBF type, the filled values and
  how many distinct values they take. No value is written.
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import polars as pl

from omnisus.sources.datasus_ftp import dbc
from omnisus.sources.datasus_ftp.dbf_batches import physical_arrow_types
from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe

HERE = Path(__file__).parent
COLUMNS = [
    "areares", "baires", "codigo", "critica", "crsocor", "crsres", "etnia", "filhmort",
    "filhvivos", "fontinfo", "instrmae", "instrpai", "instrucao", "locacid", "numexport",
    "ocupacao", "ocuppai", "pesonasc", "semangest", "tipoacid", "tipograv", "tipoparto",
    "tipoviol",
]  # fmt: skip


def main(paths: list[str]) -> None:
    files, cells = [], []
    for path in sorted(paths, key=lambda p: Path(p).name.upper()):
        raw = Path(path).read_bytes()
        name = Path(path).name
        types = {
            k.strip().lower(): str(v)
            for k, v in physical_arrow_types(dbc.decompress_bytes(raw)).items()
        }
        frame = dbc_bytes_to_lazyframe(raw, dataset="sim_obitos_fetais").collect()
        files.append(
            {
                "arquivo": name,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes": len(raw),
                "registros": frame.height,
            }
        )
        for column in [c for c in COLUMNS if c in types]:
            text = frame[column].cast(pl.String).str.strip_chars()
            filled = text.filter(text.is_not_null() & (text != ""))
            cells.append(
                {
                    "arquivo": name,
                    "campo": column,
                    "tipo": types[column],
                    "preenchidos": filled.len(),
                    "distintos": filled.n_unique(),
                }
            )
    for out, rows in (("arquivos.csv", files), ("colunas.csv", cells)):
        with (HERE / out).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
