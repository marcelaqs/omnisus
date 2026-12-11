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
infant and maternal files only, names DOFET. The measurement does not stand for a document.
The Estrutura do SIM 2025 does describe the DO record with fetal deaths in it (`TIPOBITO` 1),
and on 2026-12-10 the reviewer, marcelaqs, read it as covering DOFET: the eight issues are
resolved on that reading, with this measurement as its check. The 468 `dtobito` without the
day keep an open issue, `data-sem-dia`. `tests/unit/test_sim_dofet_datas.py` reads both
CSVs.

## The eleven columns no Estrutura lists

`colunas.py` read the same 29 files and wrote `colunas.csv`: for each file and column
(`codcart`, `codmuncart`, `numregcart`, `dtregcart`, `dtrecorig`, `medico`, `linhaa_o` to
`linhaii_o`), whether the file has it, the filled values, those that are a whole `ddmmaaaa`
date and those with only letters and spaces. No value is copied: `medico` holds names.

- The columns are filled only from 2011 to 2014: `dtrecorig` in `DOFET11`, `DOFET13` and
  `DOFET14` (95,639 values, all whole dates); the four cartório columns in `DOFET13` and
  `DOFET14` (`dtregcart` 15,055 values, all whole dates); `medico` and the original lines in
  `DOFET14`. From `DOFET15` on, the files keep the columns and leave them blank.
- `medico` has 31,403 values in `DOFET14`, 31,299 of them only letters and spaces.
- `codmuncart` has 119 values with only letters and spaces.

The SVS Dicionário de dados da tabela DO (`sim-tabdo-5d1852acb228`) describes the eleven;
the CGIAE Estrutura with the first year of each field (`sim-estrutura-ed92a702800e`)
describes the cartório columns and `dtrecorig`.
