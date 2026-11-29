"""SHA-256 of the CNVs of decision 5 of issue #12 in the three RD packages of 1992-2007.

Usage: python -I members.py TAB_SIH_199201-199712.zip TAB_SIH_199801-200307.zip \
    TAB_SIH_200308-200712.zip > members.csv

Stops if a zip does not have the SHA-256 the registry records for it.
"""

import csv
import hashlib
import sys
import zipfile
from pathlib import Path

ZIPS = {
    "TAB_SIH_199201-199712.zip": "b433310785e08b5d2d0c5a438f495ac6b2af9a10d86d8741a3252bc268b1ff88",
    "TAB_SIH_199801-200307.zip": "171271844c06ec66e2ed0c0abd2ef18f0d67c652e8d9b58d7f0f10d9bf269656",
    "TAB_SIH_200308-200712.zip": "80582969071fdd2b9008e9121e3052e1705d8a0e9c456d153b13655c787966cd",
}
MEMBERS = [
    "AUTORIZ.CNV",
    "CARINT.CNV",
    "CARINT1D.CNV",
    "COBRANCA.CNV",
    "COBRDET.CNV",
    "COBRDETS.CNV",
    "ESPECIAL.CNV",
    "ESPECIAL1D.CNV",
    "IDADEBAS.CNV",
    "MARCAUTI.CNV",
]

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["zip", "zip_sha256", "member", "bytes", "sha256"])
for arg in sys.argv[1:]:
    path = Path(arg)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if ZIPS.get(path.name) != digest:
        sys.exit(f"{path.name}: SHA-256 {digest} is not the registered one")
    with zipfile.ZipFile(path) as zf:
        by_name = {i.filename.rsplit("/", 1)[-1].upper(): i for i in zf.infolist()}
        for member in MEMBERS:
            info = by_name.get(member)
            if info is None:
                continue
            data = zf.read(info)
            out.writerow([path.name, digest, member, len(data), hashlib.sha256(data).hexdigest()])
