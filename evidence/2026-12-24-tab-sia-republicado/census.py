"""Compare the current SIA and SIH archives with recorded and packaged members."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src/omnisus/data/dicionarios/sources/registry.json"
CNV = ROOT / "sources/cnv"
BASELINES = {
    "SIA": "2026-11-28-tab-sia-republicado",
    "SIH": "2026-12-10-tab-sih-republicado",
}
EDITIONS = {"SIA": "sia-tab-66918dc697a1", "SIH": "sih-tab-8a58bc287031"}


def main(sia: Path, sih: Path) -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))["sources"]
    bindings = json.loads((CNV / "vinculos.json").read_text(encoding="utf-8"))["membros"]
    archives = {"SIA": sia, "SIH": sih}
    for family, path in archives.items():
        size = path.stat().st_size
        with path.open("rb") as archive:
            digest = hashlib.file_digest(archive, "sha256").hexdigest()
        edition = next(source for source in registry if source["id"] == EDITIONS[family])
        if digest != edition["sha256"] or size != edition["bytes"]:
            raise SystemExit(
                f"{family}: {size} bytes, SHA-256 {digest} do not match {edition['id']}"
            )
        print(f"{family}: {size} bytes, SHA-256 {digest}", file=sys.stderr)

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "archive",
            "member",
            "bytes",
            "sha256",
            "previous_sha256",
            "packaged_as",
            "packaged_sha256",
        ]
    )
    for family, path in archives.items():
        with ZipFile(path) as zipped:
            members = {
                info.filename: (info.file_size, hashlib.sha256(zipped.read(info)).hexdigest())
                for info in zipped.infolist()
                if not info.is_dir()
            }
        with (ROOT / "evidence" / BASELINES[family] / "members.csv").open(
            encoding="utf-8", newline=""
        ) as baseline:
            previous = {row["member"]: row["sha256"] for row in csv.DictReader(baseline)}

        source_ids = {row["id"] for row in registry if row["title"] == f"TAB_{family}.zip"}
        packaged = {
            entry["membro"]: (
                key,
                hashlib.sha256((CNV / entry.get("mesmo_que", key)).read_bytes()).hexdigest(),
            )
            for key, entry in bindings.items()
            if entry["fonte"] in source_ids
        }
        for name in sorted(members.keys() | previous.keys() | packaged.keys()):
            size, digest = members.get(name, (None, ""))
            previous_digest = previous.get(name, "")
            packaged_path, packaged_digest = packaged.get(name, ("", ""))
            if digest != previous_digest or packaged_path or name == "DBF/CBO.dbf":
                writer.writerow(
                    [family, name, size, digest, previous_digest, packaged_path, packaged_digest]
                )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
