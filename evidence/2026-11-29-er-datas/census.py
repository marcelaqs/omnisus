"""Every ER file on the server: SHA-256, the layout of DT_INTER and DT_SAIDA, and their values.

    uv run --locked python evidence/2026-11-29-er-datas/census.py census.csv

One CSV row per ``ER*.dbc`` file listed in ``SIHSUS/200801_/Dados``. For each of the two
fields: the DBF type and width, and the count of values that are blank, that read as
``yyyyMMdd`` (eight digits after trimming the right, a real date), that also read as
``ddMMyyyy``, and that are anything else, with the shape of each of those (digit 9,
letter A, space _) and its count. Also the earliest and latest ``yyyyMMdd`` date. A value
with a leading space or with spaces inside is "other": only trailing spaces are trimmed. A
file whose DBF has no such field says ``absent``. Rows are appended as files are read, and
a second run skips the files already in ``census.csv``; the last step sorts the rows.
"""

from __future__ import annotations

import asyncio
import csv
import hashlib
import re
import sys
from collections import Counter
from datetime import date

from omnisus.sources.datasus_ftp.dbc import decompress_bytes
from omnisus.sources.datasus_ftp.dbf_contract import _read_field_descriptors
from omnisus.sources.datasus_ftp.fetch import fetch_dbc_bytes
from omnisus.sources.datasus_ftp.inventory import FtpEntry, list_dir

DIRECTORY = "/dissemin/publicos/SIHSUS/200801_/Dados"
FIELDS = ("DT_INTER", "DT_SAIDA")
PARTS = ("layout", "blank", "yyyymmdd", "also_ddmmyyyy", "other", "other_shapes", "min", "max")
COLUMNS = [
    "file",
    "server_modified",
    "size_bytes",
    "sha256",
    "records",
    *(f"{f.lower()}_{p}" for f in FIELDS for p in PARTS),
]
EIGHT = re.compile(rb"\d{8}")


def as_yyyymmdd(text: str) -> date | None:
    try:
        return date(int(text[0:4]), int(text[4:6]), int(text[6:8]))
    except ValueError:
        return None


def as_ddmmyyyy(text: str) -> date | None:
    try:
        return date(int(text[4:8]), int(text[2:4]), int(text[0:2]))
    except ValueError:
        return None


def shape(raw: bytes) -> str:
    return "".join(
        "9" if chr(b).isdigit() else "A" if chr(b).isalpha() else "_" if b == 32 else "?"
        for b in raw
    )


def measure(raw_dbc: bytes) -> list[object]:
    """Records, then for each field its layout and value counts."""
    dbf = decompress_bytes(raw_dbc)
    records = int.from_bytes(dbf[4:8], "little")
    header = int.from_bytes(dbf[8:10], "little")
    length = int.from_bytes(dbf[10:12], "little")
    fields, offset = {}, 1
    for field in _read_field_descriptors(dbf):
        width = field.width + (field.decimals << 8 if field.kind == "C" else 0)
        fields[field.name] = (offset, width, field.kind)
        offset += width
    out: list[object] = [records]
    for name in FIELDS:
        if name not in fields:
            out += ["absent", "", "", "", "", "", "", ""]
            continue
        start, width, kind = fields[name]
        counts: Counter[str] = Counter()
        others: Counter[str] = Counter()
        dates: list[date] = []
        for n in range(records):
            value = dbf[header + n * length + start : header + n * length + start + width]
            trimmed = value.rstrip(b" ")
            if not trimmed:
                counts["blank"] += 1
                continue
            parsed = as_yyyymmdd(trimmed.decode("ascii")) if EIGHT.fullmatch(trimmed) else None
            if parsed is None:
                counts["other"] += 1
                others[shape(value)] += 1
                continue
            counts["yyyymmdd"] += 1
            counts["also_ddmmyyyy"] += as_ddmmyyyy(trimmed.decode("ascii")) is not None
            dates.append(parsed)
        out += [
            f"{kind}{width}",
            counts["blank"],
            counts["yyyymmdd"],
            counts["also_ddmmyyyy"],
            counts["other"],
            " ".join(f"{s}:{c}" for s, c in sorted(others.items())),
            min(dates).isoformat() if dates else "",
            max(dates).isoformat() if dates else "",
        ]
    return out


def measured_files(path: str) -> set[str]:
    """The files ``path`` already has a row for; a missing ``path`` starts with the header."""
    try:
        with open(path, newline="") as source:
            return {row["file"] for row in csv.DictReader(source)}
    except FileNotFoundError:
        append(path, COLUMNS)
        return set()


def append(path: str, row: list[object]) -> None:
    with open(path, "a", newline="") as sink:
        csv.writer(sink, lineterminator="\n").writerow(row)


async def census(path: str) -> None:
    """Append one row per file to ``path`` as it is measured; files already there are skipped."""
    done = measured_files(path)
    files = sorted(
        (
            e
            for e in list_dir(DIRECTORY).entries
            if not e.is_dir and e.name.upper().startswith("ER") and e.name not in done
        ),
        key=lambda e: e.name,
    )
    limit = asyncio.Semaphore(4)

    async def one(entry: FtpEntry) -> None:
        async with limit:
            raw = await fetch_dbc_bytes(entry, max_retries=6, backoff_seconds=5.0)
        measured = await asyncio.to_thread(measure, raw)
        modified = entry.modified.strftime("%Y-%m-%dT%H:%M")
        sha256 = hashlib.sha256(raw).hexdigest()
        append(path, [entry.name, modified, entry.size_bytes, sha256, *measured])

    await asyncio.gather(*(one(e) for e in files))


def main(path: str) -> None:
    """Run, then sort the rows by file name."""
    asyncio.run(census(path))
    with open(path, newline="") as source:
        rows = sorted(csv.DictReader(source), key=lambda row: row["file"])
    with open(path, "w", newline="") as sink:
        writer = csv.DictWriter(sink, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"files {len(rows)} records {sum(int(r['records']) for r in rows)}")


if __name__ == "__main__":
    main(sys.argv[1])
