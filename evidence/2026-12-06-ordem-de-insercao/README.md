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
`threads=1` e `preserve_insertion_order=false` juntos. A seção seguinte mede esse caso.

Durante as rodadas de 90 e 270 partes outros comandos curtos rodaram na mesma máquina;
os tempos dessas rodadas têm mais ruído que os picos de memória.

## Com teto de memória (`medir_teto.py`)

### Dados

Duas fixtures, repetidas em `k` partes como acima:

- `sih`: a mesma `SPRR2401.dbc`, 36 campos de 250 bytes por registro no DBF, 40 colunas
  no staging. Volumes de 270 partes
  (9.630.630 linhas, 3 rodadas) e 840 partes (29.961.960 linhas, 1 rodada).
- `dengue`: `tests/fixtures/dbc/sinan_dengue_br_2017_excerpt.dbc`, os primeiros 5.000
  registros de `DENGBR17.dbc`, no leiaute de 121 campos de 2014 a 2026
  (`tests/fixtures/FIXTURES.md`: `source_sha256`
  `ec341731d6bbae5a6c2bcc4c349b6e3ee4f66b34469663fa45c15214912afce0`; SHA-256 da fixture
  `27ec13f2f16c7259a76801f168210448518de964a5db8a574449c00910c51b4e`). Das fixtures do
  SINAN é a mais larga: 121 campos de 326 bytes por registro no DBF (Chagas tem 108,
  tuberculose 94, hanseníase 63) e 123 colunas no staging (105 texto, 16 datas), o mesmo
  número que a issue dá para `DENGBR23.dbc`. As fixtures do CNES ST têm 208 campos, mas
  a maior tem 1.036 registros; não foram usadas. Publicada como `sinan_dengue` 2017,
  nacional, pelo mesmo `stage_raw` e `publish_staged` do SIH. Volumes de 330 partes
  (1.650.000 linhas, perto das 1.645.956 de `DENGBR23.dbc`, 3 rodadas) e 990 partes
  (4.950.000 linhas, 1 rodada).

As rodadas de 840 e 990 partes são uma só por configuração, porque são caras.

### Como foi medido

Para cada volume, um processo novo roda `stage_raw` e registra tempo e pico de RSS: é a
parte do leitor num import. Depois, para cada configuração da grade `memory_limit` ∈
{padrão do DuckDB (aqui 10,6 GiB), `2GB`, `1GB`, `500MB`} × `threads` ∈ {padrão, que
aqui foi 4, e 1} × `preserve_insertion_order` ∈ {`true`, `false`}, um processo novo com as
variáveis `OMNISUS_DUCKDB_*` chama `publish_staged` num lake vazio. O processo registra o
resultado (ou o texto do erro do DuckDB), o tempo, o pico de RSS (`ru_maxrss`), o RSS
antes da chamada (`rss_before_mib`: Python, omnisus e DuckDB carregados, lake aberto) e o
pico de bytes no diretório temporário do DuckDB (`.tmp`, amostrado a cada 10 ms, então é
um limite inferior do spill). Depois conta os arquivos de dados do lake, soma seus bytes e
confere a ordem como `medir.py`, numa conexão de leitura nova, com os padrões do DuckDB.
128 linhas em `resultados_teto.csv`, com o SHA-256 da fixture e do staging em cada uma.

    MEDIR_STAGING=<pasta> uv run --locked python evidence/2026-12-06-ordem-de-insercao/medir_teto.py \
        resultados_teto.csv sih:270:0,1,2 sih:840:0 dengue:330:0,1,2 dengue:990:0

A grade rodou em várias chamadas, que acrescentam linhas ao CSV; `MEDIR_STAGING` guarda
o staging entre elas. O staging de 270 partes tem o mesmo SHA-256 do de `medir.py`.

### Resultado

Mediana de tempo de `publish_staged`, pico de RSS e spill (MiB). "OOM" é
`Out of Memory Error` do DuckDB em todas as rodadas da célula.

`dengue`, 330 partes (1.650.000 linhas, 3 rodadas):

