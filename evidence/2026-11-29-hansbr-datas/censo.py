"""Every HANSBR file on the server: SHA-256 and, for each DBF date field, its values.

    uv run --locked python evidence/2026-11-29-hansbr-datas/censo.py censo.csv
    uv run --locked python evidence/2026-11-29-hansbr-datas/censo.py fixture.csv \
        tests/fixtures/dbc/sinan_hanseniase_br_2026.dbc 2026-07-06T10:59

With a DBC path and its server time, the script measures that file instead of the
server. One CSV row per (file, DBF field of type ``D``) for each ``HANSBR*.dbc`` listed in
``SINAN/DADOS/FINAIS`` and ``SINAN/DADOS/PRELIM``. The file columns are the directory,
the server time and size of the listing, the SHA-256 and the record count. The field
columns count the values that are filled (not blank), that read as ``yyyyMMdd`` (eight
digits, a real calendar date in any year from 0001 to 9999) and that are anything else,
and give the earliest and latest ``yyyyMMdd`` date. Then, against the day of the server
time (``limite``):

- ``depois`` values later than it, ``depois_ano_2100`` those with a year after 2100;
- ``depois_dia_ate_12`` the later values, year up to 2100, whose day is 12 or less;
- ``depois_troca_antes`` those of them that, read with day and month swapped, are a date
  on or before ``limite``;
- ``antes`` and ``antes_dia_ate_12`` the same split for the values on or before it.

Only counts leave the files: no value of a row is written. The files are read in memory
and not kept.
"""

from __future__ import annotations

import asyncio
import csv
import hashlib
import re
import sys
from datetime import date, datetime
from pathlib import Path

from omnisus.sources.datasus_ftp.dbc import decompress_bytes
from omnisus.sources.datasus_ftp.dbf_contract import _read_field_descriptors
from omnisus.sources.datasus_ftp.fetch import fetch_dbc_bytes
from omnisus.sources.datasus_ftp.inventory import FtpEntry, list_dir

DIRECTORIES = ("/dissemin/publicos/SINAN/DADOS/FINAIS", "/dissemin/publicos/SINAN/DADOS/PRELIM")
COUNTS = (
    "preenchidos",
    "yyyymmdd",
    "outros",
    "depois",
    "depois_ano_2100",
    "depois_dia_ate_12",
    "depois_troca_antes",
    "antes",
    "antes_dia_ate_12",
)
COLUMNS = [
    "diretorio",
    "arquivo",
    "data_servidor",
    "bytes",
    "sha256",
    "registros",
    "campo",
    "leiaute",
    *COUNTS,
    "min",
    "max",
]
EIGHT = re.compile(rb"\d{8}")


def as_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def measure(raw_dbc: bytes, limite: date) -> tuple[int, list[list[object]]]:
    """The record count and, per D field, its layout, counts, min and max."""
    dbf = decompress_bytes(raw_dbc)
    records = int.from_bytes(dbf[4:8], "little")
    header = int.from_bytes(dbf[8:10], "little")
    length = int.from_bytes(dbf[10:12], "little")
    rows, offset = [], 1
    for field in _read_field_descriptors(dbf):
        width = field.width + (field.decimals << 8 if field.kind == "C" else 0)
        start, offset = offset, offset + width
        if field.kind != "D":
            continue
        n = dict.fromkeys(COUNTS, 0)
        dates: list[date] = []
        for i in range(records):
            value = dbf[header + i * length + start : header + i * length + start + width]
            if not value.strip(b" "):
                continue
            n["preenchidos"] += 1
            text = value.decode("ascii", "replace")
            parsed = (
                as_date(int(text[0:4]), int(text[4:6]), int(text[6:8]))
                if EIGHT.fullmatch(value)
                else None
            )
            if parsed is None:
                n["outros"] += 1
                continue
            n["yyyymmdd"] += 1
            dates.append(parsed)
            if parsed <= limite:
                n["antes"] += 1
                n["antes_dia_ate_12"] += parsed.day <= 12
                continue
            n["depois"] += 1
            if parsed.year > 2100:
                n["depois_ano_2100"] += 1
                continue
            if parsed.day <= 12:
                n["depois_dia_ate_12"] += 1
                swapped = as_date(parsed.year, parsed.day, parsed.month)
                n["depois_troca_antes"] += swapped is not None and swapped <= limite
        rows.append(
            [
                field.name.lower(),
                f"D{width}",
                *n.values(),
                min(dates).isoformat() if dates else "",
                max(dates).isoformat() if dates else "",
            ]
        )
    return records, rows


async def census() -> list[list[object]]:
    entries = [
        e
        for d in DIRECTORIES
        for e in list_dir(d).entries
        if not e.is_dir and re.fullmatch(r"HANSBR\d\d\.dbc", e.name, re.IGNORECASE)
    ]
    limit = asyncio.Semaphore(4)

    async def one(entry: FtpEntry) -> list[list[object]]:
        async with limit:
            raw = await fetch_dbc_bytes(entry, max_retries=6, backoff_seconds=5.0)
        records, fields = await asyncio.to_thread(measure, raw, entry.modified.date())
        head = [
            entry.parent.rsplit("/", 1)[-1],
            entry.name,
            entry.modified.strftime("%Y-%m-%dT%H:%M"),
            entry.size_bytes,
            hashlib.sha256(raw).hexdigest(),
            records,
        ]
        return [head + f for f in fields]

    return [row for rows in await asyncio.gather(*(one(e) for e in entries)) for row in rows]


def local(path: str, modified: str) -> list[list[object]]:
    """The same rows for a file on disk, ``modified`` being its server time."""
    raw = Path(path).read_bytes()
    records, fields = measure(raw, datetime.fromisoformat(modified).date())
    head = [str(Path(path).parent), Path(path).name, modified, len(raw)]
    return [[*head, hashlib.sha256(raw).hexdigest(), records, *f] for f in fields]


def main(path: str, *dbc_and_modified: str) -> None:
    rows = local(*dbc_and_modified) if dbc_and_modified else asyncio.run(census())
    rows.sort(key=lambda r: (str(r[1]), str(r[6])))
    with open(path, "w", newline="") as sink:
        writer = csv.writer(sink, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f"arquivos {len({r[1] for r in rows})} linhas {len(rows)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
