# December 2026 SIA and SIH archive comparison (#351)

On 2026-12-24, the DATASUS FTP server returned these archives. The SIA download
matches the hash recorded on 2026-12-15 in `evidence/2026-12-15-sia-abo-amp-cid/`.
The SIH download matches the edition registered in `evidence/2026-12-10-tab-sih-republicado/`.

| FTP path under `dissemin/publicos/` | Bytes | SHA-256 | Registry ID |
| --- | ---: | --- | --- |
| `SIASUS/200801_/Auxiliar/TAB_SIA.zip` | 74,068,281 | `66918dc697a16f80c7a5e989290cf0d620110cae1a5da963619eaa0d60d818fc` | `sia-tab-66918dc697a1` |
| `SIHSUS/200801_/Auxiliar/TAB_SIH.zip` | 6,009,548 | `8a58bc287031f1f29261f79d0d0309974e4fdd497e530353f03849a559a01e7f` | `sih-tab-8a58bc287031` |

FTP `MDTM` reports `20261214192705` for `TAB_SIA.zip`.

Reproduce `members.csv` with the two archives:

```bash
uv run --locked python evidence/2026-12-24-tab-sia-republicado/census.py TAB_SIA.zip TAB_SIH.zip
```

The script checks both archive hashes against the registry before reading their
members. It hashes every member and compares it with the previous SIA census
(`sia-tab-5e145464db62`) or the recorded SIH edition (`sih-tab-8a58bc287031`). The CSV
includes all differences, members packaged through `sources/cnv/vinculos.json`,
and `DBF/CBO.dbf` from both archives. `packaged_sha256` is read from the file in
the repository, including the shared copy for entries with `mesmo_que`.

- **SIA** has 877 members. Six changed on the same path, and `CNV/BR_regsaud.cnv`
  became `CNV/br_regsaud.cnv` with different bytes. Of the 54 members recorded as
  packaged, 53 match the stored bytes. `Producao_Ambulatorial.DEF` changed.
- **SIH** has 885 members. Every member matches the census of the registered
  edition, and all 36 members recorded as packaged match the stored bytes.
- Both archives have the same `DBF/CBO.dbf` (441,739 bytes, SHA-256
  `a37c09a72a15bac2612ed6708e25f6fae4edb065134af75dd60f1ca434886739`). The
  occupation dictionary expansion is tracked in #346.

The only changed packaged member, `Producao_Ambulatorial.DEF`, changes spacing on
the `PA_DIF_VAL` line and adds `ICred Financ a partir 2026 , PA_VL_CRD`. The
current dictionary for `sia_producao_ambulatorial` has no `pa_vl_crd` entry. The
DEF alone establishes the TabWin definition. Before documenting a field in the
dictionary, check the DBF header of published `PA` files and record the scopes and
hashes that support it. The packaged DEF retains its original edition and the
current dictionaries and maps retain their sources.
