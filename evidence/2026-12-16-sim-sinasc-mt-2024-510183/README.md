# SIM e SINASC de Mato Grosso, 2024: o código 510183 — 2026-12-16

Complementa `evidence/2026-11-29-tb-municip-fora-do-cadmun/`, que leu só três meses do RD do
SIH. A issue #180 decidiu (2026-12-18) manter o critério "um sistema lido grava o código", agora
para SIH, SIM e SINASC. Por esse critério, `510183` Boa Esperança do Norte (MT) ainda não entra
na `aux_municipios`.

## Arquivos lidos

Baixados do servidor do DATASUS em 2026-12-16. Os preliminares de 2025
(`SIM/PRELIM/DORES/DOMT2025.dbc` e `SINASC/PRELIM/DNRES/DNMT2025.dbc`) ainda não existiam.

| Arquivo | Bytes | SHA-256 | Registros |
| --- | ---: | --- | ---: |
| `dissemin/publicos/SIM/CID10/DORES/DOMT2024.dbc` | 2.105.428 | `a7c3ddf45da4ff5bcacd54add29fe58e73e73fce564dbc5974a869bc0c08070b` | 22.803 |
| `dissemin/publicos/SINASC/1996_/Dados/DNRES/DNMT2024.dbc` | 2.716.334 | `4ff880f8eaf008339e7bce71d12e73b4ec79c73c2ec0291ff55335c4f986f1fa` | 55.310 |

Lidos em 2026-12-18 com `dbc_bytes_to_lazyframe` do omnisus (`sim_obitos` e
`sinasc_nascidos_vivos`). Os seis primeiros dígitos de cada código foram comparados com
`codigo_ibge` da `aux_municipios.parquet` de `src/omnisus/data/auxiliares-bootstrap.zip`
(5.658 linhas).

## Resultado

| Arquivo | Coluna | `510183` | Vazios | Códigos fora da `aux_municipios` |
| --- | --- | ---: | ---: | ---: |
| `DOMT2024.dbc` | `codmunres` | 0 | 0 | 0 |
| `DOMT2024.dbc` | `codmunocor` | 0 | 0 | 0 |
| `DOMT2024.dbc` | `codmunnatu` | 0 | 641 | 0 |
| `DNMT2024.dbc` | `codmunres` | 0 | 0 | 0 |
| `DNMT2024.dbc` | `codmunnasc` | 0 | 0 | 0 |
| `DNMT2024.dbc` | `codmunnatu` | 0 | 1.162 | 0 |

Nenhum dos dois arquivos grava `510183`, e nenhuma das seis colunas tem código que a
`aux_municipios` não traga. Somando os três meses do RD de 2026-11-29, nenhum arquivo lido
do SIH, do SIM ou do SINASC grava `510183`. Fora desses três sistemas há uma exceção
conhecida: o `Cobertura_Residencia.parquet` do SI-PNI traz o código em 5 linhas em 2023, 22
em 2024, 21 em 2025 e 25 em 2026, e em nenhuma antes
(`evidence/2026-12-19-sipni-cobertura-residencia.md`). O critério da #180 vale para o SIH, o
SIM e o SINASC, então o código segue fora e entra pela mesma regra quando um arquivo
publicado de um deles (por exemplo, o `DOMT2025` preliminar ou um `RDMT25xx`) passar a
gravá-lo.
