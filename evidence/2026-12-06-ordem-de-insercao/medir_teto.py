"""The lake write under a DuckDB memory limit: does ``preserve_insertion_order`` matter there?

    uv run --locked python evidence/2026-12-06-ordem-de-insercao/medir_teto.py \\
        resultados_teto.csv sih:270:0,1,2 sih:840:0:none,2GB

Each ``fixture:parts:rounds[:memory_limits]`` argument is one volume: the committed fixture
given ``parts`` times as the parts of one scope, as in ``medir.py``, published in the
rounds listed (their numbers go to the CSV) with every setting of ``SETTINGS`` whose
memory limit is listed (all when none is; ``none`` is DuckDB's default). Rows are
appended to the CSV, so a long grid can run in several calls. ``sih`` is
``tests/fixtures/dbc/sih_sp_rr_2024_01_mini.dbc`` (``SPRR2401.dbc``, 35,669 records) staged
as ``sih_servicos_profissionais`` RR 2024-01; ``dengue`` is
``tests/fixtures/dbc/sinan_dengue_br_2017_excerpt.dbc`` (the first 5,000 records of
``DENGBR17.dbc``, in the 121-field layout of 2014-2026) staged as ``sinan_dengue``
2017, national. Provenance of both is in ``tests/fixtures/FIXTURES.md``.

Each volume is staged once with ``stage_raw``, in a fresh process whose time and peak RSS
are recorded: the reader's share of an import. With ``MEDIR_STAGING`` set to a folder, the
staging file is kept there and reused by later calls. Then, for every round, each setting of
``SETTINGS`` publishes it with ``publish_staged`` in a fresh process on an empty lake, with
the ``OMNISUS_DUCKDB_*`` variables of the setting and its own working directory, where an
in-memory DuckDB puts its ``.tmp`` spill directory. While ``publish_staged`` runs, a
thread samples the bytes in that directory every 10 ms; the peak RSS is ``ru_maxrss``. A DuckDB error
is recorded with its text and the round goes on. On success the rows are read back on a
fresh ``LakeReader`` (DuckDB defaults, so the check does not depend on the setting) and
compared with the staging file as in ``medir.py``; the data files are counted and their
bytes summed.
"""

from __future__ import annotations

import contextlib
import csv
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

import duckdb

from medir import ROOT, row_hashes, sha256

FIXTURES = {  # name -> (fixture, dataset, file on the server, its listed date, scope)
    "sih": (
        "tests/fixtures/dbc/sih_sp_rr_2024_01_mini.dbc",
        "sih_servicos_profissionais",
        "SPRR2401.dbc",
        datetime(2025, 2, 9, 21, 46),
        {"uf": "RR", "ano": 2024, "mes": 1},
    ),
    "dengue": (
        "tests/fixtures/dbc/sinan_dengue_br_2017_excerpt.dbc",
        "sinan_dengue",
        "DENGBR17.dbc",
        datetime(2026, 5, 12, 15, 32),
        {"uf": None, "ano": 2017},
    ),
}
MEMORY_LIMITS = (None, "2GB", "1GB", "500MB")  # None leaves DuckDB's default
SETTINGS = [  # (memory_limit, threads, preserve_insertion_order)
    (memory, threads, preserve)
    for memory in MEMORY_LIMITS
    for threads in (None, "1")
    for preserve in ("true", "false")
]
COLUMNS = [
    "fixture",
    "parts",
    "rows",
    "memory_limit",
    "memory_limit_setting",
    "threads",
    "preserve_insertion_order",
    "round",
    "outcome",
    "error",
    "seconds",
    "peak_rss_mib",
    "rss_before_mib",
    "peak_temp_mib",
    "data_files",
    "data_mib",
    "rowid_positions_out_of_order",
    "select_positions_out_of_order",
    "same_rows",
    "stage_seconds",
    "stage_peak_rss_mib",
    "fixture_sha256",
    "staging_sha256",
    "duckdb",
    "ducklake",
]


