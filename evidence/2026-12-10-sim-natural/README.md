# What the SIM writes in `natural`: 2026-12-10

The open issue `natural-descricao-diverge-do-tamanho` of `sim_obitos.yaml` (#184) says the
Estrutura do SIM 2025 (p. 1) describes `NATURAL` as the municipality and state of birth, or
the country, but declares it with 3 numeric characters, and that no registered source
describes the 3-digit code.

`OBITOS_CID10_TAB.zip` (`SIM/CID10/TAB`, registered as `sim-tab-bb1c9f02668e`) does.
Its `tabdo/Obito_1996_CID10.def` binds `NATURAL` to `tabdo/NAT1213.CNV` (the lines
`LNaturalidade` and `SNaturalidade`), and so do `tabmat/OBITOMAT.DEF` and
`tabinf/OBITO_Infantil.DEF`, whose `NAT1213.cnv` has the same bytes (SHA-256
`559b641d6265028a51836b80071d1d02641f2afa166a1a3751296de9892f5abf`). The CNV labels `800`
`BRASIL - UF IGN`, `811` to `853` with the name of a state (`811` Rondônia, `835` São
Paulo, `853` Distrito Federal), the other codes it lists with a country, and every other
code `IGNORADO` through the range `000-999`.

`medir.py` read that zip and the 33 SIM files of `evidence/2026-12-09-cid10-codigos-de-2010/`
(PR #316), downloaded by marcelaqs from the DATASUS server on 2026-12-09: the `DOMAT` of 1996
to 2024 (`SIM/CID10/DOFET`) and the `DOBR` of 2010, 2014, 2019 and 2023
(`SIM/CID10/DORES`), 5,228,911 records. `arquivos.csv` lists each file with its SHA-256.

- `classes.csv`: 511,474 records are blank, 51,681 are `800`, 4,603,384 are a state code,
  56,927 are a country code and 5,445 are none of these.
- `outros.csv`: those 5,445 are `999` (in every `DOBR` and in a few `DOMAT`), `000` and
  `001` (`DOMAT96` to `DOMAT00`); the CNV labels them `IGNORADO` only through its range.
- `uf.csv`: `CODMUNNATU` is filled from `DOMAT14` and `DOBR2014` on. In the 3,746,216
  records with a state code and `CODMUNNATU`, the last two digits of `NATURAL` equal the
  first two of `CODMUNNATU`, the IBGE code of the state, in all but 1,136.

So the files write `8` followed by the IBGE code of the state of birth, `800` for Brazil
with the state unknown, or the code of the country. The measurement does not change the
description, which stays the document's text with the issue open, and it does not add the
CNV's map to the dictionary: the range `000-999` would label codes the CNV does not list
one by one, which is the maintainer's decision. Not covered: the `DOBR` of other years, the
per-UF files and the preliminary files. `tests/unit/test_sim_descricoes.py` reads
`outros.csv` and `uf.csv`.
