"""The same count as ``meses.csv``, by the month the record was typed (issue #360).

    uv run --locked python evidence/2026-12-22-sinan-violbr-duas-fichas/digitacao.py VIOLBR13.dbc ...

``medir.py`` counts by ``dt_notific``, the date on the paper form. This counts by
``dt_digita``, the date the form was typed into Sinan Net, and by the UF of notification.
Writes ``digitacao.csv`` next to itself: per file, ``sg_uf_not`` and month of ``dt_digita``,
the records with a field only the new form has, one only the old form has, both, or
neither. No value is written.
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
NEW_FORM = ["orient_sex", "ident_gen", "viol_motiv", "cicl_vid"]
OLD_FORM = ["classi_fin", "evolucao", "lesao_nat", "lesao_corp", "cons_suic", "enc_saude"]
KINDS = {
    (True, False): "so_ficha_nova",
    (False, True): "so_ficha_antiga",
    (True, True): "as_duas",
    (False, False): "nenhuma",
}


def filled(column: str) -> pl.Expr:
    text = pl.col(column).cast(pl.String).str.strip_chars()
    return text.is_not_null() & (text != "")


def main(paths: list[str]) -> None:
    rows = []
    for path in sorted(paths, key=lambda p: Path(p).name.upper()):
        name = Path(path).name
        counts: Counter[tuple[str, str, bool, bool]] = Counter()
        with open_dbf_batches(
            dbc.decompress_bytes(Path(path).read_bytes()),
            encoding="latin-1",
            batch_rows=100_000,
        ) as batches:
            for batch in batches:
                frame = pl.from_arrow(batch)
                frame = frame.rename({c: c.lower() for c in frame.columns})
                marks = frame.select(
                    uf=pl.col("sg_uf_not").cast(pl.String),
                    mes=pl.col("dt_digita").cast(pl.String).str.slice(0, 7).fill_null(""),
                    nova=pl.any_horizontal([filled(c) for c in NEW_FORM]),
                    antiga=pl.any_horizontal([filled(c) for c in OLD_FORM]),
                )
                for uf, mes, nova, antiga, n in (
                    marks.group_by("uf", "mes", "nova", "antiga").len().iter_rows()
                ):
                    counts[(uf, mes, nova, antiga)] += n
        for uf, mes in sorted({key[:2] for key in counts}):
            row = {"arquivo": name, "sg_uf_not": uf, "mes_digitacao": mes}
            row |= {kind: counts[(uf, mes, *key)] for key, kind in KINDS.items()}
            rows.append(row)
    with (HERE / "digitacao.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
