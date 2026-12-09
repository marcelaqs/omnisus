"""Compare the reviewer's own copies of the DO documents with the registered ones (#309).

    python evidence/2026-12-09-sim-copias-do/comparar.py COPY=REFERENCE [COPY=REFERENCE ...]

Each argument pairs a PDF kept by the reviewer with the registered copy it should match.
The script needs `pdfinfo` and `pdftotext` from poppler-utils. It writes, next to itself,
`comparacoes.csv`: for each pair the SHA-256, bytes, pages, CreationDate and ModDate of
both files, and the number of words that differ between their texts (`pdftotext`, split
on whitespace, compared with `difflib`). Paths are not written; only the file names given
by `--name COPY=NAME` are, so no folder of the reviewer's computer is recorded.
"""

from __future__ import annotations

import csv
import difflib
import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent


def info(path: Path) -> dict[str, str]:
    out = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, check=True)
    fields = {}
    for line in out.stdout.splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def words(path: Path) -> list[str]:
    out = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True)
    return out.stdout.split()


def differing_words(a: list[str], b: list[str]) -> int:
    matcher = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    return sum(
        max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in matcher.get_opcodes() if tag != "equal"
    )


def describe(path: Path) -> dict[str, str]:
    data = path.read_bytes()
    meta = info(path)
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": str(len(data)),
        "pages": meta.get("Pages", ""),
        "created": meta.get("CreationDate", ""),
        "modified": meta.get("ModDate", ""),
    }


def main() -> int:
    names: dict[str, str] = {}
    pairs: list[tuple[Path, Path]] = []
    args = sys.argv[1:]
    while args:
        arg = args.pop(0)
        if arg == "--name":
            copy, _, name = args.pop(0).partition("=")
            names[copy] = name
            continue
        copy, _, reference = arg.partition("=")
        pairs.append((Path(copy), Path(reference)))
    rows = []
    for copy, reference in pairs:
        mine, theirs = describe(copy), describe(reference)
        rows.append(
            {
                "copy": names.get(str(copy), copy.name),
                "copy_sha256": mine["sha256"],
                "copy_bytes": mine["bytes"],
                "copy_pages": mine["pages"],
                "copy_created": mine["created"],
                "copy_modified": mine["modified"],
                "reference_sha256": theirs["sha256"],
                "reference_bytes": theirs["bytes"],
                "reference_pages": theirs["pages"],
                "reference_modified": theirs["modified"],
                "differing_words": str(differing_words(words(copy), words(reference))),
            }
        )
    with (HERE / "comparacoes.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
