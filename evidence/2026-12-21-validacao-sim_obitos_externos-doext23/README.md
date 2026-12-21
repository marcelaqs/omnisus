# Validação do DOEXT23 para o `sim_obitos_externos` — 2026-12-21

Continuação da #177: depois do DOMAT23 (`evidence/2026-12-18-validacao-sim_obitos_maternos-domat23/`),
o DOEXT23 entra como arquivo validado do `sim_obitos_externos`, com a mesma regra de idade, sexo e datas do
`sim_obitos`.

## Arquivo

| Arquivo | Escopo | Bytes | SHA-256 | Data no servidor |
| --- | --- | ---: | --- | --- |
| `SIM/CID10/DOFET/DOEXT23.dbc` | Brasil, 2023, final | 13.990.015 | `a201fd5911c38e482760452644e4b9b13ebf0e090fd2acbe2e6dd9d1c4525b92` | 2024-12-19T15:36 |

Baixado do FTP do DATASUS em 2026-12-21 por marcelaqs. O SHA-256 é o mesmo
que `tests/fixtures/FIXTURES.md` registra para a fonte de `sim_doext_br_2023_excerpt.dbc`, com a mesma data no
servidor.

## Comando

```bash
uv run --locked python scripts/metadados/auditar_arquivos.py \
  --manifest evidence/2026-12-21-validacao-sim_obitos_externos-doext23/manifest.json \
  --out evidence/2026-12-21-validacao-sim_obitos_externos-doext23/audit.json
```

O caminho do manifesto (`data/fontes/sim/DOEXT23.dbc`) fica fora do Git; o script confere o
SHA-256 antes de ler. `audit.json` guarda o schema, as expressões SQL, as consultas e os
agregados, sem registro individual.

## Idade (154.199 registros)

| Idade | Unidade | Registros | Quantidade | Anos completos |
| --- | --- | ---: | --- | --- |
| `0xx` | minuto | 16 | 1 a 47 | 0 |
| `1xx` | hora | 17 | 0 a 23 | 0 |
| `2xx` | dia | 170 | 0 a 29 | 0 |
| `3xx` | mês | 957 | 1 a 11 | 0 |
| `4xx` | ano | 151.619 | 0 a 99 | 0 a 99 |
| `5xx` | ano | 384 | 100 a 123 | 100 a 123 |
| `9xx` | — | 1.036 | ignorada | — |

153.163 idades válidas e 1.036 ignoradas (código `9xx`); nenhum código fora da regra. Os
174 pares distintos de idade dão o mesmo resultado no SQL e no decodificador escalar
(`decode_age`).

## Sexo

33.187 `female`, 120.843 `male` e 169 ignorados.

## Datas

| Campo | Válidas | Ausentes | Inválidas |
| --- | ---: | ---: | ---: |
| `dtobito` | 154.199 | 0 | 0 |
| `dtnasc` | 152.887 | 1.312 | 0 |
| `dtatestado` | 153.913 | 286 | 0 |
| `dtinvestig` | 46.268 | 107.931 | 0 |
| `dtcadinv` | 10.591 | 143.608 | 0 |
| `dtconinv` | 10.507 | 143.692 | 0 |
| `dtcadinf` | 1.584 | 152.615 | 0 |
| `dtconcaso` | 1.507 | 152.692 | 0 |
| `dtcadastro` | 154.164 | 35 | 0 |
| `dtrecebim` | 153.903 | 296 | 0 |
| `dtrecoriga` | 154.199 | 0 | 0 |

O arquivo e o Parquet temporário não mudaram durante a leitura.
