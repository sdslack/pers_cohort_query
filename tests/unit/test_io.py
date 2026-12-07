"""Unit tests for pers_cohort_query.io module."""

from datetime import date

import pandas as pd
import pytest

from pers_cohort_query.io import (
    get_pc_columns,
    load_pcs,
    load_query_inputs,
    validate_cohorts,
    validate_lab_values,
    validate_pcs,
)

# region: tests for validate_lab_values


def test_validate_lab_values_raises_error_for_empty_file():
    lab_values = pd.DataFrame(
        {
            "id": [],
            "date": [],
            "value": [],
        }
    )
    with pytest.raises(
        ValueError,
        match=r"Lab values file must have at least one row\.",
    ):
        validate_lab_values(lab_values)


def test_validate_lab_values_raises_error_for_invalid_date_column():
    lab_values = pd.DataFrame(
        {
            "id": [1, 2],
            "date": ["2020-01-01", "2020-01-02"],
            "value": [10, 20],
        }
    )
    with pytest.raises(
        KeyError,
        match="Lab values is missing required columns",
    ):
        validate_lab_values(lab_values, date_col="nonexistent_col")


@pytest.mark.parametrize(
    "invalid_date",
    [
        "invalid-date",
        "20200-01-02",
        "2020-13-01",
        "2020-01-35",
    ],
)
def test_validate_lab_values_raises_error_for_invalid_date_format(invalid_date):
    lab_values = pd.DataFrame(
        {
            "id": [1, 2],
            "date": ["2020-01-01", invalid_date],
            "value": [10, 20],
        }
    )
    with pytest.raises(ValueError):
        validate_lab_values(lab_values, date_col="date")


def test_validate_lab_values_handles_date_and_datetime_formats():
    lab_values = pd.DataFrame(
        {
            "id": [1, 2],
            "date": ["2020-01-01", "2020-01-02 12:34:56"],
            "value": [10, 20],
        }
    )
    validate_lab_values(lab_values, date_col="date")


def test_validate_lab_values_raises_error_for_missing_required_columns():
    lab_values = pd.DataFrame(
        {
            "id": [1, 2],
            "date": ["2020-01-01", "2020-01-02"],
            # missing 'value' column
        }
    )
    with pytest.raises(
        KeyError,
        match="Lab values is missing required columns",
    ):
        validate_lab_values(lab_values)


def test_validate_lab_values_raises_error_for_missing_values_in_required_columns():
    lab_values = pd.DataFrame(
        {
            "id": [1, 2],
            "date": ["2020-01-01", None],  # missing value in 'date' column
            "value": [10, 20],
        }
    )
    with pytest.raises(
        ValueError,
        match="Lab values contain missing values in required columns",
    ):
        validate_lab_values(lab_values)


@pytest.mark.parametrize(
    "id_col,date_col,value_col",
    [
        ("IDS", "Dates", "y"),
        ("patient_id", "collection_date", "measurement"),
        ("a", "date", "value"),
    ],
)
def test_validate_lab_values_accepts_custom_column_names(id_col, date_col, value_col):
    lab_values = pd.DataFrame(
        {
            id_col: [1, 2],
            date_col: ["2020-01-01", "2020-01-02"],
            value_col: [10, 20],
        }
    )

    validate_lab_values(
        lab_values,
        id_col=id_col,
        date_col=date_col,
        value_col=value_col,
    )


@pytest.mark.parametrize(
    "value",
    [
        "<10",
        "inf",
        "NaN",
        "not_a_number",
    ],
)
def test_validate_lab_values_raises_error_for_non_numeric_values(value):
    lab_values = pd.DataFrame(
        {
            "id": [1, 2],
            "date": ["2020-01-01", "2020-01-02"],
            "value": [10, value],
        }
    )
    with pytest.raises(ValueError, match="must contain only finite numeric values"):
        validate_lab_values(lab_values)


# endregion

# region tests for validate_cohorts


def test_validate_cohorts_raises_error_for_empty_file():
    cohorts = pd.DataFrame(
        {
            "id": [],
            "member_1": [],
            "member_2": [],
        }
    )
    with pytest.raises(
        ValueError,
        match=r"Cohorts file must have at least one row\.",
    ):
        validate_cohorts(cohorts)