| `memory_limit` | threads | `true` | `false` |
| --- | --- | --- | --- |
| padrão | 4 | 5,0 s; 6.208; 0 | 4,2 s; 6.041; 0 |
| padrão | 1 | 11,5 s; 2.142; 0 | 11,2 s; 2.162; 0 |
| `2GB` | 4 | 7,6 s; 3.028; 1.791 | 7,5 s; 3.053; 1.864 |
| `2GB` | 1 | 10,5 s; 2.145; 0 | 10,1 s; 2.149; 0 |
| `1GB` | 4 | OOM; 1.534; 2.227 | OOM; 1.592; 2.065 |
| `1GB` | 1 | 14,3 s; 1.371; 354 | 13,0 s; 1.397; 363 |
| `500MB` | 4 | OOM; 892; 2.246 | OOM; 1.033; 2.205 |
| `500MB` | 1 | 39,4 s; 897; 644 | 41,1 s; 905; 654 |

`dengue`, 990 partes (4.950.000 linhas, 1 rodada):

| `memory_limit` | threads | `true` | `false` |
| --- | --- | --- | --- |
| padrão | 4 | 12,3 s; 7.319; 0 | 11,4 s; 7.143; 0 |
| padrão | 1 | 30,5 s; 2.957; 0 | 34,2 s; 3.004; 0 |
| `2GB` | 4 | 27,0 s; 3.112; 2.805 | 26,0 s; 3.060; 2.720 |
| `2GB` | 1 | 32,3 s; 2.592; 0 | 32,0 s; 2.593; 0 |
| `1GB` | 4 | OOM; 1.652; 2.739 | OOM; 1.863; 2.804 |
| `1GB` | 1 | 41,1 s; 1.563; 367 | 42,9 s; 1.557; 370 |
| `500MB` | 4 | OOM; 1.110; 2.654 | OOM; 1.158; 2.717 |
| `500MB` | 1 | 127,1 s; 1.076; 654 | 123,9 s; 1.059; 653 |

`sih`, 270 partes (9.630.630 linhas, 3 rodadas) e 840 partes (29.961.960 linhas, 1 rodada):

| `memory_limit` | threads | 270, `true` | 270, `false` | 840, `true` | 840, `false` |
| --- | --- | --- | --- | --- | --- |
| padrão | 4 | 7,0 s; 2.855; 0 | 6,8 s; 3.050; 0 | 20,1 s; 3.085; 0 | 18,8 s; 3.187; 0 |
| padrão | 1 | 23,9 s; 999; 0 | 22,8 s; 1.017; 0 | 67,6 s; 1.395; 0 | 73,8 s; 1.363; 0 |
| `2GB` | 4 | 7,3 s; 2.883; 57 | 7,2 s; 2.869; 32 | 20,1 s; 2.881; 63 | 20,8 s; 2.847; 57 |
| `2GB` | 1 | 21,6 s; 1.098; 0 | 22,2 s; 1.002; 0 | 71,5 s; 1.336; 0 | 70,4 s; 1.362; 0 |
| `1GB` | 4 | 9,6 s; 1.688; 597 | 9,5 s; 1.693; 612 | 27,1 s; 1.732; 612 | 28,7 s; 1.729; 595 |
| `1GB` | 1 | 23,7 s; 1.018; 0 | 23,8 s; 995; 0 | 68,3 s; 1.400; 0 | 68,9 s; 1.348; 0 |
| `500MB` | 4 | 18,4 s; 1.038; 885 | 17,1 s; 1.079; 881 | 51,8 s; 1.092; 912 | 50,8 s; 1.104; 893 |
| `500MB` | 1 | 25,7 s; 829; 35 | 26,4 s; 855; 35 | 75,0 s; 905; 36 | 71,0 s; 968; 36 |

- **Com teto, `preserve_insertion_order` não mudou nada que se meça aqui.** Em cada
  célula, `true` e `false` tiveram o mesmo resultado (as 16 rodadas com erro estão nas
  mesmas células para os dois valores), pico e tempo dentro da variação entre rodadas, e
  o mesmo spill.
- **O que decide é `threads`.** Na tabela larga, `1GB` e `500MB` com 4 threads deram
  `Out of Memory Error` ("failed to pin block" ou "failed to allocate data") em todas as
  rodadas, com `true` e com `false`; com 1 thread, todas terminaram. No SIH, com 40
  colunas, todas as rodadas terminaram. Sem teto, 1 thread baixou a mediana do pico da
  tabela larga de 6.041 a 6.208 MiB para 2.142 a 2.162 MiB (330 partes) e de 7.143 a 7.319 MiB
  para 2.957 a 3.004 MiB (990 partes).
