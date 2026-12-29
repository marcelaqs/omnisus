"""Which records fill ``sex_pudor`` after the form changed (issue #360).

    uv run --locked python evidence/2026-12-22-sinan-violbr-duas-fichas/pudor.py VIOLBR19.dbc ...

Writes ``pudor.csv`` next to itself: per file, whether the record was notified in Espírito
Santo, whether it marks none of the nine named types of violence (all ``2``), the value of
``viol_outr``, of ``les_autop`` and of ``sex_pudor``, the number of records. Counts only.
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
NAMED = [
    "viol_fisic",
    "viol_psico",
    "viol_tort",
    "viol_sexu",
    "viol_traf",
    "viol_finan",
    "viol_negli",
    "viol_infan",
    "viol_legal",
]
KEYS = ["es", "nenhum_tipo_nomeado", "viol_outr", "les_autop", "sex_pudor"]


def text(column: str) -> pl.Expr:
    return pl.col(column).cast(pl.String).str.strip_chars().fill_null("")


def main(paths: list[str]) -> None:
    rows = []
    for path in sorted(paths, key=lambda p: Path(p).name.upper()):
        name = Path(path).name
        counts: Counter[tuple] = Counter()
        with open_dbf_batches(
            dbc.decompress_bytes(Path(path).read_bytes()),
            encoding="latin-1",
            batch_rows=100_000,
        ) as batches:
            for batch in batches:
                frame = pl.from_arrow(batch)
                frame = frame.rename({c: c.lower() for c in frame.columns})
                marks = frame.select(
                    es=text("sg_uf_not") == "32",
                    nenhum_tipo_nomeado=pl.all_horizontal([text(c) == "2" for c in NAMED]),
                    viol_outr=text("viol_outr"),
                    les_autop=text("les_autop"),
                    sex_pudor=text("sex_pudor"),
                )
                for *key, n in marks.group_by(KEYS).len().iter_rows():
                    counts[tuple(key)] += n
        for key in sorted(counts):
            rows.append(
                {"arquivo": name} | dict(zip(KEYS, key, strict=True)) | {"registros": counts[key]}
            )
    with (HERE / "pudor.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
