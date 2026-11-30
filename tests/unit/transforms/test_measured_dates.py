"""Date values declared ``string`` in nine dictionaries (#279), decided by the plan of #9 and #12.

Real data: the DBC fixtures named below, each with its server URL and SHA-256 in
``tests/fixtures/FIXTURES.md``. A field whose every filled value, in every fixture of its
dictionary, is a valid date of one pattern becomes ``date`` with that ``x-format``: the format
is measured, not read (claim ``fixture-measure``, ``unreviewed``; issue
``formato-sem-documento``), and each fixture is an observation. A field whose values are not
whole dates (six digits without the century, the year alone, day ``00``, ``00000000``) stays
``string`` with an issue that says why.
"""

from __future__ import annotations

from datetime import date

import polars as pl
import pytest

import omnisus as sus
from omnisus.sources.datasus_ftp.parse import dbc_bytes_to_lazyframe
from omnisus.transforms.dictionaries import DATE_FORMATS, load_dicionario
from tests.unit.test_fixture_provenance import load_fixture_rows

AP = ("ap_dtinic", "ap_dtfim", "ap_dtocor", "ap_dtsolic", "ap_dtaut")
# dataset -> (x-format, fixtures in observation order, fields).
MEASURED = {
    "sim_obitos_fetais": (
        "ddMMyyyy",
        ("sim_dofet_br_2023_excerpt",),
        (
            "dtobito",
            "dtatestado",
            "dtinvestig",
            "dtcadastro",
            "dtrecebim",
            "dtrecoriga",
            "dtcadinf",
            "dtconcaso",
        ),
    ),
    "sia_apac_radioterapia": (
        "yyyyMMdd",
        ("sia_ar_ac_2024_01_mini", "sia_ar_sp_2022_12_excerpt"),
        (*AP, "ar_dtiden", "ar_dtintr", "ar_iniar1", "ar_fimar1"),
    ),
    "sia_apac_fistula_arteriovenosa": (
        "yyyyMMdd",
        ("sia_acf_rr_2024_01_mini", "sia_acf_sp_2024_01_excerpt"),
        AP,
    ),
    "sia_apac_acompanhamento_multiprofissional": (
        "yyyyMMdd",
        ("sia_amp_df_2024_01_mini", "sia_amp_sp_2024_01_excerpt"),
        AP,
    ),
    "sia_apac_acompanhamento_bariatrica": (
        "yyyyMMdd",
        ("sia_ab_se_2025_07_mini",),
        ("ap_dtinic", "ap_dtfim", "ap_dtsolic", "ap_dtaut", "ab_dtcirur"),
    ),
    "sia_atencao_domiciliar": (
        "yyyyMMdd",
        ("sia_sad_ma_2018_10_mini",),
        ("dtnasc", "dt_inicio", "dt_fim", "inicio", "fim"),
    ),
    "cnes_estabelecimentos": (
        "yyyyMMdd",
        ("cnes_rr_2024_01_mini", "cnes_st_sp_2022_12_excerpt"),
        ("dt_exped",),
    ),
}
CASES = [(dataset, name) for dataset, (_, _, names) in MEASURED.items() for name in names]
OTHER = {"yyyyMMdd": "ddMMyyyy", "ddMMyyyy": "yyyyMMdd"}
# (dataset, field) -> (issue id, fixture, the values of the fixture that are not whole dates).
NOT_WHOLE = {
    ("sih_aih_reduzida_1998_2007", "gestor_dt"): (
        "data-incompleta",
        "sih_rd_rr_2004_07_excerpt",
        {"00000000": 91},
    ),
    ("sinasc_1994_1995", "data_nasc"): ("data-incompleta", "sinasc_rr_1995_mini", {"19950000": 1}),
    ("sinasc_1994_1995", "data_cart"): (
        "data-incompleta",
        "sinasc_rr_1995_mini",
        {"00000000": 7016, "19951200": 1},
    ),
    ("sim_obitos_cid9", "datanasc"): ("data-incompleta", "sim_cid9_rr_1995_mini", None),
    ("sim_obitos_cid9", "dataobito"): ("data-aammdd-sem-seculo", "sim_cid9_rr_1995_mini", None),
    ("sim_obitos_cid9", "datareg"): ("data-aammdd-sem-seculo", "sim_cid9_rr_1995_mini", None),
}


def _field(dataset: str, name: str) -> dict:
    return next(f for f in load_dicionario(dataset).raw["schema"]["fields"] if f["name"] == name)


def _frame(dbc_fixture, dataset: str, fixture: str) -> pl.DataFrame:
    return dbc_bytes_to_lazyframe(dbc_fixture(fixture).read_bytes(), dataset=dataset).collect()


