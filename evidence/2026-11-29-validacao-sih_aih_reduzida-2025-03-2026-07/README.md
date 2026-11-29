# Validação em lote do SIH RD 2025-03 a 2026-07, 27 UFs — 2026-11-29

Os 459 arquivos `RD{UF}{AAMM}.dbc` que o FTP do DATASUS listava em
`/dissemin/publicos/SIHSUS/200801_/Dados` em 2026-11-29, das competências 2025-03 a
2026-07, foram auditados um a um pelo `scripts/metadados/validar_fonte.py`, com a mesma
regra de aceite do lote de 2020-01 a 2025-02 (ADR 0003, Consequences; #85). A referência
é `RR_2025_03`, o primeiro mês do layout 6, validado à mão
(`evidence/2026-11-29-validacao-sih-rd-rr-2025-03/`), como o mantenedor decidiu na #86 em
2026-11-16. Os 459 foram aceitos; 458 entraram em `x-analytics.validated_sources` de
`sih_aih_reduzida.yaml`, e o outro é a própria referência, que já estava.

A janela para em 2026-07, o último mês que o servidor lista para as 27 UFs: em
2026-11-29, 2026-08 não tem `RDAC` e 2026-09 não tem `RDAC` nem `RDRR`. Esses dois meses
ficam para outra rodada.

## Resultado

| Ano | Escopos | Registros |
| --- | ---: | ---: |
| 2025 (mar a dez) | 270 | 12.352.899 |
| 2026 (jan a jul) | 189 | 8.688.054 |
| **Total** | **459** | **21.040.953** |

- **Idade (`idade_status`):** 21.038.004 válidas, 2.947 `unsupported` e 2 `invalid`.
  - As 2.947 são a composta `230` (`cod_idade` 2, `idade` 30), em 398 escopos, que a
    regra deixa `unsupported` desde a 1.2.0 (nota em `x-analytics.age`): fora da faixa
    da unidade dia, que é declarada, então o escopo não é bloqueado.
  - As 2 são a composta `000` (`cod_idade` 0, `idade` 0), em 2 escopos, que a regra
    lista em `invalid_composites`.
  - O detalhe por escopo está em `idades.csv`.
- **Sexo (`sexo_status`):** 21.040.765 válidos e 188 `ignored`, os códigos que a regra
  declara sem categoria (`0` e `4` a `9`). Nenhum `unsupported`, o que bloquearia.
- **Datas:** `nasc`, `dt_inter` e `dt_saida` válidas nos 21.040.953 registros;
  `gestor_dt` ausente em todos.
- **Idade contra datas** (`datas.csv`, não é autoridade): dos 21.038.004 registros
  comparáveis, 20.968.906 coincidem com os anos completos entre nascimento e internação
  e 69.098 divergem (0,3%). A idade publicada não é recalculada.

## O que exclui a mudança de significado

- **Referência:** `RR_2025_03` (`RDRR2503.dbc`, SHA-256 `6e163b2f…`), validada à mão.
- **Schema:** cada um dos 459 arquivos tem o schema que a biblioteca grava para ela, 118
  colunas com os mesmos tipos (`referencia.json`, `schema`): as 117 do layout 5 e
  `fonte_orc`. É o layout 6, que o censo `evidence/2026-10-06-rd-2008-layouts/` mostra de
  2025-03 em diante.
- **Códigos:** os de sexo e de idade vêm do `RD2008.DEF` e dos CNV do `TAB_SIH.zip`
  (`SEXO.CNV`, `IDADEDET.CNV`), registrados com SHA-256, que valem para o RD de 2008 em
  diante.

## Arquivos

| Arquivo | Conteúdo |
| --- | --- |
| `manifest.json` | URL, SHA-256, tamanho e data no servidor de cada arquivo (1.602,8 MB no total) |
| `escopos.csv` | Decisão e motivos por escopo |
| `estados.csv` | Contagem de cada estado de cada coluna `*_status`, por escopo |
| `idades.csv` | Códigos de idade que a regra deixa sem interpretação, e por quê |
| `datas.csv` | Idade contra datas, por escopo |
| `referencia.json` | Schema, expressões e consultas da referência; versão da biblioteca (0.5.1), SHA-256 do script, do manifesto e backends |

A auditoria rodou com a regra 1.4.0 (`rule_version` em `referencia.json`). O mesmo commit
sobe a regra para 1.5.0 sem mudar fórmulas: a versão nova marca o conjunto novo de
fontes validadas.

## Como reproduzir

```bash
uv run python scripts/metadados/validar_fonte.py sih_aih_reduzida --ufs ALL \
    --inicio 2025-03 --fim 2026-07 --referencia RR_2025_03
```

Sem `--accept`, não toca no dicionário. Os arquivos foram baixados um por vez para uma
pasta fora do repositório e apagados depois de auditados. Se o DATASUS republicar um
arquivo, o SHA-256 muda, e aquele escopo perde as categorias harmonizadas até uma nova
validação.

## Limites

- A validação não detecta arquivo incompleto: confere significado e forma, não volume.
- 2026-08 e 2026-09 ficam de fora (acima).
