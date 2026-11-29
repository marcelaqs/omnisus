# Códigos do tb_municip.dbf que o CADMUN.DBF não tem: 2026-11-29

A issue #180 pede a lista dos códigos da base territorial que faltam no CADMUN, com a
situação de cada um, antes de decidir se `510183` Boa Esperança do Norte (MT) entra na
`aux_municipios`. Este registro refaz a contagem da revisão do PR 153 a partir dos
arquivos registrados.

## Arquivos lidos

Baixados do servidor em 2026-11-29; os três SHA-256 batem com os já registrados.

| Arquivo | SHA-256 |
| --- | --- |
| `territorio/tabelas/2026/06-base_territorial_jun26.zip` (registrado, `base-territorial-f6e06a674cf7`) | `f6e06a674cf7c83693df6a230b2068ea2e257c27970050ca320353e42688316a` |
| `tb_municip.dbf` desse zip (1.185.941 bytes; o mesmo de `evidence/2026-10-31-tb-municip-co-status/`) | `a99e4594fcfa824212536b589cf6ebe2adec9a9f3c18047b88fb836a6fce20f3` |
| `dissemin/publicos/SIM/CID10/TABELAS/CADMUN.DBF` (registrado, `sim-tabelas-cadmun-1bdd0ac2bdae`) | `1bdd0ac2bdaeb8c410b08bcce2ae1890786fd996ebf60e1cc85564b67d7db8b8` |
| `sources/cnv/sih/CNV/br_municgestor.cnv`, empacotado (`vinculos.json`, fonte `sih-tab-21e42384645a`) | `f2a860f787d4377e5281aa6165bd411532d90b3490d2951277f11c81f490529c` |

## Contagem

Lidos com `dbfread2`, `tb_municip.dbf` em cp1252 e `CADMUN.DBF` em cp850 (as codificações
de `scripts/build_bootstrap_zip.py`). O CADMUN tem 5.652 registros (`MUNCOD`), a base
5.725 (`CO_MUNICIP`). 74 códigos da base não estão no CADMUN:

| CO_STATUS | Códigos |
| --- | ---: |
| `REG ADM` | 63 |
| `ATIVO` | 7 |
| `IGNOR` | 2 |
| `EXTIN` | 1 |
| `IGNR` | 1 |

Os 7 `ATIVO` são os seis que a `aux_municipios` já traz (`150475`, `220672`, `421265`,
`422000`, `431454`, `500627`) e `510183`. A contagem da revisão (74 fora, 7 ativos) se
confirma.

A última coluna diz se o código aparece, como número de seis dígitos, no
`br_municgestor.cnv` do SIH empacotado. Os seis já trazidos aparecem; `510183`, não. É a
única diferença entre os sete `ATIVO`.

## SIH de Mato Grosso

`DT_INSTAL` de `510183` é 2024. Três arquivos do RD de MT de depois disso, baixados de
`dissemin/publicos/SIHSUS/200801_/Dados/` em 2026-11-29, não têm nenhuma AIH com
`MUNIC_RES` ou `MUNIC_MOV` igual a `510183`:

| Arquivo | Bytes | SHA-256 | AIHs | `MUNIC_RES` = `510183` | `MUNIC_MOV` = `510183` |
| --- | ---: | --- | ---: | ---: | ---: |
| `RDMT2503.dbc` | 1.739.644 | `16d3bc10e24972359889cade100036f070828de054a796eeba97d4aa95d232b2` | 23.311 | 0 | 0 |
| `RDMT2512.dbc` | 1.540.767 | `c8444a494d944eaabe1f9af9793dc8b7e2057091b9ed2fe667b855f033019c94` | 20.653 | 0 | 0 |
| `RDMT2608.dbc` | 1.778.171 | `9111aa5990fd7a9d1104a450e1b81f6d87ef6c902c7a4052525c9442e5d6a8e7` | 23.280 | 0 | 0 |

São três meses, não o SIH inteiro; SIM e SINASC não foram lidos. Não provam que nenhum
sistema grava `510183`, só que estes três arquivos não gravam.