def _filled(frame: pl.DataFrame, name: str) -> pl.Series:
    values = frame[name].cast(pl.String).str.strip_chars()
    return values.filter(values.is_not_null() & (values != ""))


@pytest.mark.parametrize(("dataset", "name"), CASES)
def test_the_field_is_a_measured_date_with_an_open_issue(dataset, name) -> None:
    field = _field(dataset, name)
    assert field["type"] == "date" and field["x-format"] == MEASURED[dataset][0]
    (claim,) = [c for c in field["x-metadata"]["claims"] if c["target"] == "/field/format"]
    assert (claim["method"], claim["status"], claim["reviewer"]) == (
        "fixture-measure",
        "unreviewed",
        None,
    )
    (issue,) = [i for i in field["x-metadata"]["issues"] if i["id"] == "formato-sem-documento"]
    assert issue["status"] == "open"


@pytest.mark.parametrize(("dataset", "name"), CASES)
def test_each_fixture_is_an_observation_with_what_it_shows(dataset, name, dbc_fixture) -> None:
    """Every filled value has eight digits and is a date of the declared pattern, from 1900
    to ten years ahead, in every fixture of the dictionary, not only the one
    ``test_every_x_format_reads_the_fixture_strictly`` reads."""
    pattern, fixtures, _ = MEASURED[dataset]
    observations = _field(dataset, name)["x-metadata"]["observations"]
    assert [o["scope"].split(",")[0] for o in observations] == [f"Fixture {f}" for f in fixtures]
    rows = {r["file"]: r for r in load_fixture_rows()}
    for fixture, observation in zip(fixtures, observations, strict=True):
        row = rows[f"dbc/{fixture}.dbc"]
        assert (observation["url"], observation["sha256"]) == (row["source"], row["source_sha256"])
        assert observation["file"] == row["source"].rsplit("/", 1)[1]
        assert observation["field_name"] == name
        values = _filled(_frame(dbc_fixture, dataset, fixture), name)
        assert values.len() and values.str.contains(r"^\d{8}$").all(), (fixture, name)
        parsed = values.str.strptime(pl.Date, DATE_FORMATS[pattern])
        assert parsed.min().year >= 1900 and parsed.max().year <= date.today().year + 10
        other = values.str.strptime(pl.Date, DATE_FORMATS[OTHER[pattern]], strict=False)
        assert observation["observed"] == {
            "pattern": pattern,
            "filled": values.len(),
            "valid": values.len(),
            "valid_min": parsed.min().isoformat(),
            "valid_max": parsed.max().isoformat(),
            "also_valid_as_ddMMyyyy": other.drop_nulls().len(),
        }, (fixture, name)


@pytest.mark.parametrize("dataset", sorted(MEASURED))
def test_check_columns_now_checks_the_measured_dates(dataset, dbc_fixture) -> None:
    _, (fixture, *_), names = MEASURED[dataset]
    frame = _frame(dbc_fixture, dataset, fixture)
    report = sus.check_columns(dataset, frame).rows_by_key("column", named=True, unique=True)
    for name in names:
        if not _filled(frame, name).len():
            continue  # ap_dtocor of ABSE2507 is blank in its 5 records.
        assert report[name]["pct_invalid_dates"] == 0.0, name
        assert report[name]["date_min"] is not None, name


@pytest.mark.parametrize(("dataset", "name"), sorted(NOT_WHOLE))
def test_a_value_that_is_not_a_whole_date_keeps_the_field_a_string(
    dataset, name, dbc_fixture
) -> None:
    issue_id, fixture, not_dates = NOT_WHOLE[(dataset, name)]
    field = _field(dataset, name)
    assert field["type"] == "string" and "x-format" not in field
    (issue,) = [i for i in field["x-metadata"]["issues"] if i["id"] == issue_id]
    assert issue["status"] == "open"
    values = _filled(_frame(dbc_fixture, dataset, fixture), name)
    if issue_id == "data-aammdd-sem-seculo":
        assert values.str.contains(r"^\d{6}$").all(), name
        return
    whole = (
        values.str.contains(r"^\d{8}$")
        & values.str.strptime(pl.Date, "%Y%m%d", strict=False).is_not_null()
    )
    if not_dates is None:  # datanasc of DORRR95: the year alone in some records.
        assert values.filter(~whole).str.contains(r"^\d{4}$").all()
        assert values.filter(~whole).len() == 52
        return
    assert dict(values.filter(~whole).value_counts().rows()) == not_dates
    assert all(value in issue["description"] for value in not_dates)
