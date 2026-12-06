"""Count text values with a leading space per column, as omnisus reads them.

uv run python evidence/2026-11-29-sinan-codigos-alinhados/medir.py TUBEBR19.dbc CHAGBR19.dbc
"""

import hashlib
import sys
from pathlib import Path

import polars as pl

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.dictionaries import load_dicionario

for arg in sys.argv[1:]:
    path = Path(arg)
    dataset = "sinan_tuberculose" if path.name.startswith("TUBE") else "sinan_chagas"
    data = path.read_bytes()
    frame = dbc_bytes_to_lazyframe(data, dataset=dataset).collect()
    d = load_dicionario(dataset)
    decoded = {f["name"] for f in d.fields if "x-decode" in f}
    print(f"## {path.name} sha256={hashlib.sha256(data).hexdigest()} rows={frame.height}")
    for col in frame.columns:
        if frame[col].dtype != pl.String:
            continue
        s = frame[col]
        n = int(s.str.starts_with(" ").sum())
        if n:
            vals = (
                frame.filter(s.str.starts_with(" "))[col].value_counts(sort=True).head(12).rows()
            )
            print(f"{col}\tdecode={col in decoded}\t{n}\t{vals}")
    if "situa_ence" in frame.columns:
        print("situa_ence", sorted(frame["situa_ence"].value_counts().rows(), key=str))
