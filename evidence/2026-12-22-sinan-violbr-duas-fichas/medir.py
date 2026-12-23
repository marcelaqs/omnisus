"""Which of the two violence notification forms each VIOLBR record was typed from
(issue #360).

    uv run --locked python evidence/2026-12-22-sinan-violbr-duas-fichas/medir.py VIOLBR09.dbc ...

Reads the columns as the DBF declares them, with no dictionary. Writes next to itself:
``arquivos.csv`` (SHA-256, bytes, records, columns), ``preenchimento.csv`` (per file and
column, how many values are filled) and ``meses.csv`` (per file and month of ``dt_notific``,
how many records have a field only the new form has, one only the old form has, both, or
neither). No value is written.
"""

from __future__ import annotations

import csv
import hashlib
import sys
from collections import Counter
from pathlib import Path

import polars as pl

from omnisus.sources.datasus_ftp import dbc
from omnisus.sources.datasus_ftp.dbf_batches import open_dbf_batches

HERE = Path(__file__).parent
NEW_FORM = ["orient_sex", "ident_gen", "viol_motiv", "cicl_vid"]
OLD_FORM = ["classi_fin", "evolucao", "lesao_nat", "lesao_corp", "cons_suic", "enc_saude"]


def filled(column: str) -> pl.Expr:
    text = pl.col(column).cast(pl.String).str.strip_chars()
    return text.is_not_null() & (text != "")


def main(paths: list[str]) -> None:
    files, fill, months = [], [], []
    for path in sorted(paths, key=lambda p: Path(p).name.upper()):
        name = Path(path).name
        raw = Path(path).read_bytes()
        counts: Counter[str] = Counter()
        by_month: Counter[tuple[str, bool, bool]] = Counter()
        columns: list[str] = []
        records = 0
        with open_dbf_batches(
            dbc.decompress_bytes(raw), encoding="latin-1", batch_rows=100_000
        ) as batches:
            for batch in batches:
                frame = pl.from_arrow(batch)
                frame = frame.rename({c: c.lower() for c in frame.columns})
                columns = columns or frame.columns
                records += frame.height
                row = frame.select([filled(c).sum().alias(c) for c in frame.columns]).row(0)
                counts.update(dict(zip(frame.columns, row, strict=True)))
                marks = frame.select(
                    mes=pl.col("dt_notific").cast(pl.String).str.slice(0, 7),
                    nova=pl.any_horizontal([filled(c) for c in NEW_FORM]),
                    antiga=pl.any_horizontal([filled(c) for c in OLD_FORM]),
                )
                for mes, nova, antiga, n in (
                    marks.group_by("mes", "nova", "antiga").len().iter_rows()
                ):
                    by_month[(mes, nova, antiga)] += n
        files.append(
            {
                "arquivo": name,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes": len(raw),
                "registros": records,
                "colunas": len(columns),
            }
        )
        fill += [
            {"arquivo": name, "campo": c, "preenchidos": counts[c], "registros": records}
            for c in columns
        ]
        for mes in sorted({key[0] for key in by_month}):
            months.append(
                {
                    "arquivo": name,
                    "mes": mes,
                    "so_ficha_nova": by_month[(mes, True, False)],
                    "so_ficha_antiga": by_month[(mes, False, True)],
                    "as_duas": by_month[(mes, True, True)],
                    "nenhuma": by_month[(mes, False, False)],
                }
            )
    for filename, rows in (
        ("arquivos.csv", files),
        ("preenchimento.csv", fill),
        ("meses.csv", months),
    ):
        with (HERE / filename).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
