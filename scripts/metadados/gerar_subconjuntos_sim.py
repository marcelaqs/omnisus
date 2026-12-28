"""Escreve em DOINF, DOMAT e DOEXT a definição de `sim_obitos` de cada campo comum.

Os registros desses subconjuntos nacionais são registros do DO. Em 2018, 2019, 2022,
2023 e 2024, cada registro de residente de RR é igual, byte a byte, a um registro do
DORR do ano; em 1996, 2005, 2015 e 2017 só difere `CONTADOR`, a numeração do arquivo
(evidência em `evidence/2026-09-23-sim-subconjuntos/`). O mesmo valor tem então o
mesmo rótulo nos dois dicionários. O DOFET fica de fora: é outro registro, não cópia do DO.

Cada subconjunto tem arquivos validados próprios (`x-analytics.validated_sources`, #177):
recebe o campo inteiro e as regras do `sim_obitos` (idade, sexo, datas), e só a lista
`validated_sources` é dele.

Só os campos físicos, os que o DBF publica, são copiados: as colunas que o import acrescenta
(`gerar_colunas_lib.py`) são de cada subconjunto.

Rodar de novo não muda nada; `--check` falha se algum dicionário mudaria.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gerar_decode_cnv import DICIONARIOS, ROOT, replace_field

from omnisus.sources.datasus_ftp.library_columns import is_library_field

SUBCONJUNTOS = ("sim_obitos_infantis", "sim_obitos_maternos", "sim_obitos_externos")


def physical(fields: list[dict]) -> list[dict]:
    """The fields the DBF publishes, without the columns the import adds."""
    return [f for f in fields if not is_library_field(f)]


def regras(text: str) -> tuple[str, str, str]:
    """The `x-analytics` block, which closes the dictionary, split around `validated_sources`:
    the lines before the list, the list, and the rules after it."""
    _, sep, block = text.partition("\nx-analytics:\n")
    if not sep:
        raise ValueError("no x-analytics block")
    lines = block.splitlines(keepends=True)
    start = lines.index("  validated_sources:\n") + 1
    end = next(
        (i for i in range(start, len(lines)) if not lines[i].startswith(("  - ", "    "))),
        len(lines),
    )
    return "".join(lines[:start]), "".join(lines[start:end]), "".join(lines[end:])


def generate() -> dict[Path, str]:
    """New text of each subset dictionary, with sim_obitos' definition of every shared field
    and its rules."""
    do_text = (DICIONARIOS / "sim_obitos.yaml").read_text(encoding="utf-8")
    do_fields = {
        f["name"]: f
        for f in physical(yaml.load(do_text, Loader=yaml.CSafeLoader)["schema"]["fields"])
    }
    do_head, _, do_rules = regras(do_text)
    out = {}
    for dataset in SUBCONJUNTOS:
        path = DICIONARIOS / f"{dataset}.yaml"
        text = path.read_text(encoding="utf-8")
        raw = yaml.load(text, Loader=yaml.CSafeLoader)
        for field in physical(raw["schema"]["fields"]):
            name = field["name"]
            if name not in do_fields:
                raise ValueError(f"{dataset}.{name} is not a sim_obitos field")
            if field != do_fields[name]:
                text = replace_field(text, name, do_fields[name])
        _, sources, _ = regras(text)
        text = text.partition("\nx-analytics:\n")[0] + "\nx-analytics:\n"
        text += do_head + sources + do_rules
        out[path] = text
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="falha se algo mudaria")
    args = parser.parse_args()
    generated = generate()
    changed = [p for p, t in generated.items() if p.read_text(encoding="utf-8") != t]
    if args.check:
        for p in changed:
            print(f"desatualizado: {p.relative_to(ROOT)}")
        return 1 if changed else 0
    for p in changed:
        p.write_text(generated[p], encoding="utf-8")
    print(f"{len(changed)} dicionários atualizados")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
