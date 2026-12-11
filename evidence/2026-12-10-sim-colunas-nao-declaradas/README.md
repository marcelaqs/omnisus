# DO columns the SIM dictionaries did not declare: 2026-12-10

`evidence/2026-11-18-sim-colunas-do/colunas.csv` lists the columns of every DO file on the
server. Twelve of them, published only in some years, were in no SIM dictionary:
`codcart`, `codmuncart`, `numregcart`, `dtregcart`, `dtrecorig`, `codbaires`, `codbaiocor`,
`crm`, `numerodn`, `ufinform`, `tpassina` and `expdifdata` (`sim_obitos` already declared
`ufinform`; `numerodn` is only in the DO files). The import stages every column of a file,
declared or not, so these were already in the lake as published.

`medir.py` read the files at hand, downloaded from the DATASUS server by marcelaqs:
`DOBR2010`, `DOBR2014`, `DOBR2019` and `DOBR2023` (`SIM/CID10/DORES`), the 29 `DOMAT` and
the 29 `DOFET` of 1996 to 2024 and `DOEXT21` (`SIM/CID10/DOFET`), 63 files. `arquivos.csv`
lists each with its SHA-256; `colunas.csv` gives, for each file and column it has, the DBF
type, the records and the filled values. No value is copied: `crm` identifies physicians.

- Every one of the twelve is a `C` (text) field in every file that has it, so declaring it
  `string` does not change how it is staged.
- `crm` is filled in 1,183,152 of the 1,227,039 records of `DOBR2014`, and in nearly every
  record of `DOMAT14` to `DOMAT18` and `DOFET14` to `DOFET18`.
- `codbaires` is filled in about half of `DOBR2010`; `codbaiocor` in about an eighth.
- `ufinform` is filled in every record of `DOMAT02` to `DOMAT08` and blank in `DOMAT09`
  and `DOMAT10`.

`tests/unit/test_sim_colunas_nao_declaradas.py` reads both CSVs.
