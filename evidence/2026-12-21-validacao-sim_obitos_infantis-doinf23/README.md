# Validação do DOINF23 para o `sim_obitos_infantis` — 2026-12-21

Continuação da #177: depois do DOMAT23 (`evidence/2026-12-18-validacao-sim_obitos_maternos-domat23/`),
o DOINF23 entra como arquivo validado do `sim_obitos_infantis`, com a mesma regra de idade, sexo e datas do
`sim_obitos`.

## Arquivo

| Arquivo | Escopo | Bytes | SHA-256 | Data no servidor |
| --- | --- | ---: | --- | --- |
| `SIM/CID10/DOFET/DOINF23.dbc` | Brasil, 2023, final | 3.524.627 | `8634319e3555cfd4d88f6c544160b4947ed7c69d54705fd15400d9d5a8c3b0c9` | 2024-12-19T11:55 |

Baixado do FTP do DATASUS em 2026-12-21 por marcelaqs. O SHA-256 é o mesmo
que `tests/fixtures/FIXTURES.md` registra para a fonte de `sim_doinf_br_2023_excerpt.dbc`, com a mesma data no
servidor.

## Comando

```bash
uv run --locked python scripts/metadados/auditar_arquivos.py \
  --manifest evidence/2026-12-21-validacao-sim_obitos_infantis-doinf23/manifest.json \
  --out evidence/2026-12-21-validacao-sim_obitos_infantis-doinf23/audit.json
```

O caminho do manifesto (`data/fontes/sim/DOINF23.dbc`) fica fora do Git; o script confere o
SHA-256 antes de ler. `audit.json` guarda o schema, as expressões SQL, as consultas e os
agregados, sem registro individual.

## Idade (32.017 registros)

| Idade | Unidade | Registros | Quantidade | Anos completos |
| --- | --- | ---: | --- | --- |
| `0xx` | minuto | 2.638 | 1 a 59 | 0 |
| `1xx` | hora | 4.749 | 0 a 23 | 0 |
| `2xx` | dia | 14.450 | 0 a 29 | 0 |
| `3xx` | mês | 10.179 | 0 a 11 | 0 |
| `4xx` | ano | 1 | 0 | 0 |

Todas as 32.017 idades são válidas e dão 0 ano completo. As unidades abaixo de um ano
(`0xx` a `3xx`), que o mantenedor pediu para conferir, se comportam como no `sim_obitos`:
cada uma fica na sua faixa (minutos até 59, horas até 23, dias até 29, meses até 11), e
nenhuma passa a `idade_anos_completos` maior que 0. Os 126 pares distintos de idade dão o
mesmo resultado no SQL e no decodificador escalar (`decode_age`).

## Sexo

14.198 `female`, 17.632 `male` e 187 ignorados.

## Datas

| Campo | Válidas | Ausentes | Inválidas |
| --- | ---: | ---: | ---: |
| `dtobito` | 32.017 | 0 | 0 |
| `dtnasc` | 31.856 | 161 | 0 |
| `dtatestado` | 31.963 | 54 | 0 |
| `dtinvestig` | 16.137 | 15.880 | 0 |
| `dtcadinv` | 0 | 32.017 | 0 |
| `dtconinv` | 0 | 32.017 | 0 |
| `dtcadinf` | 27.053 | 4.964 | 0 |
| `dtconcaso` | 24.809 | 7.208 | 0 |
| `dtcadastro` | 32.008 | 9 | 0 |
| `dtrecebim` | 31.932 | 85 | 0 |
| `dtrecoriga` | 32.017 | 0 | 0 |

O arquivo e o Parquet temporário não mudaram durante a leitura.
