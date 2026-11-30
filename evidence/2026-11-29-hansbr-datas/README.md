# Datas posteriores ao arquivo no HANSBR: 2026-11-29

O `HANSBR26` de 2026-07-06, a fixture `sinan_hanseniase_br_2026`, traz em dez campos de
data valores posteriores ao dia em que o servidor datou o arquivo: `dt_transrm` em todos
os valores preenchidos, com anos de 4602 a 4616, e nove outros campos em parte (issue
#278). A biblioteca grava o que o arquivo publica; nada aqui corrige valor. Este registro
mede a fixture e todos os `HANSBR` que o servidor lista hoje.

    uv run --locked python evidence/2026-11-29-hansbr-datas/censo.py \
        evidence/2026-11-29-hansbr-datas/fixture.csv \
        tests/fixtures/dbc/sinan_hanseniase_br_2026.dbc 2026-07-06T10:59
    uv run --locked python evidence/2026-11-29-hansbr-datas/censo.py \
        evidence/2026-11-29-hansbr-datas/censo.csv

`censo.py` lê os bytes de cada campo DBF do tipo `D` e escreve só contagens, uma linha por
arquivo e campo (as colunas estão na docstring). `limite` é o dia da data do servidor:
para a fixture, a de `tests/fixtures/FIXTURES.md`; para os outros, a da listagem. Os
arquivos do servidor foram lidos em memória e não ficaram guardados. Duas execuções do
censo escreveram os mesmos bytes. Todo campo `D` lido tem largura 8, e todo valor
preenchido lê como `yyyyMMdd` (`outros` é 0 em todas as linhas).

## A fixture (`fixture.csv`)

`sinan_hanseniase_br_2026.dbc`, SHA-256
`2a1d5b69008bf320c8aabff01a99cc0f12ed1884bf006a002997bc50de795a62`, 10.354 registros,
data no servidor 2026-07-06T10:59.

| Campo | Preenchidos | Depois de 2026-07-06 | Destes, dia ≤ 12 e com a troca antes | Antes, dia ≤ 12 |
| --- | ---: | ---: | ---: | ---: |
| `dt_transrm` | 4.762 | 4.762 (todos com ano depois de 2100) | — | — |
| `dtinictrat` | 10.344 | 1.784 | 1.784 | 2.450 de 8.560 |
| `dtultcomp` | 10.281 | 1.736 | 1.736 | 2.333 de 8.545 |
| `dt_transsm` | 4.762 | 846 | 846 | 1.031 de 3.916 |
| `dtalta_n` | 755 | 129 | 129 | 191 de 626 |
| `dt_transus` | 503 | 85 | 85 | 134 de 418 |
| `dtmudesq` | 290 | 42 | 42 | 69 de 248 |
| `dt_transse` | 68 | 6 | 6 | 26 de 62 |
| `dt_transrs` | 129 | 4 | 4 | 13 de 125 |
| `dt_transdm` | 21 | 1 | 1 | 7 de 20 |

`dt_transrm` vai de 4602-07-27 a 4616-08-11; os nove outros chegam a 2026-12-05.
`dt_notific`, `dt_diag`, `dt_digita` e `dt_noti_at` não têm valor depois de 2026-07-06.
"Com a troca antes" quer dizer que, lido com dia e mês trocados, o valor é uma data até
2026-07-06.

## O servidor (`censo.csv`)

Em 2026-11-29 o servidor listava 26 arquivos `HANSBR`: `HANSBR01` a `HANSBR23` em
`SINAN/DADOS/FINAIS` e `HANSBR24` a `HANSBR26` em `SINAN/DADOS/PRELIM`, nenhum nos dois.
Data no servidor, bytes, SHA-256 e registros de cada um estão em `censo.csv`.

O `HANSBR26` de hoje não é o da fixture: data no servidor 2026-09-29T15:31, 1.086.361
bytes, SHA-256 `3fecde6a2a6bb324cdaffc7c0f9eacb6f6d2277cda4422e3da15e0f6f966da3b`,
18.840 registros. `HANSBR24` e `HANSBR25` têm a mesma data no servidor.

Valores depois da data do servidor, por arquivo, e quantos deles têm dia ≤ 12 e caem até
essa data com dia e mês trocados:

| Arquivo | Depois | Dia ≤ 12 e troca antes | Campos com valor depois |
| --- | ---: | ---: | --- |
| `PRELIM/HANSBR26` (2026-09-29) | 1.567 | 1.567 | `dt_transsm` 1.078, `dtalta_n` 206, `dt_transus` 135, `dtmudesq` 102, `dt_transse` 32, `dt_transrs` 11, `dt_transdm` 3 |
| `PRELIM/HANSBR25` (2026-09-29) | 1.502 | 1.498 | `dtalta_n` 1.121, `dt_transus` 187, `dtmudesq` 104 (103), `dt_transse` 55, `dt_transrs` 17, `dt_transdm` 15, `dt_digita` 3 (0) |
| `PRELIM/HANSBR24` (2026-09-29) | 49 | 47 | `dt_transus` 28, `dt_transse` 7, `dtmudesq` 6, `dt_transrs` 5, `dt_digita` 2 (0), `dt_transdm` 1 |
| `FINAIS/HANSBR01` a `HANSBR23` | 411 | 0 | `dt_transsm` em `HANSBR01` a `HANSBR08` e `HANSBR14` (até 2030-04-28 e 2034-03-27), `dt_transus` em `HANSBR07`, `08`, `17`, `18` e `19` (até 2070-02-06), `dt_digita` em `HANSBR12`, `14`, `15` e `23` (até 8014-12-24) |

Entre parênteses, quando difere do total do campo, a contagem de dia ≤ 12 com a troca
antes.

- `dt_transrm` não tem valor preenchido em nenhum dos 26 arquivos de hoje, inclusive o
  `HANSBR26` de 2026-09-29.
- No `HANSBR26` de hoje, `dtinictrat` e `dtultcomp` não têm valor depois da data do
  servidor; os outros sete campos da fixture têm.
- Nos três arquivos `PRELIM`, 3.112 dos 3.118 valores depois da data do servidor têm dia
  ≤ 12 e caem antes dela com dia e mês trocados. Nos mesmos campos, antes da data do
  servidor, a parte com dia ≤ 12 vai de 29% a 59% conforme o campo e o arquivo
  (`antes_dia_ate_12` sobre `antes`).
- Nos 23 arquivos `FINAIS`, os 411 valores depois da data do servidor não têm essa
  assinatura: nenhum cai antes dela com dia e mês trocados.

## O que isto não diz

Nenhum documento do DATASUS foi lido sobre esses valores. Que parte dos registros grave
`AAAADDMM` em vez de `AAAAMMDD` é uma suspeita: explica as datas posteriores com dia ≤ 12
nos arquivos `PRELIM`, mas não foi provada, e uma troca que ainda caia antes da data do
servidor não aparece nesta contagem, que é por isso um limite inferior. A medida também
não diz o que são os anos 4602 a 4616 de `dt_transrm`, nem por que o `HANSBR26` de
2026-09-29 deixou o campo vazio.
