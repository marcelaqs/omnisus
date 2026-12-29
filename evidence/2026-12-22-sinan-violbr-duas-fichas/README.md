# The two violence notification forms in the VIOLBR files: 2026-12-22

Issue #360 proposes the SINAN violence notifications (`VIOLBR`) as a dataset. The
notification had two forms: "violência doméstica, sexual e/ou outras violências" and, after
it, "violência interpessoal/autoprovocada". The issue asks how the change shows in the files.

`medir.py` read the 17 files the DATASUS server lists, `VIOLBR09` to `VIOLBR24` in
`SINAN/DADOS/FINAIS` and `VIOLBR25` in `SINAN/DADOS/PRELIM`, downloaded by marcelaqs on
2026-12-22: 5,384,473 records. It reads the columns as the DBF declares them, with no
dictionary, and writes no value. `arquivos.csv` lists each file with its SHA-256;
`preenchimento.csv` counts the filled values per file and column; `meses.csv` counts, per
file and month of `dt_notific`, the records with a field of the new form filled
(`orient_sex`, `ident_gen`, `viol_motiv`, `cicl_vid`), with one of the old form filled
(`classi_fin`, `evolucao`, `lesao_nat`, `lesao_corp`, `cons_suic`, `enc_saude`), with both
and with neither.

- The 17 files have the same 159 columns, in the same order. The layout does not say which
  form a record came from; the filled fields do.
- `VIOLBR09` to `VIOLBR13` have no record with a field of the new form.
- `VIOLBR14` holds the change: 147,210 records with only old-form fields, 44,686 with only
  new-form fields, 6,089 with both, 128 with neither. By month of notification, the records
  with only new-form fields go from 2.3% in January to 8.8% in August, 15.3% in September,
  39.7% in October, 82.2% in November and 97.0% in December.
- From `VIOLBR15` on the old-form fields are all but empty: 426 records in 2015 (249 with
  only old-form fields), 3 in 2016. The exception is `VIOLBR22`, with 13,768 records that
  have new-form fields and `enc_saude` filled.
- Fields only the new form fills, 0 values to 2013 and 94.7% or more from 2015: `orient_sex`,
  `ident_gen`, `viol_motiv`, `cicl_vid`, `rede_sau`, `assist_soc`, `rede_educa`,
  `atend_mulh`, `cons_tutel`, `cons_ido`, `deleg_idos`, `dir_human`, `mpu`, `deleg_cria`,
  `deleg_mulh`, `deleg`, `infan_juv`, `defen_publ`.
- Fields only the old form fills, empty or nearly so from 2015 or 2016: `cons_abort` to
  `cons_espec`, `lesao_nat`, `lesao_espe`, `lesao_corp`, `rel_sexual`, `enc_saude` to
  `enc_espec`, `classi_fin`, `evolucao`, `dt_obito`, `pen_oral`, `pen_anal`, `pen_vagina`
  (33% to 35% still filled in 2015) and `sex_pudor` (87% in 2015, 1% in 2016, 8% to 9% in 2022 to 2024).
- `nduplic` and `tpuninot` are empty in every file. `VIOLBR20` has `sem_not`, `nu_ano` and
  `sem_pri` empty.

## The 159 columns against the two forms (2026-12-23)

`campos.csv` is a reading by hand, not the output of `medir.py`: for each column, the item
of the old form that holds it, the item of the new form, the DBF name the dictionary of the
new form gives it, and the share of filled values in 2009-2013, 2014 and 2016-2024 (from
`preenchimento.csv`). The documents read:

