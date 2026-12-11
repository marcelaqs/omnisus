"""How full the twelve DO columns the SIM dictionaries did not declare are, in the files
at hand (``sim_obitos`` and its subsets, before 2026-12-10).

    uv run --locked python evidence/2026-12-10-sim-colunas-nao-declaradas/medir.py DOBR2010.dbc ...

Every file comes from the DATASUS server (``SIM/CID10/DORES`` for ``DOBR``,
``SIM/CID10/DOFET`` for the others). Writes next to itself:

- ``arquivos.csv``: each file with its SHA-256, bytes and records;
- ``colunas.csv``: for each file and column it has, the DBF type, the records and the
  filled values. No value is written: ``crm`` identifies physicians.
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
    "codcart", "codmuncart", "numregcart", "dtregcart", "dtrecorig", "codbaires",
    "codbaiocor", "crm", "numerodn", "ufinform", "tpassina", "expdifdata",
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
        frame = dbc_bytes_to_lazyframe(raw, dataset="sim_obitos")
        present = [c for c in COLUMNS if c in types]
        values = frame.select(present).collect() if present else None
        records = frame.select(pl.len()).collect().item()
        files.append(
            {
                "arquivo": name,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes": len(raw),
                "registros": records,
            }
        )
        for column in present:
            text = values[column].cast(pl.String).str.strip_chars()
            filled = int((text.is_not_null() & (text != "")).sum())
            cells.append(
                {
                    "arquivo": name,
                    "campo": column,
                    "tipo": types[column],
                    "registros": records,
                    "preenchidos": filled,
                }
            )
    for out, rows in (("arquivos.csv", files), ("colunas.csv", cells)):
        with (HERE / out).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
