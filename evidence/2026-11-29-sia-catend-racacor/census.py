"""Count the raw bytes of the CATEND and RACACOR fields in the files of the 2026-10-07 census.

    python census.py <census.csv of 2026-10-07> <listing.txt> <empty work directory> <out dir>

The files are the ones `evidence/2026-10-07-sia-cid-widths/census.csv` lists from 2008-01
(PA of RR, AQ of AL and AR of AL), read again as the server lists them today
(`listing.txt`, the raw FTP listing of `SIASUS/200801_/Dados/`). Each is downloaded, its
size checked against the listing, its SHA-256 taken and compared with the 2026-10-07
census, its two fields counted byte for byte as the DBF stores them, and the file
deleted. No other column is read. Writes `files.csv` (one row per file) and `values.csv`
(records and files per published value of each field).
"""

import csv
import hashlib
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from omnisus.sources.datasus_ftp.dbc import decompress_bytes

census, listing, workdir, out = (Path(a) for a in sys.argv[1:5])
BASE = "ftp://ftp.datasus.gov.br/dissemin/publicos/SIASUS/200801_/Dados/"
FIELDS = {"PA": ("PA_CATEND", "PA_RACACOR"), "AQ": ("AP_CATEND", "AP_RACACOR")}
FIELDS["AR"] = FIELDS["AQ"]


def columns(dbf):
    """Column name -> (offset in the record, width); offset 0 is the deletion flag."""
    header_length = int.from_bytes(dbf[8:10], "little")
    found, offset = {}, 1
    for start in range(32, header_length - 1, 32):
        if dbf[start] == 0x0D:
            break
        name = dbf[start : start + 11].split(b"\0")[0].decode("ascii")
        found[name] = (offset, dbf[start + 16])
        offset += dbf[start + 16]
    return found


def measure(row):
    name, listed = row["file"], LISTED[row["file"].lower()]
    path = workdir / name
    for _ in range(3):
        done = subprocess.run(["curl", "-s", "--max-time", "300", "-o", str(path), BASE + name])
        if done.returncode == 0 and path.exists() and path.stat().st_size == listed["bytes"]:
            break
    else:
        raise SystemExit(f"{name}: download failed")
    raw = path.read_bytes()
    path.unlink()
    dbf = decompress_bytes(raw)
    records = int.from_bytes(dbf[4:8], "little")
    header_length = int.from_bytes(dbf[8:10], "little")
    record_length = int.from_bytes(dbf[10:12], "little")
    sha256 = hashlib.sha256(raw).hexdigest()
    cols = columns(dbf)
    counts = {}
    for field in FIELDS[name[:2]]:
        offset, width = cols[field]
        counts[field] = Counter(
            dbf[start + offset : start + offset + width].decode("latin-1")
            for start in range(
                header_length, header_length + records * record_length, record_length
            )
        )
    file_row = {
        "file": name,
        "listed": listed["when"],
        "bytes": len(raw),
        "sha256": sha256,
        "same_as_2026_10_07": int(sha256 == row["sha256"]),
        "records": records,
    }
    return name[:2], file_row, counts


LISTED = {}
for line in listing.read_text(encoding="latin-1").splitlines():
    match = re.match(r"(\S+\s+\S+)\s+(\d+)\s+(\S+)\s*$", line)
    if match:
        LISTED[match.group(3).lower()] = {"when": match.group(1), "bytes": int(match.group(2))}
with census.open(encoding="utf-8", newline="") as handle:
    rows = [r for r in csv.DictReader(handle) if r["month"] >= "2008-01"]
records: Counter = Counter()
files: Counter = Counter()
values: dict = {}
file_rows = []
with ThreadPoolExecutor(4) as pool:
    for series, file_row, counts in pool.map(measure, rows):
        file_rows.append(file_row)
        records[series] += file_row["records"]
        files[series] += 1
        for field, counter in counts.items():
            for value, count in counter.items():
                key = (series, field, value)
                rec, fil = values.get(key, (0, 0))
                values[key] = (rec + count, fil + 1)
with (out / "files.csv").open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(file_rows[0]))
    writer.writeheader()
    writer.writerows(sorted(file_rows, key=lambda r: r["file"]))
with (out / "values.csv").open("w", encoding="utf-8", newline="") as handle:
    writer = csv.writer(handle)
    writer.writerow(["series", "field", "value", "records", "files"])
    for (series, field, value), (rec, fil) in sorted(values.items()):
        writer.writerow([series, field, repr(value), rec, fil])
print(dict(files), dict(records))
