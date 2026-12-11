# CID-10 codes the SIM writes that the aux_cid10 lacked: 2026-12-09

`CID10.DBF`, the base of the `aux_cid10`, lacks the codes of the CID-10 update of 2010 that
the Boletim of the CBCD vol. 28 lists (issue #151), and so does the CID-10 the DATASUS
published in 2008. Two pages of that 2008 edition show the gap; they were downloaded by
marcelaqs on 2026-12-09:

| Page | Bytes | SHA-256 | Codes it lists |
| --- | ---: | --- | --- |
| `http://www2.datasus.gov.br/cid10/V2008/WebHelp/n17_n19.htm` | 24,428 | `7df858dc7108d3f0714bb631457eed509a5d1f22c9ab2ccd3caec124962a365e` | N18.0, N18.8 and N18.9; no N18.1 to N18.5 |
| `http://www2.datasus.gov.br/cid10/V2008/WebHelp/o94_o99.htm` | 42,502 | `54ee0ae27915892116ee6f1de28700c6a34d44cac7c3197e45911d5b5679e878` | O98.0 to O98.6, O98.8 and O98.9; no O98.7, and B20-B24 excluded from O98; O96 and O97 without subcategories |

`medir.py` read 33 SIM files downloaded from the DATASUS server on 2026-12-09 (`arquivos.csv`,
each with its SHA-256): the `DOMAT` of 1996 to 2024 (`SIM/CID10/DOFET`) and the `DOBR` of
2010, 2014, 2019 and 2023 (`SIM/CID10/DORES`), 5,228,911 records. It compared every code of
`causabas` and of the death certificate lines (`atestado`, or `linhaa` to `linhaii` where
the file has no `atestado`) with the `aux_cid10` of the bootstrap zip, version 2.4.0.

- `codigos.csv`: 1,204 codes the table did not have. Almost all are not CID-10 codes
  (`I649`, `I100`, `R029`) and stay without a label.
- 13 are codes of the 2009-2010 update listed by the Boletim of the CBCD, vol. 28
  (registered, `sim-boletim-35c075c45afc`), pp. 9 to 11: `L890`, `L899`, `N181`, `O142`,
  `O969`, `O970`, `R263`, `R572`, `R650`, `R651`, `R652`, `R653` and `R659`. They enter the
  `aux_cid10` 2.5.0 with the Boletim's title (`CID10_FROM_DOCUMENTS` of
  `scripts/build_bootstrap_zip.py`). `O142` is the underlying cause of 8 deaths of
  `DOMAT24`; the others are only in `atestado`; `R572` is in 157 certificates of 2023.
  No other code of the update pages (K35.3, O43.2, O60.3, O96.0, O96.1, O97.1, O97.9,
  R63.6, X34.x and others) is in the files read.
- `hiv.csv`: the underlying cause `O987` appears in `DOMAT20` (12 deaths) and every year
  after, never before; `B20`-`B24` is the underlying cause of 13 to 77 deaths of each
  `DOMAT` up to 2019, none from 2020 to 2022 and 1 in 2023. The Protocolos of 2013
  (registered, `sim-protocolos-dd5f24aa3e64`) date the code from 2013, the revised edition
  of 2026 (`sim-1d8f5ac2aaa5`) counts it alone from 2021; the files switch in 2020.
- `causamat.csv`: `causamat` is blank except for codes of `O93` (80 records in all files,
  `O930` to `O939` but `O932`, the most `O937` and `O930`); it never holds an external
  cause. The field is the open issue of #184 and is not changed here.

Not covered: the `DOBR` of other years, the per-UF files and the preliminary files.
`tests/unit/scripts/test_build_bootstrap_zip.py` reads `codigos.csv`.
