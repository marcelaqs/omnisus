# A gravação no lake mantém a ordem das linhas? (#147)

Relato a verificar: a ordem de inserção já se perde em escopos com mais de 100.000
linhas quando `threads` > 1, mesmo com `preserve_insertion_order=true`. O experimento
usa o caminho real de escrita: `stage_raw` grava o Parquet de staging do escopo e
`publish_staged` o publica no lake, como num import.

## Dados

Nenhuma fixture commitada passa de 100.000 linhas. A maior é
`tests/fixtures/dbc/sih_sp_rr_2024_01_mini.dbc` (`SPRR2401.dbc`, todos os 35.669
registros, procedência em `tests/fixtures/FIXTURES.md`), SHA-256
`f0795d8dd9a7619ee160c4edc69741d0e8572d46da65b79dd2513f943a3229f2`. Por isso um volume de
`k` partes é essa mesma DBC passada `k` vezes como as partes de um escopo
(`sih_servicos_profissionais`, RR, 2024-01). As linhas são reais, mas cada uma se repete
`k` vezes. Volumes: 1, 3, 6, 7, 10, 13, 14, 30, 90 e 270 partes, de 35.669 a 9.630.630
linhas. Cada linha do CSV traz o SHA-256 da fixture e o do Parquet de staging lido.

## Como foi medido

`medir.py` grava o staging de cada volume uma vez. Para cada configuração, um processo
novo abre um lake vazio com as variáveis `OMNISUS_DUCKDB_PRESERVE_INSERTION_ORDER`
(`true` ou `false`) e `OMNISUS_DUCKDB_THREADS` (padrão do DuckDB, que aqui foi 4, ou 2,
ou 1), chama `publish_staged` e mede o tempo dessa chamada e o pico de RSS do processo
(`ru_maxrss`). Depois relê as linhas com `ORDER BY rowid` e com um `SELECT` sem ordem num
`LakeReader` novo, e compara o `hash` de cada linha com a sequência do staging (lida por
`file_row_number`), posição a posição e como multiconjunto. Três rodadas por volume e
configuração, 180 linhas em `resultados.csv`. DuckDB 1.5.6, extensão ducklake `ac7595b0`,
máquina Linux com 4 CPUs e 16 GB, sem `memory_limit`.

    uv run --locked python evidence/2026-12-06-ordem-de-insercao/medir.py resultados.csv

Uma troca de blocos cuja distância é múltipla de 35.669 linhas não seria vista, porque
essas linhas são iguais. Qualquer outra troca é vista.

## Resultado

- Em todas as 180 rodadas o lake tem exatamente as linhas do staging (`same_rows`), num
  único arquivo Parquet. A leitura por `rowid` e o `SELECT` sem ordem dão a mesma
  sequência em todas.
- **A ordem se perde com `preserve_insertion_order=true` e com `false`.** Nenhum volume
  mostrou diferença de ordem entre os dois valores.
- Com 4 threads, a ordem se manteve até 10 partes (356.690 linhas) e se perdeu em 1 de 3
  rodadas com 13 partes (463.697) e em todas a partir de 14 (499.366).
- Com 2 threads, se perdeu em 2 de 3 rodadas com `false` e 7 partes (249.683), e em
  todas, com os dois valores, a partir de 10 partes (356.690).
- Com 1 thread, se manteve até 14 partes (499.366) e se perdeu em todas as rodadas com
  30 partes (1.070.070), sempre nas mesmas 525.990 posições. O arquivo de dados do lake
  já está fora da ordem do staging, não só a leitura.
- Com 3 partes (107.007 linhas) e 6 partes (214.014) a ordem se manteve em todas as
  configurações. O limite de 100.000 linhas do relato não se reproduz aqui. O que se
  reproduz é a perda com `threads` > 1 mesmo com `true`, a partir de cerca de 250.000
  linhas, e também com 1 thread, a partir de algum volume entre 499.366 e 1.070.070.

Mediana de tempo de `publish_staged` (s) e de pico de RSS (MiB), 270 partes
(9.630.630 linhas):

| threads | `true` | `false` |
| --- | --- | --- |
| 4 | 9,8 s; 2.590 MiB | 10,1 s; 2.504 MiB |
| 2 | 12,7 s; 1.552 MiB | 12,5 s; 1.608 MiB |
| 1 | 24,0 s; 1.049 MiB | 23,2 s; 1.069 MiB |

Sem `memory_limit`, `preserve_insertion_order` não mudou pico nem tempo de forma
consistente em nenhum volume; o número de threads é o que pesa. A issue #147 mediu outro
caso, com teto de memória: `DENGBR23.dbc` só coube em 3 GiB com `memory_limit=2GB`,
`threads=1` e `preserve_insertion_order=false` juntos. Este experimento não repete esse
caso.

Durante as rodadas de 90 e 270 partes outros comandos curtos rodaram na mesma máquina;
os tempos dessas rodadas têm mais ruído que os picos de memória.
