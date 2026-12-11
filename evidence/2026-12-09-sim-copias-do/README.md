# The reviewer's own copies of the DO documents

`sources/registry.json` cites two DO documents whose copies are not on a server of the
Ministério da Saúde or are hosted elsewhere: "A Declaração de Óbito: documento necessário e
importante", 3rd edition, 2009 (`sim-manual-308b6fa78dc0`, copy hosted by SES-DF), and the
"Manual de Instruções para o Preenchimento da Declaração de Óbito" of 2011
(`sim-manual-74dd9dff7d89`). marcelaqs, who reviews #309, kept copies of both on her own
computer long before this review: three files saved in 2014 (course material) and 2017.
`comparar.py` compared each with the registered copy on 2026-12-09; `comparacoes.csv` gives,
for each pair, the SHA-256, bytes, pages and PDF dates of both files and the number of words
that differ between their texts. Only file names are recorded, no folder.

- `Manual_Instr_Preench_DO_2011_jan.pdf`, saved in 2014: the registered file, byte for byte
  (`74dd9dff…`).
- `Declaracao-de-Obito-WEB.pdf`, saved in 2017 (42 pages): another file
  (`ea8ee275…`, 153 bytes fewer; its ModDate is 2017-10-18, when it was saved again), with
  the same creation date as the SES-DF copy and the same text, word for word.
- `MANUAL declaracao_de_obito_final.pdf`, saved in 2014 (40 pages): an export of the same
  edition made the day before (CreationDate 2009-08-13). Its presentation is signed by the
  Secretário de Vigilância em Saúde, not by the Minister, and `pdftotext` reads two
  filled-in examples in another order; the DO form of version 12/08 it reproduces is the
  same, with the same options in fields 19, 34 and 37.

So the copies the registry cites match what circulated in 2014 and 2017.
`tests/unit/test_sim_valores_medidos.py` reads the table.
