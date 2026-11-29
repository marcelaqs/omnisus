# ER: DT_INTER and DT_SAIDA in every file on the server (#9)

`census.csv` has one row per `ER*.dbc` file listed in
`ftp://ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados/` on 2026-11-29: server
time, size, SHA-256, records, and for `DT_INTER` and `DT_SAIDA` the DBF type and width
and the count of values that are blank, that read as `yyyyMMdd`, that also read as
`ddMMyyyy`, and that are anything else (with their shapes), plus the earliest and latest
`yyyyMMdd` date. `census.py` is the script; the files were read in memory and not kept.

- 4,984 files, `ERAC1101` to `ERTO2609` (2011-01 to 2026-09), 14,850,401 records.
- The 12 files `ERAP1101` to `ERAP1112` (3,192 records) have neither field: their DBF has
  `SEQUENCIA`, `REMESSA`, `CNES`, `AIH`, `ANO`, `MES` and `CO_ERRO` only.
- In the other 4,972 files both fields are `C(10)`, and each of the 14,847,209 values of
  each field is eight digits followed by two blanks, a real date read as `yyyyMMdd`. No
  value is blank and none has another shape.
- Read as `ddMMyyyy`, 2,068,494 `DT_INTER` and 2,039,708 `DT_SAIDA` values are also a
  date (`ddMMyyyy` reads, for instance, `20111109` as 20 November 1109), so the other
  pattern does not rule itself out on these files.
- `DT_SAIDA` runs from 2010-08-01 to 2026-09-30. `DT_INTER` runs to 2026-09-30, and three
  files hold a year before 1900: `ERPB2010` (0030-07-29), `ERPB1707` and `ERPB1708`
  (0217-06-29).
- The `ERRR2401.dbc` row has the SHA-256 that `tests/fixtures/FIXTURES.md` records for
  `sih_er_rr_2024_01_mini.dbc`, and the same counts as the fixture (31 values of each
  field).

**What this settles.** Every value the server publishes in these two fields reads as
`yyyyMMdd`, so `sih_aih_rejeitada_erro` declares `type: date` and `x-format: yyyyMMdd`
for them, with a `fixture-measure` claim that stays `unreviewed` and the issue
`formato-sem-documento`.

**What it does not settle.** No document read gives the ER layout: the IT_SIHSUS_1603
lists only `RD` and `SP`, and `Motivo_de_Erro.DEF` has no line for either field. A
measure is not a definition.
