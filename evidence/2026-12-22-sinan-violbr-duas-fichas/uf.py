"""Per UF of notification, how many records fill a few marker columns (issue #360).

    uv run --locked python evidence/2026-12-22-sinan-violbr-duas-fichas/uf.py VIOLBR18.dbc ...

Writes ``uf.csv`` next to itself: per file and ``sg_uf_not``, the records and how many
fill each of the columns in ``MARKERS``. No value is written.
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

import polars as pl

from omnisus.sources.datasus_ftp import dbc
from omnisus.sources.datasus_ftp.dbf_batches import open_dbf_batches

HERE = Path(__file__).parent
MARKERS = [
    "dt_invest",
    "dt_digita",
    "sem_not",
    "enc_saude",
    "enc_tutela",
    "sex_pudor",
    "orient_sex",
]


def filled(column: str) -> pl.Expr:
    text = pl.col(column).cast(pl.String).str.strip_chars()
    return text.is_not_null() & (text != "")


def main(paths: list[str]) -> None:
    rows = []
    for path in sorted(paths, key=lambda p: Path(p).name.upper()):
        name = Path(path).name
        counts: Counter[tuple[str, str]] = Counter()
        with open_dbf_batches(
            dbc.decompress_bytes(Path(path).read_bytes()),
            encoding="latin-1",
            batch_rows=100_000,
        ) as batches:
            for batch in batches:
                frame = pl.from_arrow(batch)
                frame = frame.rename({c: c.lower() for c in frame.columns})
                grouped = frame.group_by(pl.col("sg_uf_not").cast(pl.String).alias("uf")).agg(
                    pl.len().alias("registros"), *[filled(c).sum().alias(c) for c in MARKERS]
                )
                for row in grouped.iter_rows(named=True):
                    uf = row.pop("uf")
                    counts.update({(uf, key): value for key, value in row.items()})
        for uf in sorted({key[0] for key in counts}):
            rows.append(
                {"arquivo": name, "sg_uf_not": uf}
                | {key: counts[(uf, key)] for key in ["registros", *MARKERS]}
            )
    with (HERE / "uf.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
