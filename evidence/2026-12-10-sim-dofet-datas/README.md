# How the DOFET files write their dates: 2026-12-10

The eight dates of `sim_obitos_fetais` (`dtobito`, `dtatestado`, `dtinvestig`,
`dtcadastro`, `dtrecebim`, `dtrecoriga`, `dtcadinf`, `dtconcaso`) are declared
`ddMMyyyy` from what `sim_obitos` cites, the Estrutura do SIM 2025, each with an open issue
`formato-sem-documento`: no registered document names the DOFET file, which is a record of
its own. The issues measured only `DOFET23`.

`medir.py` read the 29 DOFET files the DATASUS server lists in `SIM/CID10/DOFET`, 1996 to
2024, downloaded by marcelaqs on 2026-12-10: 965,292 records. `arquivos.csv` lists each file
with its SHA-256; `datas.csv` counts, per file and field, the filled values, those that read
as a whole `ddmmaaaa` date, those that read only as `aaaammdd`, and the others by length.

- `dtobito` is in every file. Of its 965,292 filled values, 964,824 are a whole `ddmmaaaa`
  date; the other 468 hold only the year (4 characters) or the month and year (6), in
  `DOFET96` to `DOFET00` and `DOFET03`.
- `dtatestado`, `dtinvestig`, `dtcadastro` and `dtrecebim` exist from `DOFET06`, `dtcadinf`
  from `DOFET10`, `dtrecoriga` in `DOFET11`, `DOFET12` and from `DOFET14`, `dtconcaso` from
  `DOFET12`. Every filled value of these seven is a whole `ddmmaaaa` date. `dtrecebim` is
  blank in all of `DOFET08`; `dtconcaso` in all of `DOFET14` to `DOFET16`.
- No value of the eight fields reads only as `aaaammdd`.

Neither the Estrutura do SIM (2025, the 2019 edition for CD, the previous one, the
"Mortalidade Geral - Estrutura") nor `OBITOS_CID10_TAB.zip`, whose DEFs are for the DO,
infant and maternal files only, names DOFET. The measurement does not stand for a document:
the issues stay open. `tests/unit/test_sim_dofet_datas.py` reads both CSVs.