def payloads(fixture: str, parts: int):
    """The fixture as the ``parts`` listed files of one scope, and the scope."""
    from omnisus.sources._base import ScopeKey
    from omnisus.sources.datasus_ftp.datasets import resolve
    from omnisus.sources.datasus_ftp.inventory import FtpEntry

    path, dataset, name, modified, scope = FIXTURES[fixture]
    d = resolve(dataset)
    raw = (ROOT / path).read_bytes()
    entry = FtpEntry(
        name=name,
        path=f"{d.ftp_dir}/{name}",
        parent=d.ftp_dir,
        is_dir=False,
        size_bytes=len(raw),
        modified=modified,
    )
    return d, ScopeKey(**scope), [(entry, raw)] * parts


def stage(fixture: str, parts: int, directory: Path) -> dict:
    from omnisus.sources.datasus_ftp._runner import stage_raw

    d, scope, listed = payloads(fixture, parts)
    directory.mkdir()
    start = time.perf_counter()
    path = stage_raw(d, scope, listed, directory).path
    return {
        "staging": str(path),
        "rows": duckdb.sql(f"SELECT count(*) FROM read_parquet('{path}')").fetchone()[0],
        "stage_seconds": round(time.perf_counter() - start, 3),
        "stage_peak_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
    }


class Sampler(threading.Thread):
    """Peak bytes under ``spill``, DuckDB's temporary directory, sampled every 10 ms."""

    def __init__(self, spill: Path) -> None:
        super().__init__(daemon=True)
        self.spill = spill
        self.peak_temp = 0
        self.done = threading.Event()

    def run(self) -> None:
        while not self.done.wait(0.01):
            size = 0
            for folder, _, files in os.walk(self.spill):
                for file in files:
                    with contextlib.suppress(FileNotFoundError):  # DuckDB removed it
                        size += os.stat(os.path.join(folder, file)).st_size
            self.peak_temp = max(self.peak_temp, size)


def worker(fixture: str, parts: int, staging: Path, lake_dir: Path) -> dict:
    import omnisus as sus
    from omnisus.lake.publication import SourceFile
    from omnisus.sources.datasus_ftp._runner import StagedScope, parser_version, publish_staged

    d, scope, listed = payloads(fixture, parts)
    digest = sha256(ROOT / FIXTURES[fixture][0])
    sources = [
        SourceFile(f"ftp://ftp.datasus.gov.br{entry.path}", digest, entry.size_bytes)
        for entry, _ in listed
    ]
    staged = StagedScope(staging, sources, parser_version(d))
    target = f"ducklake:{lake_dir}/lake.ducklake"
    measured: dict = {"outcome": "ok", "error": ""}
    with sus.Lake.local(target) as lake:
        con = lake.connect()
        memory, threads, spill = con.execute(
            "SELECT current_setting('memory_limit'), current_setting('threads'), "
            "current_setting('temp_directory')"
        ).fetchone()
        sampler = Sampler(Path(spill).resolve())
        before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        sampler.start()
        start = time.perf_counter()
        try:
            publish_staged(d, scope, staged, lake, policy="append")
        except duckdb.Error as error:
            measured = {"outcome": "error", "error": str(error).splitlines()[0]}
        seconds = time.perf_counter() - start
        sampler.done.set()
        sampler.join()
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    measured |= {
        "memory_limit_setting": memory,
        "threads": threads,
        "seconds": round(seconds, 3),
        "peak_rss_mib": round(peak / 1024, 1),
        "rss_before_mib": round(before / 1024, 1),
        "peak_temp_mib": round(sampler.peak_temp / 2**20, 1),
    }
    files = list(lake_dir.rglob("*.parquet"))
    measured["data_files"] = len(files)
    measured["data_mib"] = round(sum(f.stat().st_size for f in files) / 2**20, 1)
    if measured["outcome"] != "ok":
        return measured
    with sus.LakeReader(target) as reader:
        con = reader.connect()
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
        table = f"lake.{d.name}"
        by_rowid = row_hashes(con, table, columns, "ORDER BY rowid")
        plain = row_hashes(con, table, columns, "")
    return measured | {
        "rows": len(expected),
        "rowid_positions_out_of_order": int((by_rowid != expected).sum()),
        "select_positions_out_of_order": int((plain != expected).sum()),
        "same_rows": by_rowid.sort().equals(expected.sort())
        and plain.sort().equals(expected.sort()),
    }


