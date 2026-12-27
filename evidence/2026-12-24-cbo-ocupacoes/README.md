# Comparação da CBO de ocupações do SIM e do SIH (#346)

A comparação de 2026-12-24 usou estes dois membros. Os registros dos ZIPs estão em
`src/omnisus/data/dicionarios/sources/registry.json` e os hashes dos membros estão
em `sources/cnv/vinculos.json`.

| Registro do ZIP | SHA-256 do ZIP | Membro | SHA-256 do membro |
| --- | --- | --- | --- |
| `sim-tab-bb1c9f02668e` | `bb1c9f02668e46fe81f5ee73687abec771f616d63ff9a89460a4275e21eb5905` | `OBITOS_CID10_TAB/tabdo/CBO2002.CNV` | `bcb30b0f8a098b2fbcaf1e3a36188b5fb08adfe390f90d9b64edf2e4c2a30cd6` |
| `sih-tab-8a58bc287031` | `8a58bc287031f1f29261f79d0d0309974e4fdd497e530353f03849a559a01e7f` | `DBF/CBO.dbf` | `a37c09a72a15bac2612ed6708e25f6fae4edb065134af75dd60f1ca434886739` |

O FTP informou `MDTM 20261209221454` para o `TAB_SIH.zip`. O membro tem 441.739 bytes.
A marca de idioma do cabeçalho do DBF é `0x03` (Windows-1252), com os campos
`CBO` (C6) e `DS_CBO` (C150). O `DBF/CBO.dbf` do `TAB_SIA.zip`, SHA-256
`66918dc697a16f80c7a5e989290cf0d620110cae1a5da963619eaa0d60d818fc`, tem os
mesmos bytes. O gerador lê a cópia do SIH.

| Medida por código literal | Total |
| --- | ---: |
| SIM | 2.458 |
| SIH | 2.813 |
| Em comum | 2.420 |
| Em comum com diferença de rótulo | 1.578 |
| Só no SIM | 38 |
| Só no SIH | 393 |
| Só no SIH, com letras | 30 |
| União | 2.851 |

O SIM fornece o rótulo de todas as chaves em comum. Em `010105` o SIM escreve
`Oficial General da Aeronáutica` e o SIH escreve `Oficial General da Aeronautica`.
Entre os 38 códigos exclusivos do SIM, 28 têm uma forma com zero à esquerda no
SIH. A união preserva ambas as formas publicadas, como `10105` e `010105`. As
outras dez chaves exclusivas do SIM são `00000`, `000000`, `223610`, `322310`,
`998999` e `999991` a `999995`.

O SIH escreve `Sanitarista` para os códigos `131225` e `1312C1`, ambos incluídos
como publicados. No rótulo do código `111505` o DBF traz os bytes `b6 f9`, que
aparecem como `¶ù` em Windows-1252. O bootstrap conserva esse trecho do rótulo.

## Reproduzir

Rode da raiz do repositório com os dois membros arquivados.

```bash
uv run --locked python - <<'PY'
from hashlib import sha256
from pathlib import Path

from dbfread2 import DBF

from omnisus.transforms.cnv import cnv_map, parse_cnv

cnv = Path("sources/cnv/sim/CBO2002.CNV")
dbf = Path("sources/cnv/sih/DBF/CBO.dbf")
for path in (cnv, dbf):
    print(path, sha256(path.read_bytes()).hexdigest())

sim = {code: label for code, label in cnv_map(parse_cnv(cnv.read_text(encoding="cp1252"))).items() if code}
records = list(DBF(dbf, encoding="cp1252"))
sih = {row["CBO"]: row["DS_CBO"] for row in records}
assert len(records) == len(sih)
common = sim.keys() & sih.keys()
sim_only = sim.keys() - sih.keys()
sih_only = sih.keys() - sim.keys()
print("SIM, SIH, em comum:", len(sim), len(sih), len(common))
print("Rótulos diferentes:", sum(sim[code] != sih[code] for code in common))
print("Só no SIM, só no SIH:", len(sim_only), len(sih_only))
print("Códigos alfanuméricos do SIH:", sum(not code.isdigit() for code in sih_only))
print("Só no SIM, com variante de seis dígitos no SIH:", sum(code.zfill(6) in sih for code in sim_only))
print("União:", len(sim.keys() | sih.keys()))
for code in ("010105", "10105", "111505", "131225", "1312C1"):
    print(code, sim.get(code), sih.get(code))
PY
```

`scripts/build_bootstrap_zip.py` regenera o bootstrap a partir dos membros
arquivados e dos demais arquivos do DATASUS com hashes registrados.
