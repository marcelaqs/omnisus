"""Cut a CSV member of a real DATASUS zip down to chosen records, as a zip.

The CSV counterpart of ``scripts/dbc_excerpt.py``, for files such as
``tbEstabelecimentoAAAAMM.csv`` in ``BASE_DE_DADOS_CNES_AAAAMM.ZIP``. The output keeps
the header line and the line of every record whose ``--where`` column holds one of the
values, byte for byte, in the order of the values (file order among records with the
same value), and stops if a value is in no record. It is zipped under the member's name
and date. Record every excerpt in
tests/fixtures/FIXTURES.md.

    uv run python scripts/csv_excerpt.py BASE_DE_DADOS_CNES_202312.ZIP OUT.ZIP \\
        --member tbEstabelecimento202312.csv --where CO_CNES=2320886,2319659 \\
        --blank NU_TELEFONE --blank NO_RAZAO_SOCIAL:TP_PFPJ=1

``--blank COLUMN`` empties a field (``""``) in every kept record, and
``--blank COLUMN:FLAG=VALUE`` only in those whose ``FLAG`` holds ``VALUE``, as in
``dbc_excerpt.py``: fixtures carry no person identifier (AGENTS.md, "Never commit").
The file is read as latin-1, ``;``-separated, one record per line with every field in
double quotes; a kept line written otherwise stops the cut rather than being rewritten.
"""

from __future__ import annotations

import argparse
import csv
import zipfile
from collections.abc import Iterable
from pathlib import Path


def _fields(line: bytes) -> list[str]:
    (fields,) = csv.reader([line.decode("latin-1").rstrip("\r\n")], delimiter=";")
    return fields


def _quoted(fields: list[str], line: bytes) -> bytes:
    """``fields`` written back as ``line`` writes them, with its line ending."""
    ending = line[len(line.rstrip(b"\r\n")) :]
    return ('"' + '";"'.join(fields) + '"').encode("latin-1") + ending


def excerpt_csv(
    lines: Iterable[bytes], column: str, values: list[str], blanks: list[str]
) -> bytes:
    """The header line and the lines of the records whose ``column`` is in ``values``, in
    the order of ``values``."""
    lines = iter(lines)
    header = next(lines)
    names = _fields(header)
    key = names.index(column)
    kept: dict[str, list[bytes]] = {value: [] for value in values}
    for line in lines:
        fields = _fields(line)
        if fields[key] not in values:
            continue
        if _quoted(fields, line) != line:
            raise ValueError(f"record {fields[key]} is not written as quoted fields")
        for blank in blanks:
            target, _, condition = blank.partition(":")
            flag, _, value = condition.partition("=")
            if not flag or fields[names.index(flag)] == value:
                fields[names.index(target)] = ""
        kept[fields[key]].append(_quoted(fields, line))
    if missing := [value for value, records in kept.items() if not records]:
        raise ValueError(f"no record with {column} {', '.join(missing)}")
    return header + b"".join(b"".join(records) for records in kept.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--member", required=True, help="the CSV's name inside the zip")
    parser.add_argument("--where", required=True, help="COLUMN=V1,V2: the records to keep")
    parser.add_argument(
        "--blank", action="append", default=[], help="COLUMN or COLUMN:FLAG=VALUE to empty"
    )
    args = parser.parse_args()
    column, _, values = args.where.partition("=")
    with zipfile.ZipFile(args.source) as zf, zf.open(args.member) as raw:
        info = zf.getinfo(args.member)
        text = excerpt_csv(raw, column, values.split(","), args.blank)
    entry = zipfile.ZipInfo(info.filename, date_time=info.date_time)
    entry.compress_type = zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(args.output, "w") as out:
        out.writestr(entry, text)
    print(f"wrote {args.output} ({text.count(b'\n') - 1} records)")


if __name__ == "__main__":
    main()
