# The 1996 and 1998 DOFET layout: 2026-12-10

`sim_obitos_fetais` was built from `DOFET23`. Of the 1,011 DO files whose headers were read
on 2026-11-18 (`evidence/2026-11-18-sim-colunas-do/`), only `DOFET96` and `DOFET98` carry 23
columns of the layout of before 1996 (`tipoparto` only `DOFET96`). The import already
staged them as published.

`medir.py` read both files, downloaded from `SIM/CID10/DOFET` of the DATASUS server by
marcelaqs (the same bytes as in `evidence/2026-12-10-sim-dofet-datas/arquivos.csv`).
`arquivos.csv` lists each with its SHA-256; `colunas.csv` gives, for each file and column,
the DBF type, the filled values and how many distinct values they take. No value is copied.

- Every column is a `C` (text) field in both files.
- `critica`, `crsres`, `etnia` and `numexport` are blank in `DOFET96`; `etnia` has 3
  values in `DOFET98`.
- `tipoparto` takes 6 distinct values in `DOFET96`, where the code table of the CGIAE
  Estrutura lists 5 (0 to 4).

`tests/unit/test_sim_dofet_leiaute_antigo.py` reads both CSVs.
