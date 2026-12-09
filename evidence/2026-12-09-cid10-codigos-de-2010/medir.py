"""CID-10 codes the SIM writes that the aux_cid10 of the bootstrap zip does not have (#151).

    uv run --locked python evidence/2026-12-09-cid10-codigos-de-2010/medir.py DOMAT96.DBC ...

Every file comes from the DATASUS server (``SIM/CID10/DOFET`` for DOMAT, ``SIM/CID10/DORES``
for DOBR). The script reads ``causabas``, ``atestado`` (the codes of every line of the death
certificate, as the SIM writes them) and ``causamat``, splits ``atestado`` into codes and
writes, next to itself:

- ``arquivos.csv``: each file with its SHA-256, bytes and records;
  files without ``atestado`` are read from ``linhaa`` to ``linhaii``, the lines it joins;
- ``codigos.csv``: for each file, field and code that ``aux_cid10`` lacks, the records
  that hold it. A three-character code written with a trailing ``X`` (``R99X``) counts
  as the three-character code, which is how the aux_cid10 lists it;
- ``causamat.csv``: for each file, every value of ``causamat`` and its records;
- ``hiv.csv``: for each file, the records whose ``causabas`` is ``O987`` and those whose
  ``causabas`` is in ``B20`` to ``B24``.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
import sys
import zipfile
from collections import Counter
from importlib.resources import files
from pathlib import Path

import polars as pl

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe

HERE = Path(__file__).parent
CODE = re.compile(r"[A-Z][0-9]{2}[0-9X]?")


def aux_cid10() -> set[str]:
    data = (files("omnisus") / "data" / "auxiliares-bootstrap.zip").read_bytes()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        frame = pl.read_parquet(zf.read("aux_cid10.parquet"))
    return set(frame["codigo"])


def normal(code: str) -> str:
    return code[:3] if code.endswith("X") else code


def main() -> int:
    known = aux_cid10()
    arquivos, codigos, causamat, hiv = [], [], [], []
    for arg in sys.argv[1:]:
        path = Path(arg)
        data = path.read_bytes()
        frame = dbc_bytes_to_lazyframe(data, dataset="sim_obitos").collect()
        arquivos.append([path.name, hashlib.sha256(data).hexdigest(), len(data), frame.height])
        lines = [
            c
            for c in ("atestado", "linhaa", "linhab", "linhac", "linhad", "linhaii")
            if c in frame.columns
        ]
        text = pl.concat_str([pl.col(c).fill_null("") for c in lines], separator=" ")
        fields = {
            "causabas": [[v] for v in frame["causabas"].fill_null("")],
            "atestado": [CODE.findall(v) for v in frame.select(text)[:, 0]] if lines else [],
        }
        for field, per_record in fields.items():
            counts: Counter[str] = Counter()
            for found in per_record:
                counts.update({normal(c) for c in found if c} - known)
            codigos += [[path.name, field, c, n] for c, n in sorted(counts.items())]
        causabas = frame["causabas"].fill_null("")
        hiv.append(
            [path.name, (causabas == "O987").sum(), causabas.str.contains(r"^B2[0-4]").sum()]
        )
        if "causamat" in frame.columns:
            values = Counter(frame["causamat"].fill_null(""))
            causamat += [[path.name, v, n] for v, n in sorted(values.items())]
    for name, header, rows in (
        ("arquivos.csv", ["arquivo", "sha256", "bytes", "registros"], arquivos),
        ("codigos.csv", ["arquivo", "campo", "codigo", "registros"], codigos),
        ("causamat.csv", ["arquivo", "causamat", "registros"], causamat),
        ("hiv.csv", ["arquivo", "o987", "b20_b24"], hiv),
    ):
        with (HERE / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
