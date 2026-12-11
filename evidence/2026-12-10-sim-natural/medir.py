"""What the SIM writes in ``natural`` (open issue ``natural-descricao-diverge-do-tamanho``).

    uv run --locked python evidence/2026-12-10-sim-natural/medir.py OBITOS_CID10_TAB.zip DOMAT96.DBC ...

The first argument is ``OBITOS_CID10_TAB.zip`` (``SIM/CID10/TAB``, registered as
``sim-tab-bb1c9f02668e``), whose ``Obito_1996_CID10.def`` binds NATURAL to
``tabdo/NAT1213.CNV``. The other arguments are SIM files of the DATASUS server
(``SIM/CID10/DOFET`` for DOMAT, ``SIM/CID10/DORES`` for DOBR). The script writes, next to
itself:

- ``arquivos.csv``: each file read, the zip included, with its SHA-256, bytes and records;
- ``classes.csv``: for each SIM file, the records of each class of ``natural``:
  ``branco``; ``800`` (``BRASIL - UF IGN`` in the CNV); ``uf`` (a code the CNV labels with
  a state, ``811`` to ``853``); ``pais`` (another code the CNV lists by itself); ``outro``
  (any other value, which only the CNV's ``000-999`` range labels ``IGNORADO``);
- ``uf.csv``: for the records of class ``uf`` with ``codmunnatu`` filled, how many have
  the last two digits of ``natural`` equal to the first two of ``codmunnatu``, the code
  of the state in the IBGE municipality code;
- ``outros.csv``: for each SIM file, every value of class ``outro`` and its records.
"""

from __future__ import annotations

import csv
import hashlib
import sys
import zipfile
from collections import Counter
from pathlib import Path

from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.cnv import parse_cnv

HERE = Path(__file__).parent
MEMBER = "OBITOS_CID10_TAB/tabdo/NAT1213.CNV"


def classes(cnv: str) -> tuple[set[str], set[str]]:
    """The codes the CNV labels with a state, and the other codes it lists by itself."""
    lines = parse_cnv(cnv)
    listed = {c.strip() for line in lines for c in line.codes if c.strip()}
    states = {c for c in listed if c.isdigit() and len(c) == 3 and "811" <= c <= "853"}
    return states, listed - states - {"800"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    tab = Path(sys.argv[1])
    data = tab.read_bytes()
    with zipfile.ZipFile(tab) as zf:
        states, countries = classes(zf.read(MEMBER).decode("latin-1"))
    arquivos = [[tab.name, sha(data), len(data), ""]]
    rows, uf, outros = [], [], []
    for arg in sys.argv[2:]:
        path = Path(arg)
        data = path.read_bytes()
        frame = dbc_bytes_to_lazyframe(data, dataset="sim_obitos").collect()
        arquivos.append([path.name, sha(data), len(data), frame.height])
        natural = frame["natural"].fill_null("").str.strip_chars()
        mun = (
            frame["codmunnatu"].fill_null("").str.strip_chars()
            if "codmunnatu" in frame.columns
            else natural.map_elements(lambda _: "", return_dtype=natural.dtype)
        )
        counts: Counter[str] = Counter()
        others: Counter[str] = Counter()
        same = filled = 0
        for nat, cod in zip(natural, mun, strict=True):
            if nat == "":
                counts["branco"] += 1
            elif nat == "800":
                counts["800"] += 1
            elif nat in states:
                counts["uf"] += 1
                if cod:
                    filled += 1
                    same += nat[1:] == cod[:2]
            elif nat in countries:
                counts["pais"] += 1
            else:
                counts["outro"] += 1
                others[nat] += 1
        rows += [[path.name, k, counts[k]] for k in ("branco", "800", "uf", "pais", "outro")]
        uf.append([path.name, counts["uf"], filled, same])
        outros += [[path.name, v, n] for v, n in sorted(others.items())]
    for name, header, lines in (
        ("arquivos.csv", ["arquivo", "sha256", "bytes", "registros"], arquivos),
        ("classes.csv", ["arquivo", "classe", "registros"], rows),
        ("uf.csv", ["arquivo", "uf", "com_codmunnatu", "mesma_uf"], uf),
        ("outros.csv", ["arquivo", "natural", "registros"], outros),
    ):
        with (HERE / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            w.writerows(lines)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
