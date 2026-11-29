# Códigos alinhados à direita no SINAN de 2019: 2026-11-29

O `TUBEBR19` grava os códigos de um caractere com espaço à esquerda (`' 2'`), e o
`CHAGBR19` faz o mesmo com os títulos de IgG. A biblioteca guarda o valor como o arquivo
publica; só o rótulo tira o espaço (issue #146). Este registro diz o que cada arquivo
grava.

## Arquivos lidos

Baixados de `ftp://ftp.datasus.gov.br/dissemin/publicos/SINAN/DADOS/` em 2026-11-29 e
lidos com `dbc_bytes_to_lazyframe` da biblioteca, o mesmo leitor do import
(`medir.py`).

| Arquivo | Data no servidor | Bytes | SHA-256 | Registros |
| --- | --- | ---: | --- | ---: |
| `FINAIS/TUBEBR17.dbc` | 2024-07-10 09:34 | 4.637.967 | `aa88848d58c24036869b8c398dbe72853669296daef26ec5112ef38db6f89518` | 90.295 |
| `FINAIS/TUBEBR18.dbc` | 2024-04-22 16:23 | 5.002.344 | `6e130706f522e51dbe9a954acc34ad96281fc5a483a66f206ae19622e9233eca` | 94.735 |
| `FINAIS/TUBEBR19.dbc` | 2025-10-15 16:57 | 5.289.464 | `7a00e29a5a309b794e21f1a650d3b04b9d3cb05fcc6ef8c9feefab3a961c9144` | 95.849 |
| `PRELIM/TUBEBR20.dbc` | 2026-05-07 16:08 | 4.732.006 | `9ecf487348b6196c7af143376e10ad70bdb9ef5ecc6ed9026cfa52f39b0b0edc` | 86.160 |
| `FINAIS/CHAGBR18.dbc` | 2024-03-28 16:07 | 343.974 | `e7ca9ab444adf5720baec132db0fc7baeb3e77099e53743b199a274f1a6e0e76` | 4.685 |
| `FINAIS/CHAGBR19.dbc` | 2024-02-23 16:21 | 285.941 | `48f9e7b12cde5678bec7c7e0bbe68bec1b88d6e9e7c64d54eeffe814c4bf452d` | 4.482 |
| `FINAIS/CHAGBR20.dbc` | 2024-03-28 16:07 | 199.144 | `48fde0883c032f3af4fa43e802c1f456a73e35ecf0e7abc64044007ca62905f3` | 2.602 |

`TUBEBR20.dbc` é o arquivo de que vem `sinan_tuberculose_br_2020_excerpt.dbc`; os 300
primeiros registros do `TUBEBR19.dbc` são `sinan_tuberculose_br_2019_excerpt.dbc`
(`tests/fixtures/FIXTURES.md`).

## Valores com espaço à esquerda

Só `TUBEBR19` e `CHAGBR19` têm colunas de texto com valor que começa com espaço.

`TUBEBR19`, registros por coluna (a coluna tem `x-decode` só onde marcado):

| Coluna | Registros | Valores mais frequentes |
| --- | ---: | --- |
| `situa_ence` (`x-decode`) | 92.504 | `' 1'` 64.479, `' 2'` 13.163, `' 5'` 5.696, `' 4'` 3.984, `' 3'` 3.395, `' 7'` 1.029, `' 8'` 675, `' 9'` 83 |
| `cs_escol_n` (`x-decode`) | 87.391 | `' 9'` 19.686, `' 3'` 18.061, `' 5'` 12.020, `' 1'` 9.788, ... |
| `id_pais` | 72.590 | `'  1'` 72.588, `'  7'` 1, `' 68'` 1 |
| `tpuninot` | 60.251 | `' 2'` 37.198, `' 5'` 15.582, `' 4'` 4.517, `' 7'` 2.121, `' 1'` 833 |
| `id_regiona` | 56.830 | `' 149'` 6.491, `' 159'` 5.094, ... |
| `id_rg_resi` | 56.504 | `' 149'` 6.406, `' 159'` 4.876, ... |
| `extrapu2_n` | 84 | `' 2'` 27, `' 6'` 18, ... |
| `situa_9_m` | 10 | `' 1'` 7, `' 5'` 2, `' 2'` 1 |

Em `situa_ence` do `TUBEBR19`, só `'10'`, que ocupa os dois caracteres, não tem espaço
(826 registros); 2.519 ficam em branco.

`CHAGBR19`: `tit_igg_s1` em 4.481 dos 4.482 registros (`'    0'` 4.116, `'  160'` 103,
...) e `tit_igg_s2` em 4.480 (`'   0'` 4.388, ...). Nenhuma das duas tem `x-decode`.

## `'03'` e `'04'` no `TUBEBR18`

`situa_ence` do `TUBEBR18` tem `'03'` em 150 registros e `'04'` em 66, ao lado de `'3'`
(3.368) e `'4'` (3.899). O `x-decode` tem as chaves `'3'` e `'4'`, então `'03'` e `'04'`
ficam sem rótulo. Nenhum documento lido diz se `'03'` é o mesmo código que `'3'`.
