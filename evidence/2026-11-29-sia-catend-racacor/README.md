# SIA: the CNV keys `0-` and ` D` in the files of the 2026-10-07 census (#73)

`CARAT_AT.CNV` (line 12) lists `0-` among the codes of "CARATER DE ATENDIMENTO
INVALIDO", and `RACA_COR.CNV` (line 11) lists ` D`, with a leading space, among those of
"RAÇA/COR (OUTROS INDEVIDOS)". Both are 2 characters wide, the reader keeps them as
literal keys, and a published value equal to them would find the label. This census
asks whether the files publish them.

`census.py` read the files that `evidence/2026-10-07-sia-cid-widths/census.csv` lists from
2008-01 to 2026-07 (one per month: PA of RR, AQ of AL and AR of AL), as the server
listed them on 2026-11-29. Each file was downloaded, its size checked against the
listing, its SHA-256 taken, the bytes of its two fields counted as the DBF stores them
(no space removed), and the file deleted. No other column was read.

    uv run --locked python evidence/2026-11-29-sia-catend-racacor/census.py \
        evidence/2026-10-07-sia-cid-widths/census.csv LISTING.txt WORK_DIR \
        evidence/2026-11-29-sia-catend-racacor

- `files.csv`: one row per file: the time the server lists, bytes, SHA-256, whether the
  SHA-256 is the one `census.csv` recorded on 2026-10-07, records.
- `values.csv`: records and files per published value of `PA_CATEND` and `PA_RACACOR`
  (PA) or `AP_CATEND` and `AP_RACACOR` (AQ, AR), written with Python's `repr()` so
  spaces show.

## What it counts

| Series | Files | Records | Fields |
| --- | ---: | ---: | --- |
| PA of RR | 223 | 6,878,281 | `PA_CATEND`, `PA_RACACOR` |
| AQ of AL | 223 | 719,061 | `AP_CATEND`, `AP_RACACOR` |
| AR of AL | 223 | 48,911 | `AP_CATEND`, `AP_RACACOR` |

- **No `0-` and no ` D`** in any of the 7,646,253 records. No value of the four fields
  starts with a space, apart from the all-blank `'  '` of `AP_CATEND` (520 records of AQ,
  9 of AR).
- 636 of the 669 files have the SHA-256 of 2026-10-07. The other 33, the eleven months
  from 2025-09 to 2026-07 of each series, were republished since and were read as the
  server holds them now.
- `PARR2401.dbc` has the SHA-256 that `tests/fixtures/FIXTURES.md` records for the
  fixture `sia_pa_rr_2024_01_mini`.

## What it does not show

- Other UFs, and the other datasets whose fields are tied to the two CNVs (the other
  APAC, the PS, the SAD): one UF per series and three series were read. "Not published
  here" is not "never published".
- What `0-` or ` D` would mean if a file published them.
