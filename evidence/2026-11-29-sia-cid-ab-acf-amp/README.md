# CID fields of three whole SP files of AB, ACF and AMP (#175)

The fixtures of AB (`ABSE2507`), ACF (`ACFRR2401`) and AMP (`AMPDF2401`) hold `0000` in
every CID field, so on 2026-11-29 one larger file of each was downloaded from
`ftp://ftp.datasus.gov.br/dissemin/publicos/SIASUS/200801_/Dados/` and read whole:

| File | Listed | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `ABSP2507.dbc` | `02-10-26 02:44PM` | 70,199 | `2e61bda50ba8c95a30ec2adf242b806276d3605640fd988d3c2f83bcb0f5e8c7` |
| `ACFSP2401.dbc` | `02-05-25 09:01PM` | 42,088 | `dbce31288b25eb9d8994d0035bea3f7886df36fd2702a2619bd6fa65cc4a65be` |
| `AMPSP2401.dbc` | `02-05-25 09:01PM` | 34,961 | `11724424116e9d444208c0c7aa3daf4e7b403f453ccebca0fef15e4f5b93b820` |

`counts.py` wrote `counts.csv`: for each file and CID field, the width in the DBF
header, the filled rows, the rows whose value has a row in `aux_cid10.codigo` of the
packaged bootstrap, and every value without one. The files are not committed; two
excerpts are, as fixtures (`sia_acf_sp_2024_01_excerpt`, `sia_amp_sp_2024_01_excerpt`
in `tests/fixtures/FIXTURES.md`, with the SHA-256 above).

    uv run --locked python evidence/2026-11-29-sia-cid-ab-acf-amp/counts.py DIR \
        evidence/2026-11-29-sia-cid-ab-acf-amp/counts.csv

## What it counts

- Every CID field is C(4) and filled in every row; the only value without a row in
  `aux_cid10` is `0000` ("CID NAO INFORMADO" in `S_CID.DBF`,
  `evidence/2026-10-07-sia-cid-widths/README.md`).
- `ap_cidcas` has a CID-10 code with a row in 73 of the 581 rows of `ACFSP2401` and in
  83 of the 681 of `AMPSP2401`.
- `ap_cidpri` and `ap_cidsec` are `0000` in every row of the three files, and
  `ap_cidcas` in every row of `ABSP2507`.

## What it does not show

- Other months and UFs: one file per dataset was read.
- Whether `ap_cidpri` or `ap_cidsec` of AB, ACF and AMP, or `ap_cidcas` of AB, ever hold
  a CID-10 code: `0000` in every row read is not evidence that they never do.