- old form: "Violência doméstica, sexual e/ou outras violências", version `SVS 10/07/2008`,
  as annexed to the *Viva: instrutivo de notificação de violência doméstica, sexual e
  outras violências* (Ministério da Saúde, 2011, ISBN 978-85-334-1846-2; file of 831,413
  bytes, SHA-256 `f60e2079...`, issue #360 has the full hash);
- new form: "Violência interpessoal/autoprovocada", `SVS 15.06.2015` (`violencia_v5.pdf`),
  and its dictionary, "Dicionário de dados - Sinan Net - versão 5.0/Patch 5.1"
  (`DIC_DADOS_NET_Violencias_v5.pdf`).

The reading and the measurement agree column by column:

- 94 columns are in both forms; one of them, `ano_nasc`, is the year of the date of birth
  (item 9 of the old form, 11 of the new, `DT_NASC` in the dictionary), the only part of it
  the public file keeps;
- 34 are only in the old form, the same that empty after 2014: `rel_sexual` (item 33),
  `sex_pudor` (53), `pen_*` (54), `cons_*` (56), `lesao_nat`, `lesao_espe` (57),
  `lesao_corp` (58), `enc_saude` (63), `enc_tutela` to `enc_espec` (64), `classi_fin` (68),
  `evolucao` (69), `dt_obito` (70);
- 18 are only in the new form, empty to 2013: `orient_sex` (36), `ident_gen` (37),
  `viol_motiv` (55), `cicl_vid` (64) and the 14 of item 65, `rede_sau` to `defen_publ`;
- 13 are in neither form; the system fills them. Twelve are in the dictionary of the
  individual notification, common to every SINAN condition ("Dicionário de dados - Sinan
  Net - versão 5.0", revised November 2018, 23 pages;
  `DIC_DADOS_NET---Notificao-Individual_rev.pdf` from portalsinan, 196,649 bytes, SHA-256
  `357388895aeafb474b3544a5fedcb6b1244a01d4fcc65c984511733dd6661757`, downloaded by
  marcelaqs on 2026-12-23):
  - `sem_not` and `nu_ano` (p. 2), the epidemiological week (`AAAASS`) and the year of the
    notification, filled from the notification date; `sem_pri` (p. 3), the epidemiological
    week of the first symptoms, here the occurrence;
  - `nduplic` (p. 9, written `NDUPLIC_N`), the duplicate flag: 0 or blank not identified,
    1 not a duplicate, 2 duplicate;
  - `dt_invest` (p. 9), item 31, the date of the investigation. The reviewer, marcelaqs,
    reads it as the notification date, because violence is notified and not investigated.
    The files agree: it is empty to `VIOLBR21`, and in each of the 77,577 records that
    fill it in `VIOLBR22` to `VIOLBR25` (13,767, 17,028, 20,913 and 25,869) it equals
    `dt_notific`;
  - `dt_digita` (p. 14), the date the notification was first typed into the system,
    filled by it and not updated when the record is changed. The form is paper: it reaches
    the epidemiological surveillance office on paper and is typed there (marcelaqs);
  - `dt_transus`, `dt_transdm`, `dt_transsm`, `dt_transrm`, `dt_transrs` (p. 14) and
    `dt_transse` (p. 15), the dates the record was transferred to the level above by the
    health unit, the municipal district, the municipal health department, the municipal
    regional office, the regional health office and the state health department.
- `tpuninot` is in no document read and is empty in every file.

No dictionary of the old form was found. The two files the SES-MG site lists under the old
form's title are re-saved copies of the new form and of its dictionary (same text). The
form of 28/06/2006 (gov.br/mdh) has neither `lesao_nat`, `lesao_corp`, `enc_saude`,
`rel_trab` nor `rel_cat`; the 2007 version was not found.

The dictionary of the new form does not always name the column as the file does: it writes
`ENC_SAUDE` for the item the file holds in `rede_sau`, `ATEND_MUL` for `atend_mulh`,
`DELEG_MUL` for `deleg_mulh`, `CICL_VID_AU` for `cicl_vid`, `NUM_ENVOL` for `num_envolv`,
`REL_IRMÃO` for `rel_irmao`, `NDUPLIC_N` for `nduplic`, and gives no DBF name for "Ministério Público" (`mpu`).

## The categories of the 94 shared columns (2026-12-28)

The last column of `campos.csv` compares, for each shared column, the list of categories
the form of 10/07/2008 prints with the one the form of 15.06.2015 and its dictionary give.
The values in `VIOLBR12` and `VIOLBR18` were counted to check the reading.

- 23 columns have no list of categories in the forms (dates, places, occupation, the
  free-text `*_espec`, `circ_lesao`).
- 67 have the same categories, with the same codes, in both forms: `cs_sexo`, `cs_gestant`,
  `cs_raca`, `cs_escol_n`, `sit_conjug`, five of the deficiency columns, `local_ocor`,
  `out_vezes`, `les_autop`, the ten `viol_*`, eight of the nine `ag_*`, the five `sex_*`
  both forms keep, the eight `proc_*`, `num_envolv`, the eighteen `rel_*` of the bond with
  the author, `autor_sexo`, `autor_alco`, `rel_trab` and `rel_cat`.
- 3 keep the codes and change the label: `def_mental` ("Mental", then "Deficiência
  intelectual"), `def_out` ("Outras deficiências/Síndromes", then "Outras") and `ag_enven`
  ("Envenenamento", then "Envenenamento, Intoxicação").
- `def_trans` has 1, 2 and 9 in both forms; `VIOLBR12` also has the value 8, which neither
  form lists, and `VIOLBR18` does not.
- The values agree with the reading: every other coded column has the same set of values
  in `VIOLBR12` and `VIOLBR18`, but for `rel_pai` (a `.` in 2018) and `rel_outros` (a `0`
  in 2018), which no form lists.

So what changes between the two forms is which columns exist, not what the codes of the
shared columns mean.

## The change by the month the form was typed (2026-12-23)

The form is paper; `dt_notific` is the date on it and `dt_digita` the date it was typed
into Sinan Net. `digitacao.py` read `VIOLBR13` to `VIOLBR16` and wrote `digitacao.csv`: the
count of `meses.csv`, by UF of notification and month of `dt_digita`.

- By typing month the change is sharp. Records with only new-form fields are 0.0% to 0.4%
  of those typed in each month from January to September 2014, 2.1% in October, 54.0% in
  November, 91.7% in December and 97.0% in January 2015.
- Every UF changes within four months: the first month in which most records typed have
  only new-form fields is November 2014 in 9 UFs, December 2014 in 12, January 2015 in 5
  and February 2015 in 1 (Goiás).
- The records with fields of both forms are 1.1% to 5.9% of those typed from January to
  October 2014, before any UF changed.

So the fields a record has follow the version of the system it was typed in, not the paper
form: the slower change by `dt_notific` (2.3% in January 2014) is forms notified early in
2014 and typed after the system changed. Since `dt_digita` is not updated when a record is
changed, the records typed before October 2014 that hold fields of both forms may be
records typed in the old version and changed in the new; this was not checked.

## Espírito Santo from 2020 (2026-12-28)

`uf.py` read `VIOLBR18` to `VIOLBR25` and wrote `uf.csv`: per file and UF of notification,
the records that fill `dt_invest`, `dt_digita`, `sem_not`, `enc_saude`, `enc_tutela`,
`sex_pudor` and `orient_sex`.

- The 13,768 records of `VIOLBR22` with `enc_saude` filled are the 13,767 notified in
  Espírito Santo (UF 32), every record of the state that year, and one of another UF. The
  same 13,767 fill `enc_tutela` and `dt_invest`.
- `dt_invest` is filled only in Espírito Santo: in none of its records to `VIOLBR21`, and
  in 13,767 of 13,767, 17,028 of 17,028, 20,913 of 20,914 and 25,869 of 25,902 from
  `VIOLBR22` to `VIOLBR25`. No other UF fills it in any file.
- The state's records change in 2020: `dt_digita` is filled in 9,195 of 9,195 in 2018 and
  10,233 of 10,293 in 2019, in 519 of 7,700 in 2020 and in none of 9,348 in 2021; from
  2022 it is filled again in all.
- `sem_not` is empty in every UF in `VIOLBR20`, and in `VIOLBR21` it is filled only in the
  9,348 records of Espírito Santo.
- `sex_pudor`, a field of the old form, is filled in every record of Espírito Santo from
  2022. In the other UFs it comes back in part of the records of 2022 to 2024 (in
  `VIOLBR23`, 9.6% in Minas Gerais, 6.8% in Ceará, 4.5% in São Paulo); the next section
  says which records.

Espírito Santo notifies in a system of its own, e-SUS VS, official in the state since
Portaria SESA nº 001-R of 2 January 2020 (state health department pages, read on
2026-12-28, not hashed). That the state's records reach the VIOLBR files by conversion
from e-SUS VS is the reading that fits the measure; no document read here states how.

## `sex_pudor` after the form changed (2026-12-29)

`pudor.py` read `VIOLBR16` to `VIOLBR25` and wrote `pudor.csv`: per file, the records by
Espírito Santo or not, by whether none of the nine named types of violence is marked (all
`2`), and by the values of `viol_outr`, `les_autop` and `sex_pudor`. Outside Espírito Santo:

- `sex_pudor` is filled in 2,177, 1,310 and 1,301 records of 2016 to 2018, in none of 2019,
  in 539 and 249 of 2020 and 2021, in 25,237, 30,090 and 33,419 of 2022 to 2024, and in
  1,132 of the preliminary `VIOLBR25`.
- The value is `8` ("não se aplica") in all but 203 of the 88,746 records of 2022 to 2024
  that fill it; `1` ("sim") appears in none. It is not the old category in use again.
- 86,587 of those 88,746 (97.6%) are records that mark none of the nine named types of
  violence, and 87,120 (98.2%) have `les_autop` = 1: self-inflicted injuries notified with
  no type, or only "outros". Among the records of 2022 to 2024 with no named type, the
  column is filled in 96.3% of those with `viol_outr` = 9, 65.1% of those with `2` and
  10.9% of those with `1`.
- The filling does not follow the typing date (about a quarter of the records with no
  named type typed in each month of 2022) nor the place (2,410 municipalities in 2022).

In Espírito Santo the column is empty to 2021 and has `8` or `9` in every record from 2022.

Why the `8` is written in those records of the final files of 2022 to 2024, and not in
2019 or in the preliminary file of 2025, was not found in any document.