## Lista

| CO_MUNICIP | DS_NOME | UF | CO_STATUS | DT_INSTAL | DT_EXTIN | no `br_municgestor.cnv` |
| --- | --- | --- | --- | --- | --- | --- |
| `150475` | Mojui Dos Campos | PA | `ATIVO` | 2013 | vazio | sim |
| `220672` | Nazaria | PI | `ATIVO` | 2009 | vazio | sim |
| `421265` | Pescaria Brava | SC | `ATIVO` | 2013 | vazio | sim |
| `422000` | Balneario Rincao | SC | `ATIVO` | 2013 | vazio | sim |
| `430145` | Pinto Bandeira | RS | `EXTIN` | 2013 | vazio | sim |
| `431454` | Pinto Bandeira | RS | `ATIVO` | 2013 | vazio | sim |
| `500627` | Paraiso Das Aguas | MS | `ATIVO` | 2013 | vazio | sim |
| `510183` | Boa Esperanca Do Norte | MT | `ATIVO` | 2024 | vazio | não |
| `530000` | Municipio Ignorado - Df | DF | `IGNR` | vazio | vazio | sim |
| `530005` | Asa Norte | DF | `REG ADM` | vazio | vazio | não |
| `530015` | Asa Sul | DF | `REG ADM` | vazio | vazio | não |
| `530020` | Brazlandia | DF | `REG ADM` | 1933 | vazio | não |
| `530030` | Candangolandia | DF | `REG ADM` | 1956 | vazio | não |
| `530040` | Ceilandia | DF | `REG ADM` | 1971 | vazio | não |
| `530050` | Cruzeiro | DF | `REG ADM` | 1959 | vazio | não |
| `530060` | Gama | DF | `REG ADM` | 1960 | vazio | não |
| `530070` | Guara | DF | `REG ADM` | 1968 | vazio | não |
| `530080` | Lago Norte | DF | `REG ADM` | 1994 | vazio | não |
| `530090` | Lago Sul | DF | `REG ADM` | 1994 | vazio | não |
| `530100` | Nucleo Bandeirante | DF | `REG ADM` | 1956 | vazio | não |
| `530110` | Paranoa | DF | `REG ADM` | 1989 | vazio | não |
| `530120` | Planaltina | DF | `REG ADM` | 1959 | vazio | não |
| `530130` | Recanto Das Emas | DF | `REG ADM` | 1993 | vazio | não |
| `530135` | Riacho Fundo I | DF | `REG ADM` | 1993 | vazio | não |
| `530140` | Samambaia | DF | `REG ADM` | 1989 | vazio | não |
| `530150` | Santa Maria | DF | `REG ADM` | 1993 | vazio | não |
| `530160` | Sao Sebastiao | DF | `REG ADM` | 1993 | vazio | não |
| `530170` | Sobradinho | DF | `REG ADM` | 1960 | vazio | não |
| `530180` | Taguatinga | DF | `REG ADM` | 1958 | vazio | não |
| `539901` | Regiao Administrativa De Aguas Claras | DF | `REG ADM` | vazio | vazio | não |
| `539902` | Regiao Administrativa De Brazlandia | DF | `REG ADM` | 1933 | vazio | não |
| `539903` | Regiao Administrativa De Candangolandia | DF | `REG ADM` | 1956 | vazio | não |
| `539904` | Regiao Administrativa De Ceilandia | DF | `REG ADM` | 1971 | vazio | não |
| `539905` | Regiao Administrativa Do Cruzeiro | DF | `REG ADM` | 1959 | vazio | não |
| `539906` | Regiao Administrativa Do Gama | DF | `REG ADM` | 1960 | vazio | não |
| `539907` | Regiao Administrativa Do Guara | DF | `REG ADM` | 1968 | vazio | não |
| `539908` | Regiao Administrativa Do Lago Norte | DF | `REG ADM` | 1994 | vazio | não |
| `539909` | Regiao Administrativa Do Lago Sul | DF | `REG ADM` | 1994 | vazio | não |
| `539910` | Regiao Administrativa Do Nucleo Bandeirantes | DF | `REG ADM` | 1956 | vazio | não |
| `539911` | Octogonal | DF | `REG ADM` | vazio | vazio | não |
| `539912` | Regiao Administrativa Do Paranoa | DF | `REG ADM` | 1989 | vazio | não |
| `539913` | Regiao Administrativa Do Park Way | DF | `REG ADM` | vazio | vazio | não |
| `539914` | Regiao Administrativa De Planaltina | DF | `REG ADM` | 1959 | vazio | não |
| `539915` | Regiao Administrativa De Recanto Da Emas | DF | `REG ADM` | 1993 | vazio | não |
| `539916` | Regiao Administrativa Do Riacho Fundo I | DF | `REG ADM` | 1993 | vazio | não |
| `539917` | Regiao Administrativa Do Riacho Fundo Ii | DF | `REG ADM` | vazio | vazio | não |
| `539918` | Regiao Administrativa De Samambaia | DF | `REG ADM` | 1989 | vazio | não |
| `539919` | Regiao Administrativa De Santa Maria | DF | `REG ADM` | 1993 | vazio | não |
| `539920` | Regiao Administrativa De Sao Sebastiao | DF | `REG ADM` | 1993 | vazio | não |
| `539921` | Regiao Administrativa De Sobradinho | DF | `REG ADM` | 1960 | vazio | não |
| `539922` | Regiao Administrativa De Sobradinho Ii | DF | `REG ADM` | vazio | vazio | não |
| `539923` | Sudoeste | DF | `REG ADM` | vazio | vazio | não |
| `539924` | Regiao Administrativa De Taguatinga | DF | `REG ADM` | 1958 | vazio | não |
| `539925` | Regiao Administrativa Do Varjao | DF | `REG ADM` | vazio | vazio | não |
| `539926` | Asa Sul | DF | `REG ADM` | vazio | vazio | não |
| `539927` | Asa Norte | DF | `REG ADM` | vazio | vazio | não |
| `539928` | Regiao Administrativa Do Itapoa | DF | `REG ADM` | vazio | vazio | não |
| `539929` | Estrutural | DF | `REG ADM` | vazio | vazio | não |
| `539930` | Regiao Administrativa Do Jardim Botanico | DF | `REG ADM` | vazio | vazio | não |
| `539931` | Regiao Administrativa Do Sudoeste/Octogonal | DF | `REG ADM` | 2003 | vazio | não |
| `539933` | Regiao Administrativa De Scia (Estrutural) | DF | `REG ADM` | vazio | vazio | não |
| `539934` | Regiao Administrativa De Vicente Pires | DF | `REG ADM` | 2009 | vazio | não |
| `539935` | Regiao Administrativa Do Sia | DF | `REG ADM` | vazio | vazio | não |
| `539936` | Regiao Administrativa Da Fercal | DF | `REG ADM` | vazio | vazio | não |
| `539937` | Plano Piloto | DF | `REG ADM` | vazio | vazio | não |
| `539938` | Regiao Administrativa Da Arniqueiras | DF | `REG ADM` | vazio | vazio | não |
| `539939` | Regiao Administrativa Da Asa Norte | DF | `REG ADM` | vazio | vazio | não |
| `539940` | Regiao Administrativa Da Asa Sul | DF | `REG ADM` | vazio | vazio | não |
| `539941` | Regiao Administrativa Do Plano Piloto | DF | `REG ADM` | vazio | vazio | não |
| `539942` | Regiao Administrativa Do Sol Nascente/Por Do Sol | DF | `REG ADM` | vazio | vazio | não |
| `539943` | Regiao Administrativa De Arapoanga | DF | `REG ADM` | vazio | vazio | não |
| `539944` | Regiao Administrativa De Agua Quente | DF | `REG ADM` | vazio | vazio | não |
| `666666` | Estrangeiro | XX | `IGNOR` | vazio | vazio | não |
| `999999` | Invalido | XX | `IGNOR` | vazio | vazio | não |
