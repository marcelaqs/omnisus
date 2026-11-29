# TP_PFPJ, natureza jurídica e CPF em nome em quatro meses da base completa do CNES: 2026-11-29

O #150 mediu a regra do `import_cnes_master_ftp` só em 202312
(`evidence/2026-11-09-cnes-cpf-em-nome-pj.md`). O #158 pediu a mesma medida no mês mais
antigo do servidor e em meses intermediários. Só contagens saem dos arquivos: nenhum nome,
CPF ou código de estabelecimento.

## O que o servidor lista

`LIST` de `ftp://ftp.datasus.gov.br/cnes/` em 2026-11-29: 118 arquivos
`BASE_DE_DADOS_CNES_AAAAMM.ZIP`, um por mês de 201701 a 202610, sem mês faltando
([`listagem.txt`](listagem.txt), as linhas da listagem com esse nome, SHA-256
`dcff689e2d00877cf325957f0b56ac3d5ac30c5800cbab8d8bfa45dc24f4faf2`). 201701 é o mais antigo.

## Arquivos lidos

Baixados em 2026-11-29 com `download_base` do importador. `MDTM` é a hora do servidor.

| Arquivo | `MDTM` | Bytes | SHA-256 do ZIP |
| --- | --- | ---: | --- |
| `BASE_DE_DADOS_CNES_201701.ZIP` | 2024-11-21T18:35 | 329.628.395 | `469c92b31034ac78467c523c62c051568ded58da2be900b212a7593775ea46e3` |
| `BASE_DE_DADOS_CNES_201901.ZIP` | 2024-08-27T19:21 | 382.237.622 | `d3ab34e6365effb4ac28fdf2604f10db06a052bac45e0a6f789c005e8a38c92d` |
| `BASE_DE_DADOS_CNES_202101.ZIP` | 2024-08-27T20:33 | 452.749.084 | `6af842c52d1162a6492ca8ffc9ca892e8dc746da8b189fd3874f4ad7e8056bfe` |
| `BASE_DE_DADOS_CNES_202312.ZIP` | 2024-01-12T21:27 | 576.187.912 | `b7933bb5af98e594d3b39652d28c1129b03844c2715594138cb264cc8d51bd42` |

| Membro | Bytes | SHA-256 do membro |
| --- | ---: | --- |
| `tbEstabelecimento201701.csv` | 134.743.384 | `cb04ce5851e753637e743a67f1001d58ac64d9f4827e16e3f32a52b70fdfdfe4` |
| `tbEstabelecimento201901.csv` | 155.459.510 | `11ae1a3f59ec8bf6dd9c4e4a4c12cb9b5add562747c0e1195258e4ffe58b45d3` |
| `tbEstabelecimento202101.csv` | 191.032.664 | `bf0fb70fea0926dfd4ade683702085da0d5b2ebed1394a73a3bf2d1133b0b720` |
| `tbEstabelecimento202312.csv` | 233.372.582 | `e58b27ca69d1c2a0d938d8841df3359db3420ffae4571e8c194f1c9e1c7dcf9c` |

O SHA-256 do ZIP e do membro de 202312 são os da medição anterior, e as contagens de 202312
abaixo repetem as dela: o script mede o mesmo que a medição de 2026-11-09.

A contagem por mês está em [`medidas.json`](medidas.json), escrito por
[`medir.py`](medir.py) (`uv run --locked python evidence/2026-11-29-cnes-base-completa-meses/medir.py medidas.json ZIP...`).

## O ZIP de 201701 no servidor

O arquivo de 201701 tem o tamanho que a listagem diz, mas a partir do byte 69.468.160 são
só zeros: 260.160.235 bytes, até o fim. Não há diretório central, então `zipfile` recusa o
arquivo (`File is not a zip file`) e `import_cnes_master_ftp("201701")` para com
`BadZipFile`. Um `RETR` com `REST 329000000` dos últimos 628.395 bytes, feito à parte,
devolveu só zeros: os zeros vêm do servidor, não do download.

Os 12 membros têm cabeçalho local antes do byte 69.468.160, e `tbEstabelecimento201701.csv`
está inteiro: `medir.py` o lê do cabeçalho local e confere o CRC-32 e os dois tamanhos do
descritor de dados que o segue. As contagens de 201701 vêm dessa leitura; `read_base` não
roda nele.

## Contagem