def test_validate_cohorts_raises_error_for_missing_required_columns():
    cohorts = pd.DataFrame(
        {
            "wrong_id": [1, 2],
            "member_1": [2, 3],
            "member_2": [3, 4],
        }
    )
    with pytest.raises(
        KeyError,
        match="Cohorts is missing required columns",
    ):
        validate_cohorts(cohorts)


def test_validate_cohorts_raises_error_for_too_few_cohort_members():
    cohorts = pd.DataFrame(
        {
            "id": [1, 2],
            "member_1": [2, 3],
        }
    )
    with pytest.raises(
        ValueError,
        match="Cohorts file must have at least two member columns in addition to",
    ):
        validate_cohorts(cohorts)


def test_validate_cohorts_raises_error_for_missing_values_in_columns():
    cohorts = pd.DataFrame(
        {
            "id": [1, 2],
            "member_1": [2, None],
            "member_2": [3, 4],
        }
    )
    with pytest.raises(
        ValueError,
        match="Cohorts contain missing values in required columns",
    ):
        validate_cohorts(cohorts)


def test_validate_cohorts_accepts_custom_id_column_name():
    cohorts = pd.DataFrame(
        {
            "custom_id": [1, 2],
            "member_1": [2, 3],
            "member_2": [3, 4],
        }
    )
    validate_cohorts(cohorts, id_col="custom_id")


def test_validate_cohorts_accepts_different_member_column_names():
    cohorts = pd.DataFrame(
        {
            "id": [1, 2],
            "a": [2, 3],
            "b": [3, 4],
        }
    )
    validate_cohorts(cohorts)


def test_validate_cohorts_raises_error_for_duplicate_ids():
    cohorts = pd.DataFrame(
        {
            "id": [1, 1, 2, 3],
            "member_1": [2, 3, 1, 1],
            "member_2": [3, 4, 2, 4],
        }
    )
    with pytest.raises(
        ValueError,
        match="Cohorts cannot contain duplicate values in the `id_col` column",
    ):
        validate_cohorts(cohorts)


def test_validate_cohorts_raises_error_for_repeated_cohort_member():
    cohorts = pd.DataFrame(
        {
            "id": [1, 2],
            "member_1": [2, 3],
            "member_2": [2, 4],
        }
    )
    with pytest.raises(
        ValueError,
        match="Cohort members cannot be repeated within a single cohort",
    ):
        validate_cohorts(cohorts)


# endregion

# region: tests for load_query_inputs


