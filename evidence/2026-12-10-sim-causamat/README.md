# What the SIM writes in `causamat`: 2026-12-10

The open issue `causamat-descricao-diverge-do-cnv` of `sim_obitos.yaml` (#184) says the
documents describe `CAUSAMAT` as "CID da causa externa associada a uma causa materna", while
the DOM tabulation name ("Matern Assoc C Ext") and `CAUSAMAT1.cnv`, which labels only `O93.0`
to `O93.9` and `0987`, suggest the reverse. This folder measures what the published files hold.

`medir.py` read the 33 SIM files of `evidence/2026-12-09-cid10-codigos-de-2010/` (PR #316),
downloaded by marcelaqs from the DATASUS server on 2026-12-09: the `DOMAT` of 1996 to 2024
(`SIM/CID10/DOFET`) and the `DOBR` of 2010, 2014, 2019 and 2023 (`SIM/CID10/DORES`); and
`DOEXT21` (`SIM/CID10/DOFET`), downloaded by her the same day. `arquivos.csv` lists each
file with its SHA-256 and the records whose underlying cause is an external cause
(`V01`-`Y98`); `registros.csv` has one line per record whose `causamat` is not blank.

- The field exists from `DOMAT11` on, in `DOBR2014`, `DOBR2019`, `DOBR2023` and in
  `DOEXT21`; `DOMAT96` to `DOMAT10` and `DOBR2010` do not have it.
- 109 records have it filled, and every value is an `O93` code. No external cause and no
  `O987`, the other key of `CAUSAMAT1.cnv`.
- 77 of them are in the `DOBR` files and 29 in `DOEXT21`, and in all 106 the underlying
  cause (`causabas`) is an external cause. In 103 the `O93` code is the one the table of the
  Protocolos of 2013 gives the group of `causabas`; the three others are `O939` with `V295`
  and `O938` with `X649` (`DOBR2019`) and `O936` with `X420` (`DOEXT21`).
- The other 3 are in `DOMAT13` (2, `O935` with `causabas` `O334` and `O642`, a file without
  `atestado`) and `DOMAT22` (1, `O935` with `O759`, not in `atestado`).
- No `DOMAT` of 1996 to 2024 has an external underlying cause. The maternal deaths
  associated with an external cause, whose underlying cause stays the external one, are
  therefore not in `sim_obitos_maternos`: they are in `sim_obitos` and `sim_obitos_externos`,
  marked by `causamat`.

The Protocolos de codificações especiais em mortalidade of 2013 (Ministério da Saúde,
`https://svs.aids.gov.br/daent/cgiae/coesv/sistemas-informacao/sim/documentacao/protocolos-codificacoes-especiais-mortalidade.pdf`,
537,472 bytes, SHA-256
`dd5f24aa3e649fda1a91738f52eb442a62e9cbecd13a6615919f6bbc0132d5fa`, registered in PR #316
as `sim-protocolos-dd5f24aa3e64`) say, on PDF page 15 (printed page 13), that in a maternal
death associated with an external cause the underlying cause stays the external cause and the
code `O93.-` is written after it, with a table that ties the 4th character to the group of
the external cause; on PDF page 19 (printed page 17), that `O93` is a marker for the SIM, for
use only in Brazil, that the SCB never selects as underlying cause. The Protocolos do not
name the field `CAUSAMAT`.

The measurement says what the field holds; it does not say why the documents describe it the
other way, and it does not change the description, which stays the documents' text with the
issue open. Not covered: the `DOBR` and `DOEXT` of other years, the per-UF files and the
preliminary files. `tests/unit/test_sim_descricoes.py` reads `registros.csv` and
`arquivos.csv`.
