"""Count the CID fields of three whole SIA files against aux_cid10 (#175).

    uv run --locked python evidence/2026-11-29-sia-cid-ab-acf-amp/counts.py DIR \
        evidence/2026-11-29-sia-cid-ab-acf-amp/counts.csv

DIR holds ABSP2507.dbc, ACFSP2401.dbc and AMPSP2401.dbc as downloaded from
SIASUS/200801_/Dados/. For each file: its SHA-256, records, and for each CID field its
width in the DBF header, the filled rows, the rows whose value has a row in
aux_cid10.codigo of the packaged bootstrap, and every value without one.
"""

import csv
import hashlib
import io
import sys
import zipfile
from collections import Counter
from importlib.resources import files
from pathlib import Path

import polars as pl

from omnisus.sources.datasus_ftp.dbc import decompress_bytes
from omnisus.sources.datasus_ftp.dbf_contract import _read_field_descriptors
from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe

folder, out = Path(sys.argv[1]), Path(sys.argv[2])
FILES = {
    "ABSP2507.dbc": ("sia_apac_acompanhamento_bariatrica", 2025),
    "ACFSP2401.dbc": ("sia_apac_fistula_arteriovenosa", 2024),
    "AMPSP2401.dbc": ("sia_apac_acompanhamento_multiprofissional", 2024),
}
raw = (files("omnisus.data") / "auxiliares-bootstrap.zip").read_bytes()
with zipfile.ZipFile(io.BytesIO(raw)) as zf:
    cid10 = set(pl.read_parquet(io.BytesIO(zf.read("aux_cid10.parquet")))["codigo"].to_list())
rows = []
for name, (dataset, ano) in FILES.items():
    data = (folder / name).read_bytes()
    widths = {
        d.name.strip().lower(): d.width for d in _read_field_descriptors(decompress_bytes(data))
    }
    frame = dbc_bytes_to_lazyframe(data, dataset=dataset, ano=ano, uf="SP").collect()
    for field in [c for c in frame.columns if c.startswith("ap_cid")]:
        values = Counter(v for v in frame[field].to_list() if v)
        rows.append(
            {
                "file": name,
                "sha256": hashlib.sha256(data).hexdigest(),
                "records": frame.height,
                "field": field,
                "width": widths[field],
                "filled": sum(values.values()),
                "resolved": sum(n for v, n in values.items() if v in cid10),
                "without_row": " ".join(
                    f"{v}:{n}" for v, n in sorted(values.items()) if v not in cid10
                ),
            }
        )
with out.open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
