"""Does a lake publication keep the staging file's row order? And at what memory and time cost?

    uv run --locked python evidence/2026-12-06-ordem-de-insercao/medir.py resultados.csv

The input is the committed fixture ``tests/fixtures/dbc/sih_sp_rr_2024_01_mini.dbc``
(``SPRR2401.dbc``, all 35,669 records, provenance in ``tests/fixtures/FIXTURES.md``), the
fixture with most records. Each CSV row records its SHA-256 and the staging file's. No fixture passes 100,000 rows, so a volume of ``k`` parts is the
same DBC given ``k`` times as the parts of one scope (``sih_servicos_profissionais``, RR,
2024-01): the rows are real, but each one repeats ``k`` times.

For each volume the scope is staged once with ``stage_raw``, the importer's own step. Then
each setting (``preserve_insertion_order`` true or false; ``threads`` DuckDB's default, 2
or 1) runs in a fresh process: ``Lake.local`` on an empty lake, with the
``OMNISUS_DUCKDB_*`` variables of the setting, and ``publish_staged``, the importer's write.
The process records the time of ``publish_staged``, its peak RSS (``ru_maxrss``) and the RSS
before it, then reads the rows back twice: ``ORDER BY rowid`` on the writer connection, and
a plain ``SELECT`` on a fresh ``LakeReader`` (DuckDB defaults). Each row is reduced to
DuckDB's ``hash`` of its staged columns, and the two sequences are compared with the
staging file's, position by position and as sorted multisets.

A swap of two blocks whose offsets differ by a multiple of 35,669 rows would not be seen,
since those rows are equal; any other change of order is.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/dbc/sih_sp_rr_2024_01_mini.dbc"
DATASET = "sih_servicos_profissionais"
PARTS = (1, 3, 6, 7, 10, 13, 14, 30, 90, 270)
SETTINGS = (  # (preserve_insertion_order, threads); None leaves DuckDB's default
    ("true", None),
    ("false", None),
    ("true", "2"),
    ("false", "2"),
    ("true", "1"),
    ("false", "1"),
)
ROUNDS = 3
COLUMNS = [
    "parts",
    "rows",
    "preserve_insertion_order",
    "threads",
    "round",
    "seconds",
    "peak_rss_mib",
    "rss_before_mib",
    "data_files",
    "rowid_positions_out_of_order",
    "select_positions_out_of_order",
    "same_rows",
    "fixture_sha256",
    "staging_sha256",
    "duckdb",
    "ducklake",
]


def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def scope():
    from omnisus.sources._base import ScopeKey

    return ScopeKey(uf="RR", ano=2024, mes=1)


def row_hashes(con: duckdb.DuckDBPyConnection, source: str, columns: list[str], order: str):
    row = ", ".join(f'"{c}"' for c in columns)
    sql = f"SELECT hash(row({row})) AS h FROM {source} {order}"
    return con.execute(sql).pl()["h"]


def payloads(parts: int):
    """The fixture as the ``parts`` listed files of one scope, in part order."""
    from omnisus.sources.datasus_ftp.datasets import resolve
    from omnisus.sources.datasus_ftp.inventory import FtpEntry

    d = resolve(DATASET)
    raw = FIXTURE.read_bytes()
    name = "SPRR2401.dbc"  # the fixture's file on the server (FIXTURES.md)
    entry = FtpEntry(
        name=name,
        path=f"{d.ftp_dir}/{name}",
        parent=d.ftp_dir,
        is_dir=False,
        size_bytes=len(raw),
        modified=datetime(2025, 2, 9, 21, 46),
    )
    return d, [(entry, raw)] * parts


def stage(parts: int, directory: Path) -> Path:
    from omnisus.sources.datasus_ftp._runner import stage_raw

    d, listed = payloads(parts)
    directory.mkdir()
    return stage_raw(d, scope(), listed, directory).path


def worker(parts: int, staging: Path, lake_dir: Path) -> dict:
    import omnisus as sus
    from omnisus.lake.publication import SourceFile
    from omnisus.sources.datasus_ftp._runner import StagedScope, parser_version, publish_staged

    d, listed = payloads(parts)
    sources = [
        SourceFile(f"ftp://ftp.datasus.gov.br{entry.path}", sha256(FIXTURE), entry.size_bytes)
        for entry, _ in listed
    ]
    staged = StagedScope(staging, sources, parser_version(d))
    target = f"ducklake:{lake_dir}/lake.ducklake"
    with sus.Lake.local(target) as lake:
        con = lake.connect()
        threads = con.execute("SELECT current_setting('threads')").fetchone()[0]
        before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        start = time.perf_counter()
        result = publish_staged(d, scope(), staged, lake, policy="append")
        seconds = time.perf_counter() - start
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        columns = [
            c
            for (c, *_) in con.execute(
                f"DESCRIBE SELECT * FROM read_parquet('{staging}')"
            ).fetchall()
        ]
        expected = row_hashes(
            con,
            f"read_parquet('{staging}', file_row_number = true)",
            columns,
            "ORDER BY file_row_number",
        )
        by_rowid = row_hashes(con, f"lake.{DATASET}", columns, "ORDER BY rowid")
    with sus.LakeReader(target) as reader:
        plain = row_hashes(reader.connect(), f"lake.{DATASET}", columns, "")
    assert result is not None and result.rows == len(expected)
    return {
        "rows": len(expected),
        "threads": threads,
        "seconds": round(seconds, 3),
        "peak_rss_mib": round(peak / 1024, 1),
        "rss_before_mib": round(before / 1024, 1),
        "data_files": sum(1 for _ in lake_dir.rglob("*.parquet")),
        "rowid_positions_out_of_order": int((by_rowid != expected).sum()),
        "select_positions_out_of_order": int((plain != expected).sum()),
        "same_rows": by_rowid.sort().equals(expected.sort())
        and plain.sort().equals(expected.sort()),
    }


def main(output: Path) -> None:
    versions = duckdb.connect()
    versions.execute("LOAD ducklake")
    ducklake = versions.execute(
        "SELECT extension_version FROM duckdb_extensions() WHERE extension_name = 'ducklake'"
    ).fetchone()[0]
    with output.open("w", newline="") as out, tempfile.TemporaryDirectory() as tmp:
        writer = csv.DictWriter(out, COLUMNS, lineterminator="\n")
        writer.writeheader()
        for parts in PARTS:
            staging = stage(parts, Path(tmp) / f"stage-{parts}")
            for round_ in range(ROUNDS):
                for preserve, threads in SETTINGS:
                    env = {
                        k: v for k, v in os.environ.items() if not k.startswith("OMNISUS_DUCKDB_")
                    }
                    env["OMNISUS_DUCKDB_PRESERVE_INSERTION_ORDER"] = preserve
                    if threads is not None:
                        env["OMNISUS_DUCKDB_THREADS"] = threads
                    lake_dir = Path(tempfile.mkdtemp(dir=tmp))
                    done = subprocess.run(
                        [
                            sys.executable,
                            __file__,
                            "--worker",
                            str(parts),
                            str(staging),
                            str(lake_dir),
                        ],
                        env=env,
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    measured = json.loads(done.stdout.strip().splitlines()[-1])
                    row = {
                        "parts": parts,
                        "preserve_insertion_order": preserve,
                        "round": round_,
                        "fixture_sha256": sha256(FIXTURE),
                        "staging_sha256": sha256(staging),
                        "duckdb": duckdb.__version__,
                        "ducklake": ducklake,
                        **measured,
                    }
                    writer.writerow(row)
                    out.flush()
                    print(row, file=sys.stderr, flush=True)
                    shutil.rmtree(lake_dir)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        print(json.dumps(worker(int(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))))
    else:
        main(Path(sys.argv[1]))
