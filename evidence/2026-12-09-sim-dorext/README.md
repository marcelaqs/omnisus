# Who the deaths of DOREXT21 are

`SIM/CID10/DOFET` holds, besides `DOEXT`, `DOFET`, `DOINF` and `DOMAT`, 13 files `DOREXT13`
to `DOREXT25`; `SIM/PRELIM/DOFET` holds `DOREXT25` and `DOREXT26`. No registered document
says what they are (D10 of #309). `DOREXT21.dbc` and `DOEXT21.dbc` were downloaded from
the server on 2026-12-09 and measured with `medir.py`; `contagens.csv` gives, for each,
the SHA-256, the records, the records with `codmunres` starting with `90`, the records
whose `causabas` is in chapter XX of the CID-10 (V, W, X or Y) and the records the other
file also holds (same `dtobito`, `dtnasc`, `sexo`, `causabas` and `codmunocor`).

- `DOREXT21` has 411 records. All 411 have a `codmunres` starting with `90`; 69 have a
  `causabas` in chapter XX.
- `DOEXT21` has 149,322 records, all in chapter XX, and none with `codmunres` starting
  with `90`.
- No record of either file is in the other.
- `CODPAISRES` is a column of the 15 `DOREXT` files and of no other of the 1,011 `DO`
  files read on 2026-11-18 (`evidence/2026-11-18-sim-colunas-do/`).

If a `codmunres` starting with `90` means a residence abroad, `DOREXT21` holds deaths of
people who lived abroad, of any cause, and `DOEXT21` the deaths by external causes of people
who lived in Brazil. That reading is a hypothesis: no document says so, `medir.py` does not
count `codpaisres` or `codmunocor`, and only the 2021 file was read record by record; the other `DOREXT` files share the
`CODPAISRES` column. omnisus does not import `DOREXT`; whether it should is the
maintainer's decision. `tests/unit/test_sim_colunas_publicadas.py` reads the table.