def run(*args: str, env: dict | None = None, cwd: Path | None = None) -> dict:
    done = subprocess.run(
        [sys.executable, __file__, *args],
        env=env,
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:  # killed, or an error that is not DuckDB's
        return {"outcome": f"exit {done.returncode}", "error": done.stderr.strip()[-300:]}
    return json.loads(done.stdout.strip().splitlines()[-1])


def staging_of(fixture: str, parts: str, tmp: Path) -> dict:
    """Stage the volume in a fresh process, or reuse it from ``$MEDIR_STAGING``.

    A volume of hundreds of parts takes minutes to stage; with ``MEDIR_STAGING`` set,
    calls that split a grid stage it once. The CSV records the staging file's SHA-256.
    """
    keep = os.environ.get("MEDIR_STAGING")
    folder = (Path(keep) if keep else tmp) / f"stage-{fixture}-{parts}"
    record = folder.with_suffix(".json")
    if not record.exists():
        record.write_text(json.dumps(run("--stage", fixture, parts, str(folder))))
    return json.loads(record.read_text())


def main(output: Path, volumes: list[str]) -> None:
    versions = duckdb.connect()
    versions.execute("LOAD ducklake")
    ducklake = versions.execute(
        "SELECT extension_version FROM duckdb_extensions() WHERE extension_name = 'ducklake'"
    ).fetchone()[0]
    new = not output.exists() or output.stat().st_size == 0
    with output.open("a", newline="") as out:
        writer = csv.DictWriter(out, COLUMNS, lineterminator="\n")
        if new:
            writer.writeheader()
        for volume in volumes:
            fixture, parts, rounds, *limits = volume.split(":")
            chosen = [
                (memory, threads, preserve)
                for memory, threads, preserve in SETTINGS
                if not limits or (memory or "none") in limits[0].split(",")
            ]
            with tempfile.TemporaryDirectory() as tmp:
                staged = staging_of(fixture, parts, Path(tmp))
                staging = Path(staged.pop("staging"))
                common = {
                    "fixture": fixture,
                    "parts": int(parts),
                    "fixture_sha256": sha256(ROOT / FIXTURES[fixture][0]),
                    "staging_sha256": sha256(staging),
                    "duckdb": duckdb.__version__,
                    "ducklake": ducklake,
                    **staged,
                }
                for round_ in map(int, rounds.split(",")):
                    for memory, threads, preserve in chosen:
                        env = {
                            k: v
                            for k, v in os.environ.items()
                            if not k.startswith("OMNISUS_DUCKDB_")
                        }
                        env["OMNISUS_DUCKDB_PRESERVE_INSERTION_ORDER"] = preserve
                        if memory is not None:
                            env["OMNISUS_DUCKDB_MEMORY_LIMIT"] = memory
                        if threads is not None:
                            env["OMNISUS_DUCKDB_THREADS"] = threads
                        work = Path(tempfile.mkdtemp(dir=tmp))
                        lake_dir = work / "lake"
                        measured = run(
                            "--worker",
                            fixture,
                            parts,
                            str(staging),
                            str(lake_dir),
                            env=env,
                            cwd=work,
                        )
                        row = common | {
                            "memory_limit": memory or "",
                            "preserve_insertion_order": preserve,
                            "round": round_,
                            "threads": threads or "",
                            **measured,
                        }
                        writer.writerow(row)
                        out.flush()
                        print(row, file=sys.stderr, flush=True)
                        shutil.rmtree(work)


if __name__ == "__main__":
    if sys.argv[1] == "--stage":
        print(json.dumps(stage(sys.argv[2], int(sys.argv[3]), Path(sys.argv[4]))))
    elif sys.argv[1] == "--worker":
        found = worker(sys.argv[2], int(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]))
        print(json.dumps(found))
    else:
        main(Path(sys.argv[1]), sys.argv[2:])