- **A largura muda a escala, não a conclusão.** Com 1.650.000 linhas e 123 colunas (cerca
  de 538 MB de registros DBF) o pico sem teto com 4 threads (5.948 a 6.332 MiB) é o dobro
  do de 9.630.630 linhas e 40 colunas (cerca de 2,4 GB de registros DBF). O número de colunas
  pesa mais que o volume em bytes.
- **O RSS passa do `memory_limit`.** O teto vale para o buffer do DuckDB, não para o
  processo. Com `2GB` (1.907 MiB) o pico chegou a 3.210 MiB com 4 threads e a 2.593 MiB
  com 1; com `1GB` (954 MiB), a 1.732 MiB; com `500MB` (477 MiB), a 1.158 MiB. O RSS antes
  da publicação era de 143 a 146 MiB, então o excesso do DuckDB sobre o teto chega a cerca
  de 1,1 GiB. O `stage_raw`, em processo próprio, teve pico de 250 a 260 MiB no SIH e de
  275 a 470 MiB na dengue: aqui a gravação, não o leitor, faz o pico. O `omnisus-dbf`
  0.2.1 instalado não lê campos `D`, então a dengue passou pelo leitor Python
  (`fallback=unsupported_metadata`), como no import atual; cada parte é um DBF de 1,6 MB,
  muito menor que os 537 MB de `DENGBR23`.
- **O teto custa tempo e disco.** Na tabela larga com 4 threads, `2GB` mais que dobrou o
  tempo em 990 partes (de 11 a 12 s para 26 a 27 s) e gravou até 2,8 GiB de spill. Com
  1 thread e `500MB`, o tempo foi de 30 a 34 s para 124 a 127 s.
- **A ordem se perde do mesmo jeito.** Com 4 threads, quase todas as posições mudam; com 1
  thread, as mesmas posições com `true` e com `false` em cada volume (600.000 em 330
  partes de dengue, 2.325.000 em 990, 4.726.740 em 270 partes de SIH, 14.706.210 em 840).
- **Nenhum custo de `false` apareceu.** Sempre um arquivo de dados; o tamanho total foi
  igual entre `true` e `false` dentro de 0,3 MiB (dengue: 3,9 a 4,1 MiB em 330 partes, 11,9
  a 12,0 MiB em 990; SIH: 29,0 a 29,5 MiB em 270, 90,2 a 90,9 MiB em 840). Como `true`
  também perde a ordem, este experimento não separa o efeito da ordem na compressão.
- Nas 16 rodadas com erro ficou um arquivo Parquet de 0 a 3,4 MiB na pasta de dados do
  lake vazio. Não foi verificado se o catálogo o registra.

### Conclusão

Nestes dados, `preserve_insertion_order=false` não reduz o pico, não evita o
`Out of Memory Error`, não muda o tempo e não custa nada que se meça, com ou sem teto, com
4 threads ou com 1. Também não muda a ordem, que se perde com os dois valores. O que faz
a gravação caber num teto baixo é `threads=1`; `memory_limit` sozinho baixa o pico, mas o
processo passa dele em até cerca de 1,1 GiB e, com 4 threads e 123 colunas, falha com
`1GB` ou menos. Mudar o padrão de `preserve_insertion_order` não se apoia nestes números.

### O que continua sem resposta

- As linhas são repetidas. O Parquet sai muito menor que o de dados reais (1.650.000
  linhas de dengue em 4 MiB), e o pico sem teto ficou perto de 6.000 MiB, contra os
  10.476 MB que a issue mediu com `DENGBR23.dbc` real e o leitor Rust. Os números
  absolutos não valem para o arquivo real.
- A issue mediu o import inteiro num cgroup de 3 GiB, com leitor e gravação no mesmo
  processo, como faz `ingest_raw`. Aqui não há cgroup: o resultado "morto por falta de
  memória" não se reproduz, só o erro do próprio DuckDB. Com `threads=1` e `2GB` a
  gravação sozinha ficou entre 2.094 e 2.195 MiB com `true` e com `false`. A issue viu `true`
  morrer e `false` caber, uma rodada de cada, com um leitor que ocupava cerca de 1,7 GB.
  Estes dados não mostram efeito de `preserve_insertion_order` que explique isso; se a
  diferença vem do leitor no mesmo processo, de dados não repetidos ou de variação entre
  rodadas, só uma nova medida com `DENGBR23.dbc` diz.
- A máquina tem 4 núcleos. Com mais threads o padrão do DuckDB usa mais memória, e o
  efeito de `threads` pode ser maior.
