# Validação à mão do RD de RR 2025-03, referência do layout 6 — 2026-11-29

`RDRR2503.dbc` é o primeiro mês do RD no layout 6, que acrescenta `FONTE_ORC`
(`evidence/2026-10-06-rd-2008-layouts/README.md`). A validação em lote de 2020-01 a
2025-02 (`evidence/2026-10-07-validacao-sih_aih_reduzida-2020-01-2025-02/`) compara cada
escopo com o schema da referência `RR_2023_01`, do layout 5, e por isso bloquearia todo
escopo do layout 6 só pelo campo novo. O mantenedor decidiu na issue #86, em 2026-11-16,
validar à mão um arquivo do layout 6 pelo caminho do ADR 0003 e usá-lo como referência
(`--referencia`) do lote seguinte. Este é esse arquivo.

## O arquivo

| | |
| --- | --- |
| URL | `ftp://ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados/RDRR2503.dbc` |
| Data no servidor | 2026-04-07 07:25 |
| Tamanho | 258.435 bytes |
| SHA-256 (baixado em 2026-11-29) | `6e163b2f3989fc7186a8a1a34f5c7163c7b46cb81846bcbd734cd1f98d97b909` |
| Modalidade | final (diretório `200801_/Dados`) |

É o arquivo de que o excerto `tests/fixtures/dbc/sih_rd_rr_2025_03_excerpt.dbc` foi
cortado: o `FIXTURES.md` registra o mesmo SHA-256.

## O que a auditoria leu

A auditoria é a de `validar_fonte.py` (`_auditar`, que chama `auditar_arquivos.audit` no
modo candidato), sobre o arquivo inteiro, com o dicionário `sih_aih_reduzida` 2.32.0 e a
regra 1.3.0. `auditoria.json` guarda o resultado; `manifest.json`, a identidade do
arquivo.

- **Registros:** 3.459, todos lidos e reconciliados (`parsed_rows` = `rows`).
- **Schema:** o mesmo que a biblioteca grava para `RR_2023_01` (as 117 colunas, com os
  mesmos tipos, de `referencia.json` do lote de 2026-10-07), mais `fonte_orc` (`VARCHAR`).
  Não falta coluna nem muda tipo.
- **Sexo:** 3.459 válidos (2.214 `female`, 1.245 `male`); nenhum código fora da regra.
- **Idade:** 3.459 válidas. Unidades lidas: `2` (237 registros, quantidade 0), `3` (106,
  quantidade 0) e `4` (3.116, de 1 a 95 anos). Nenhum código sem interpretação.
- **Datas:** `nasc`, `dt_inter` e `dt_saida` válidas nos 3.459; `gestor_dt` ausente em
  todos, como em todo o lote de 2020-01 a 2025-02.
- **Idade contra datas** (não é autoridade): os 3.459 coincidem com os anos completos
  entre nascimento e internação.
- **SQL contra o decodificador escalar:** 128 pares distintos conferidos; o arquivo e o
  Parquet temporário ficaram iguais antes e depois das consultas.

## Por que a regra vale para o layout 6

Os códigos de sexo e de idade vêm do `RD2008.DEF` e dos CNV do `TAB_SIH.zip`
(`SEXO.CNV`, `IDADEDET.CNV`), registrados com SHA-256, que valem para o RD de 2008 em
diante. O layout 6 não muda `SEXO`, `IDADE`, `COD_IDADE` nem as datas: a única diferença
de schema é `FONTE_ORC`, que nenhuma regra lê.

## O que muda no dicionário

`RR 2025-03` entra em `x-analytics.validated_sources` com o SHA-256 acima, e a regra
passa a 1.4.0, sem mudar fórmulas: a versão nova marca o conjunto novo de fontes.

## Como reproduzir

Baixe o arquivo da URL acima, confira o SHA-256 e rode a auditoria de `validar_fonte.py`
sobre ele (a função `_auditar`, com a pasta de download que preferir). O arquivo não é
guardado no repositório.
