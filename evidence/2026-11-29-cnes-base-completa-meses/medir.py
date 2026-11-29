"""Counts of `tbEstabelecimento` in months of the full CNES base. Only counts leave the files.

Usage: uv run --locked python evidence/2026-11-29-cnes-base-completa-meses/medir.py OUT ZIP...
Each ZIP is a `BASE_DE_DADOS_CNES_AAAAMM.ZIP` of `ftp://ftp.datasus.gov.br/cnes/`; OUT is
the JSON written.

For each file: the SHA-256 of the ZIP and of the `tbEstabelecimentoAAAAMM.csv` member, the
CSV header, the bytes of the member by range (to tell latin-1 from cp1252 and UTF-8), the
values of `TP_PFPJ` with their counts, and the `TP_PFPJ` 3 rows with a valid CPF in
`NO_RAZAO_SOCIAL` or `NO_FANTASIA` by `CO_NATUREZA_JUR`, by column and by the shape of the
match (each digit written `d`). A CPF is what `_contains_cpf` of the importer accepts. A
"loose" match is a run of 10 or 11 digits, separated or not by space, dot, dash or slash,
that is a valid CPF (with a 0 in front when it has 10 digits) and that `_contains_cpf`
does not accept: it measures whether a month writes a CPF in a form the rule misses.
`read_base` is the importer run on the file. No name, CPF or code of an establishment is
written.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import struct
import sys
import zipfile
import zlib
from collections import Counter
from pathlib import Path

from omnisus.sources.cnes.importers.master import _CPF, _contains_cpf
from omnisus.sources.cnes.importers.master_ftp import read_base

_LOOSE = re.compile(r"(?<!\d)\d(?:[ ./-]?\d){9,10}(?!\d)")
_NAMES = ("NO_RAZAO_SOCIAL", "NO_FANTASIA")


def _sha256(data: bytes | Path) -> str:
    digest = hashlib.sha256()
    if isinstance(data, bytes):
        digest.update(data)
        return digest.hexdigest()
    with data.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _valid(digits: str) -> bool:
    d = [int(c) for c in digits]
    if len(d) != 11 or len(set(d)) == 1:
        return False
    return all(sum(d[i] * (n + 1 - i) for i in range(n)) * 10 % 11 % 10 == d[n] for n in (9, 10))


def _shapes(text: str) -> list[str]:
    """The shape of each match `_contains_cpf` accepts in `text`."""
    return [re.sub(r"\d", "d", match) for match in _CPF.findall(text) if _contains_cpf(match)]


def _loose(text: str) -> bool:
    for match in _LOOSE.findall(text):
        digits = re.sub(r"\D", "", match)
        if _valid(digits if len(digits) == 11 else "0" + digits):
            return True
    return False


def _from_local_header(data: bytes, wanted: str) -> tuple[str, bytes]:
    """The member `wanted` read from its local header, for a ZIP with no central directory.

    The member is deflated and followed by a data descriptor (general purpose flag bit 3);
    the bytes come back only if their CRC-32 and both sizes match the descriptor.
    """
    pos = 0
    while (pos := data.find(b"PK\x03\x04", pos)) != -1:
        flag, method = struct.unpack("<HH", data[pos + 6 : pos + 10])
        name_len, extra_len = struct.unpack("<HH", data[pos + 26 : pos + 30])
        name = data[pos + 30 : pos + 30 + name_len].decode("latin-1")
        if Path(name).name.lower() == wanted and method == 8 and flag & 0x08:
            start = pos + 30 + name_len + extra_len
            inflater = zlib.decompressobj(-15)
            raw = inflater.decompress(data[start:]) + inflater.flush()
            used = len(data) - start - len(inflater.unused_data)
            descriptor = data[start + used : start + used + 16]
            if descriptor[:4] == b"PK\x07\x08":
                descriptor = descriptor[4:]
            crc, csize, usize = struct.unpack("<III", descriptor[:12])
            if (crc, csize, usize) != (zlib.crc32(raw), used, len(raw)):
                raise ValueError(f"{name}: data descriptor does not match the bytes")
            return name, raw
        pos += 4
    raise ValueError(f"no local header for {wanted}")


def measure(zip_path: Path) -> dict:
    competencia = re.search(r"(\d{6})\.ZIP$", zip_path.name, re.IGNORECASE).group(1)
    wanted = f"tbestabelecimento{competencia}.csv"
    data = zip_path.read_bytes()
    zip_error = None
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            (member,) = [m for m in zf.namelist() if Path(m).name.lower() == wanted]
            raw = zf.read(member)
    except zipfile.BadZipFile as exc:
        zip_error = str(exc)
        member, raw = _from_local_header(data, wanted)
    zero_tail = len(data) - len(data.rstrip(b"\0"))
    bytes_by_range = Counter(
        "0x00-0x7F" if b < 0x80 else "0x80-0x9F" if b < 0xA0 else "0xA0-0xFF" for b in raw
    )
    try:
        raw.decode("utf-8")
        utf8 = True
    except UnicodeDecodeError:
        utf8 = False
    reader = csv.DictReader(io.StringIO(raw.decode("latin-1"), newline=""), delimiter=";")
    header = list(reader.fieldnames or [])
    rows = 0
    tp_pfpj: Counter[str] = Counter()
    pj_natureza: Counter[str] = Counter()
    cpf_natureza: Counter[str] = Counter()
    cpf_column: Counter[str] = Counter()
    cpf_shape: Counter[str] = Counter()
    loose_natureza: Counter[str] = Counter()
    non_ascii_names = 0
    codes: Counter[str] = Counter()
    without_names = 0
    for row in reader:
        rows += 1
        codes[row["CO_CNES"].strip()] += 1
        value = row["TP_PFPJ"].strip()
        tp_pfpj[value] += 1
        names = {column: row[column] or "" for column in _NAMES}
        if not any(text.strip() for text in names.values()):
            without_names += 1
        if value != "3":
            continue
        natureza = (row.get("CO_NATUREZA_JUR") or "").strip()
        pj_natureza[natureza] += 1
        if any(not text.isascii() for text in names.values()):
            non_ascii_names += 1
        with_cpf = [column for column, text in names.items() if _contains_cpf(text)]
        if with_cpf:
            cpf_natureza[natureza] += 1
            cpf_column.update(with_cpf)
            for text in names.values():
                cpf_shape.update(_shapes(text))
        elif any(_loose(text) for text in names.values()):
            loose_natureza[natureza] += 1
    try:
        records, sem_nome_publico = read_base(zip_path, competencia)
        imported: dict = {
            "registros": len(records),
            "codigos_sem_nome_publico": len(sem_nome_publico),
        }
    except (ValueError, zipfile.BadZipFile) as exc:  # a message may hold a code: words only
        imported = {"erro": f"{type(exc).__name__}: {re.sub(r'[0-9]', '', str(exc)).strip()}"}
    return {
        "arquivo": zip_path.name,
        "bytes": len(data),
        "sha256": _sha256(data),
        "bytes_zero_no_fim": zero_tail,
        "zip_erro": zip_error,
        "membro": member,
        "membro_bytes": len(raw),
        "membro_sha256": _sha256(raw),
        "membro_utf8": utf8,
        "membro_bytes_por_faixa": dict(sorted(bytes_by_range.items())),
        "colunas": header,
        "linhas": rows,
        "linhas_sem_nenhum_nome": without_names,
        "co_cnes_repetidos": sum(1 for n in codes.values() if n > 1),
        "tp_pfpj": dict(sorted(tp_pfpj.items())),
        "pj_com_byte_nao_ascii_em_nome": non_ascii_names,
        "pj_com_cpf": sum(cpf_natureza.values()),
        "pj_com_cpf_por_natureza": {
            k: {"com_cpf": n, "pj_da_natureza": pj_natureza[k]}
            for k, n in sorted(cpf_natureza.items())
        },
        "pj_com_cpf_por_coluna": dict(sorted(cpf_column.items())),
        "cpf_por_forma": dict(cpf_shape.most_common()),
        "pj_com_cpf_so_na_regra_frouxa_por_natureza": dict(sorted(loose_natureza.items())),
        "read_base": imported,
    }


def main() -> None:
    out = Path(sys.argv[1])
    result = [measure(Path(p)) for p in sys.argv[2:]]
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