def test_load_query_inputs_loads_both_files(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text(
        "id\tdate\tvalue\n1\t2020-01-01\t10\n2\t2020-01-02\t20\n3\t2020-01-03\t30\n4\t2020-01-04\t40"
    )

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n1\t2\t3\n2\t3\t4")

    lab_values, cohorts = load_query_inputs(lab_values_file, cohorts_file)

    assert lab_values.shape == (4, 3)
    assert cohorts.shape == (2, 3)


def test_load_query_inputs_raises_error_if_error_in_lab_values(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text(
        "id\tdate\twrong_name\n1\t2020-01-01\t10\n2\t2020-01-02\t20"
    )

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n1\t2\t3\n2\t3\t4")

    with pytest.raises(
        KeyError,
        match="Lab values is missing required columns",
    ):
        load_query_inputs(lab_values_file, cohorts_file)


def test_load_query_inputs_raises_error_if_error_in_cohorts(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text("id\tdate\tvalue\n1\t2020-01-01\t10\n2\t2020-01-02\t20")

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("wrong_name\tmember_1\tmember_2\n1\t2\t3\n2\t3\t1")

    with pytest.raises(
        KeyError,
        match="Cohorts is missing required columns",
    ):
        load_query_inputs(lab_values_file, cohorts_file)


def test_load_query_inputs_raises_error_for_members_not_in_lab_values(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text("id\tdate\tvalue\n1\t2020-01-01\t10\n2\t2020-01-02\t20")

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n1\t2\t3\n3\t4\t5")

    with pytest.raises(ValueError, match="Cohort members not found in lab values"):
        load_query_inputs(lab_values_file, cohorts_file)


def test_load_query_inputs_accepts_cohort_ids_not_in_lab_values(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text("id\tdate\tvalue\n1\t2020-01-01\t10\n2\t2020-01-02\t20")

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n3\t1\t2")

    _, cohorts = load_query_inputs(lab_values_file, cohorts_file)

    assert cohorts["id"].tolist() == ["3"]


def test_load_query_inputs_accepts_lab_values_ids_not_in_cohorts(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text(
        "id\tdate\tvalue\n1\t2020-01-01\t10\n2\t2020-01-02\t20\n3\t2020-01-03\t30\n4\t2020-01-04\t40"
    )

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n1\t2\t3")

    lab_values, cohorts = load_query_inputs(lab_values_file, cohorts_file)

    assert lab_values.shape == (4, 3)
    assert cohorts.shape == (1, 3)


def test_load_query_inputs_removes_time_information_from_dates(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text(
        "id\tdate\tvalue\n1\t2020-01-01 12:34:56\t10\n2\t2020-01-02 23:45:01\t20\n3\t2020-01-03 00:00:00\t30"
    )

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n1\t2\t3")

    lab_values, _ = load_query_inputs(lab_values_file, cohorts_file)

    assert all(isinstance(d, date) for d in lab_values["date"])


def test_load_query_inputs_raises_error_for_invalid_date_format_in_lab_values(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text(
        "id\tdate\tvalue\n1\t2020-01-01\t10\n2\tinvalid-date\t20"
    )

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n1\t2\t3")

    with pytest.raises(
        ValueError,
        match="Invalid date format in column",
    ):
        load_query_inputs(lab_values_file, cohorts_file)


@pytest.mark.parametrize(
    "lab_values_cols, id_col, date_col, value_col",
    [
        ("person_id\tdate\tvalue", "person_id", "date", "value"),
        ("id\tDATES\tvalue", "id", "DATES", "value"),
        ("id\tdate\tMeasure", "id", "date", "Measure"),
        ("ID\tDATE\tVALUE", "ID", "DATE", "VALUE"),
    ],
)
def test_load_query_inputs_accepts_custom_column_names(
    tmp_path,
    lab_values_cols,
    id_col,
    date_col,
    value_col,
):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text(
        f"{lab_values_cols}\n1\t2020-01-01\t10\n2\t2020-01-02\t20\n3\t2020-01-03\t30"
    )

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text(f"{id_col}\tmember_1\tmember_2\n1\t2\t3")

    lab_values, cohorts = load_query_inputs(
        lab_values_file,
        cohorts_file,
        id_col=id_col,
        date_col=date_col,
        value_col=value_col,
    )

    assert list(lab_values.columns) == [id_col, date_col, value_col]
    assert list(cohorts.columns) == [id_col, "member_1", "member_2"]
    assert lab_values.shape == (3, 3)
    assert cohorts.shape == (1, 3)


def test_load_query_inputs_raises_error_for_invalid_custom_column_names(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text("id\tdate\tvalue\n1\t2020-01-01\t10\n2\t2020-01-02\t20")

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n1\t2\t3")

    with pytest.raises(
        KeyError,
        match="Lab values is missing required columns",
    ):
        load_query_inputs(
            lab_values_file,
            cohorts_file,
            id_col="wrong_id",
            date_col="date",
            value_col="value",
        )


def test_load_query_inputs_raises_error_for_mismatched_id_column_names(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text("id\tdate\tvalue\n1\t2020-01-01\t10\n2\t2020-01-02\t20")

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("diff_id\tmember_1\tmember_2\n1\t2\t3")

    with pytest.raises(
        KeyError,
        match="Cohorts is missing required columns",
    ):
        load_query_inputs(lab_values_file, cohorts_file)


def test_load_query_inputs_recognizes_different_string_same_numeric_ids(tmp_path):
    lab_values_file = tmp_path / "lab_values.tsv"
    lab_values_file.write_text(
        "id\tdate\tvalue\n01\t2020-01-01\t10\n1\t2020-01-02\t20\n2\t2020-01-03\t30"
    )

    cohorts_file = tmp_path / "cohorts.tsv"
    cohorts_file.write_text("id\tmember_1\tmember_2\n01\t2\t1\n1\t01\t2")

    lab_values, cohorts = load_query_inputs(lab_values_file, cohorts_file)

    assert list(lab_values["id"]) == ["01", "1", "2"]
    assert list(cohorts["id"]) == ["01", "1"]


# endregion


# region: tests for PCs


def make_pcs() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": ["A", "B", "C"],
            "PC2": [0.5, 0.6, 0.7],
            "PC10": [1.0, 1.1, 1.2],
            "PC1": [0.1, 0.2, 0.3],
            "ancestry": ["x", "y", "z"],
        }
    )


def test_get_pc_columns_returns_pc_columns_in_numeric_order():
    assert get_pc_columns(make_pcs()) == ["PC1", "PC2", "PC10"]


def test_get_pc_columns_limits_to_first_n_pcs():
    assert get_pc_columns(make_pcs(), n_pcs=2) == ["PC1", "PC2"]


@pytest.mark.parametrize("n_pcs", [0, 3])
def test_get_pc_columns_raises_error_for_unavailable_n_pcs(n_pcs):
    # PC3 is missing, so n_pcs=3 can't be satisfied even though 3 PCs exist
    with pytest.raises(ValueError, match="requires columns PC1 through"):
        get_pc_columns(make_pcs(), n_pcs=n_pcs)


def test_validate_pcs_raises_error_for_no_pc_columns():
    pcs = pd.DataFrame({"id": ["A"], "pc_1": [0.1]})
    with pytest.raises(KeyError, match="at least one column named"):
        validate_pcs(pcs)


def test_validate_pcs_raises_error_for_duplicate_ids():
    pcs = make_pcs()
    pcs.loc[1, "id"] = "A"
    with pytest.raises(ValueError, match="duplicate values"):
        validate_pcs(pcs)


def test_validate_pcs_raises_error_for_missing_values():
    pcs = make_pcs()
    pcs.loc[1, "PC2"] = None
    with pytest.raises(ValueError, match="PCs contain missing values"):
        validate_pcs(pcs)


@pytest.mark.parametrize("bad_value", ["abc", float("inf")])
def test_validate_pcs_raises_error_for_non_numeric_or_infinite_values(bad_value):
    pcs = make_pcs().astype({"PC1": object})
    pcs.loc[1, "PC1"] = bad_value
    with pytest.raises(ValueError, match="finite numeric values"):
        validate_pcs(pcs)


def test_validate_pcs_ignores_unused_columns():
    pcs = make_pcs()
    pcs.loc[1, "ancestry"] = None
    validate_pcs(pcs)


def test_load_pcs_keeps_ids_as_strings(tmp_path):
    pcs_path = tmp_path / "pcs.tsv"
    pd.DataFrame({"id": ["01", "1"], "PC1": [0.1, 0.2]}).to_csv(
        pcs_path, sep="\t", index=False
    )

    pcs = load_pcs(pcs_path)

    assert list(pcs["id"]) == ["01", "1"]


def test_load_pcs_accepts_lowercase_pc_columns(tmp_path):
    pcs_path = tmp_path / "pcs.tsv"
    pd.DataFrame({"id": ["A", "B"], "pc1": [0.1, 0.2], "pc2": [0.3, 0.4]}).to_csv(
        pcs_path, sep="\t", index=False
    )

    pcs = load_pcs(pcs_path, n_pcs=2)

    assert list(pcs.columns) == ["id", "PC1", "PC2"]


def test_load_pcs_raises_error_for_same_pc_column_in_both_cases(tmp_path):
    pcs_path = tmp_path / "pcs.tsv"
    pd.DataFrame({"id": ["A", "B"], "pc1": [0.1, 0.2], "PC1": [0.3, 0.4]}).to_csv(
        pcs_path, sep="\t", index=False
    )

    with pytest.raises(ValueError, match="both upper and lower case"):
        load_pcs(pcs_path)


# endregion