| | 201701 | 201901 | 202101 | 202312 |
| --- | ---: | ---: | ---: | ---: |
| Linhas | 329.811 | 371.733 | 420.530 | 509.875 |
| `TP_PFPJ` 1 | 119.112 | 129.723 | 140.501 | 155.143 |
| `TP_PFPJ` 3 | 210.699 | 242.010 | 280.029 | 354.732 |
| Outro valor de `TP_PFPJ` | 0 | 0 | 0 | 0 |
| `TP_PFPJ` 3 com CPF válido em algum nome | 103 | 239 | 373 | 600 |
| ... em `NO_RAZAO_SOCIAL` | 103 | 239 | 370 | 595 |
| ... em `NO_FANTASIA` | 3 | 7 | 14 | 24 |
| Linhas sem razão social e sem nome fantasia | 0 | 0 | 0 | 0 |
| `CO_CNES` em mais de uma linha | 0 | 0 | 0 | 0 |
| `TP_PFPJ` 3 com byte acima de `0x7F` em algum nome | 0 | 0 | 0 | 0 |
| `read_base`: registros com nome | (não abre) | 241.771 | 279.656 | 354.132 |
| `read_base`: códigos sem nome público | (não abre) | 129.723 | 140.501 | 155.143 |

Linhas `TP_PFPJ` 3 com CPF, por `CO_NATUREZA_JUR` (entre parênteses, as linhas `TP_PFPJ` 3
da natureza):

| `CO_NATUREZA_JUR` | 201701 | 201901 | 202101 | 202312 |
| --- | ---: | ---: | ---: | ---: |
| `2135` (empresário individual) | 101 (9.950) | 234 (14.194) | 352 (18.554) | 535 (23.976) |
| `2062` (sociedade empresária limitada) | 1 (58.714) | 4 (71.211) | 16 (88.012) | 62 (148.478) |
| `2305` | 1 (3.377) | 1 (7.399) | 5 (11.681) | 3 (2.931) |
| Outra | 0 | 0 | 0 | 0 |

Forma de cada CPF achado (cada dígito escrito `d`):

| Forma | 201701 | 201901 | 202101 | 202312 |
| --- | ---: | ---: | ---: | ---: |
| `ddddddddddd` | 95 | 225 | 341 | 562 |
| `ddd ddd ddd dd` | 9 | 19 | 42 | 51 |
| `ddddddddd dd` | 2 | 2 | 1 | 6 |

Nenhum CPF com ponto, traço ou barra. A regra frouxa de `medir.py` (10 ou 11 dígitos, com ou
sem separador entre eles, que formam um CPF válido, com um 0 na frente quando são 10) não
acha nenhuma linha a mais em 201701, 201901 e 202101. Em 202312 acha uma, de natureza
`2240`, no nome fantasia: 10 dígitos no agrupamento `ddd ddd dddd`, que não é o do CPF.

## Colunas e encoding do CSV

As cinco colunas que o importador e esta medida leem (`CO_CNES`, `TP_PFPJ`,
`NO_RAZAO_SOCIAL`, `NO_FANTASIA`, `CO_NATUREZA_JUR`) estão nos quatro meses. O cabeçalho
muda: 56 colunas em 201701, 53 em 201901, 54 em 202101 e 202312. 201901 não tem
`ST_CONTRATO_FORMALIZADO`, `CO_TIPO_ABRANGENCIA` e `ST_COWORKING`; 202101 e 202312 não têm
as duas últimas. Fora isso, os nomes e a ordem são os mesmos (a lista está em
`medidas.json`).

| | 201701 | 201901 | 202101 | 202312 |
| --- | ---: | ---: | ---: | ---: |
| Bytes `0x80` a `0x9F` | 527 | 712 | 824 | 0 |
| Bytes `0xA0` a `0xFF` | 17.845 | 19.464 | 21.286 | 12.054 |
| Decodifica como UTF-8 | sim | sim | sim | não |

O membro de 201701, 201901 e 202101 é UTF-8: lido como UTF-8, 201701 traz `ª`, `º` e `°` em
`CO_REGIAO_SAUDE` e `NU_ALVARA` e `Ç`, `Ã`, `É` em `CO_USUARIO`; lido como `latin-1`, o
mesmo texto vira `Âª`, `Âº`, `Ã`. O de 202312 não é UTF-8 (medição de 2026-10-31). Nos
quatro meses, nenhuma razão social nem nome fantasia de pessoa jurídica tem byte acima de
`0x7F`, então `latin-1` e UTF-8 dão os mesmos nomes, os únicos campos que o importador
guarda.

## O que muda no importador

Nada. Nos quatro meses `TP_PFPJ` só tem 1 e 3, o CPF em nome aparece nas mesmas três
naturezas e nas mesmas três formas que a regra já aceita, as colunas lidas existem e os
nomes são ASCII. O que fica fora: 201701 não abre (acima), e os 114 meses não medidos.

Os arquivos baixados não são commitados.
