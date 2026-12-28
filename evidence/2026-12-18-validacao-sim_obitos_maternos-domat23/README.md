# Validação do DOMAT23 para o `sim_obitos_maternos` — 2026-12-18

Primeira referência dos subconjuntos do SIM na #177. O mantenedor aprovou que
`sim_obitos_externos`, `sim_obitos_infantis` e `sim_obitos_maternos` tenham `x-analytics` com a
mesma regra de idade do `sim_obitos`, e que o DOMAT23 seja a primeira referência.

## Arquivo

| Arquivo | Escopo | Bytes | SHA-256 | Data no servidor |
| --- | --- | ---: | --- | --- |
| `SIM/CID10/DOFET/DOMAT23.dbc` | Brasil, 2023, final | 157.428 | `8d27be60f635b81d465248b814eb8549d9eb22cd0f66a970632e88e973c27e7d` | 2024-12-26T12:53 |

É o arquivo inteiro: o mesmo da fixture `tests/fixtures/dbc/sim_domat_br_2023_mini.dbc`
(`whole` em `tests/fixtures/FIXTURES.md`). Em 2026-12-18 o arquivo foi baixado de novo do
FTP do DATASUS, e o SHA-256 conferiu.

## Comando

```bash
uv run --locked python scripts/metadados/auditar_arquivos.py \
  --manifest evidence/2026-12-18-validacao-sim_obitos_maternos-domat23/manifest.json \
  --out evidence/2026-12-18-validacao-sim_obitos_maternos-domat23/audit.json
```

O caminho do manifesto (`data/fontes/sim/DOMAT23.dbc`) fica fora do Git; o script confere o
SHA-256 antes de ler. `audit.json` guarda o schema, as expressões SQL, as consultas e os
agregados, sem registro individual.

## Resultado

| Regra | Resultado nos 1.325 registros |
| --- | --- |
| Idade (`idade`) | 1.325 válidas, todas em anos, de 14 a 55; nenhum código fora da regra |
| Sexo (`sexo`) | 1.325 `female` |
| `dtobito`, `dtcadastro`, `dtrecoriga` | todas válidas |
| `dtnasc`, `dtatestado` | 1.323 válidas, 2 ausentes |
| `dtinvestig` | 954 válidas, 371 ausentes |
| `dtcadinv` | 1.234 válidas, 91 ausentes |
| `dtconinv` | 1.225 válidas, 100 ausentes |
| `dtrecebim` | 1.317 válidas, 8 ausentes |
| `dtcadinf`, `dtconcaso` | todas ausentes |

Nenhuma data inválida. Os 39 pares distintos de idade dão o mesmo resultado no SQL e no
decodificador escalar (`decode_age`). O arquivo e o Parquet temporário não mudaram durante a
leitura.

## O que falta

DOEXT23 e DOINF23 entram depois, validados no servidor pelo `validar_fonte.py` com o DOMAT23
como referência. No DOINF, conferir as unidades de idade abaixo de um ano (`0xx` a `3xx`),
como pediu o mantenedor.
