"""Input-output helpers for the pers_cohort_query package."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd


def _validate_not_empty(df: pd.DataFrame, name: str) -> None:
    if df.empty:
        raise ValueError(f"{name} file must have at least one row.")


def _validate_required_columns(
    df: pd.DataFrame, required_columns: set[str], name: str
) -> None:
    missing_columns = required_columns - set(df.columns)
    if missing_columns:
        raise KeyError(
            f"{name} is missing required columns: {', '.join(sorted(missing_columns))}"
        )


def _validate_no_missing_values(
    df: pd.DataFrame, required_columns: set[str], name: str
) -> None:
    na_columns = df[list(required_columns)].isna().any()
    if na_columns.any():
        raise ValueError(
            f"{name} contain missing values in required columns: "
            f"{', '.join(na_columns[na_columns].index)}"
        )


def validate_lab_values(
    lab_values: pd.DataFrame,
    *,
    id_col: str = "id",
    date_col: str = "date",
    value_col: str = "value",
) -> tuple[pd.Series, pd.Series]:
    """Validate the lab values DataFrame, returning the parsed `date_col` and
    `value_col` columns.
    """
    _validate_not_empty(lab_values, "Lab values")
    required_columns = {id_col, date_col, value_col}
    _validate_required_columns(lab_values, required_columns, "Lab values")
    _validate_no_missing_values(lab_values, required_columns, "Lab values")

    try:
        dates = pd.to_datetime(lab_values[date_col], errors="raise", format="mixed")
    except ValueError as e:
        raise ValueError(f"Invalid date format in column '{date_col}': {e}") from e

    try:
        values = pd.to_numeric(lab_values[value_col], errors="raise")
    except ValueError as e:
        raise ValueError(
            f"Column '{value_col}' must contain only finite numeric values."
        ) from e

    if not np.isfinite(values).all():
        raise ValueError(
            f"Column '{value_col}' must contain only finite numeric values."
        )

    return dates, values


def validate_cohorts(
    cohorts: pd.DataFrame,
    *,
    id_col: str = "id",
):
    _validate_not_empty(cohorts, "Cohorts")

    required_columns = {id_col}
    _validate_required_columns(cohorts, required_columns, "Cohorts")
    _validate_no_missing_values(cohorts, cohorts.columns, "Cohorts")

    member_columns = [col for col in cohorts.columns if col != id_col]
    if len(member_columns) < 2:
        raise ValueError(
            "Cohorts file must have at least two member columns in addition to "
            "the `id_col` column."
        )

    if cohorts[id_col].duplicated().any():
        raise ValueError(
            "Cohorts cannot contain duplicate values in the `id_col` column."
        )

    member_values = cohorts[member_columns].to_numpy()
    id_values = cohorts[[id_col]].to_numpy()

    self_membership = (member_values == id_values).any(axis=1)
    if self_membership.any():
        bad_id = cohorts.loc[self_membership, id_col].iloc[0]
        raise ValueError(f"Person '{bad_id}' is in their own cohort.")

    sorted_members = np.sort(member_values, axis=1)
    has_duplicates = (sorted_members[:, :-1] == sorted_members[:, 1:]).any(axis=1)
    if has_duplicates.any():
        raise ValueError("Cohort members cannot be repeated within a single cohort.")


def get_pc_columns(pcs: pd.DataFrame, *, n_pcs: int | None = None) -> list[str]:
    """Return the `PC<number>` column names in numeric order, limited to the
    first `n_pcs` if given.
    """
    pc_columns = sorted(
        pcs.columns[pcs.columns.str.fullmatch(r"PC\d+")], key=lambda c: int(c[2:])
    )
    if not pc_columns:
        raise KeyError("PCs file must have at least one column named `PC<number>`.")
    if n_pcs is None:
        return pc_columns

    expected_columns = [f"PC{i}" for i in range(1, n_pcs + 1)]
    if n_pcs < 1 or pc_columns[:n_pcs] != expected_columns:
        raise ValueError(
            f"`n_pcs` ({n_pcs}) requires columns PC1 through PC{n_pcs} in the PCs file."
        )
    return expected_columns


def validate_pcs(
    pcs: pd.DataFrame,
    *,
    id_col: str = "id",
    n_pcs: int | None = None,
) -> None:
    _validate_not_empty(pcs, "PCs")
    _validate_required_columns(pcs, {id_col}, "PCs")
    pc_columns = get_pc_columns(pcs, n_pcs=n_pcs)
    required_columns = {id_col, *pc_columns}
    _validate_no_missing_values(pcs, required_columns, "PCs")

    if pcs[id_col].duplicated().any():
        raise ValueError("PCs cannot contain duplicate values in the `id_col` column.")

    try:
        pc_values = pcs[pc_columns].apply(pd.to_numeric, errors="raise")
    except ValueError as e:
        raise ValueError("PC columns must contain only finite numeric values.") from e

    if not np.isfinite(pc_values.to_numpy()).all():
        raise ValueError("PC columns must contain only finite numeric values.")


def load_pcs(
    pcs_path: str | Path,
    *,
    id_col: str = "id",
    n_pcs: int | None = None,
) -> pd.DataFrame:
    """Load and validate the genetic PCs input TSV file, with columns `id_col`
    and `PC1`..`PCN` (or `pc1`..`pcN`, which are renamed to uppercase).
    """
    pcs = pd.read_csv(pcs_path, sep="\t", dtype={id_col: str})
    pcs = pcs.rename(
        columns={
            col: col.upper()
            for col in pcs.columns
            if col != id_col and re.fullmatch(r"pc\d+", col)
        }
    )
    if pcs.columns.duplicated().any():
        raise ValueError(
            "PCs file cannot contain the same PC column in both upper and lower case."
        )
    validate_pcs(pcs, id_col=id_col, n_pcs=n_pcs)
    return pcs


def load_query_inputs(
    lab_values_path: str | Path,
    cohorts_path: str | Path,
    *,
    id_col: str = "id",
    date_col: str = "date",
    value_col: str = "value",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load and validate the lab values and cohort input TSV files, ensuring
    all cohort members have lab values. Individuals given a cohort don't need
    lab values.

    Returns a lab values DataFrame with at least columns `id_col`, `date_col`,
    and `value_col`, and a cohorts DataFrame with at least columns `id_col` and two
    or more columns listing cohort members.
    """
    lab_values = pd.read_csv(lab_values_path, sep="\t", dtype={id_col: str})
    parsed_dates, parsed_values = validate_lab_values(
        lab_values, id_col=id_col, date_col=date_col, value_col=value_col
    )
    cohorts = pd.read_csv(cohorts_path, sep="\t", dtype=str)
    validate_cohorts(cohorts, id_col=id_col)

    # Remove time information since downstream only uses dates
    lab_values[date_col] = parsed_dates.dt.date
    lab_values[value_col] = parsed_values

    cohort_member_columns = [column for column in cohorts.columns if column != id_col]
    member_ids = set(cohorts[cohort_member_columns].to_numpy().ravel())
    missing_in_lab = member_ids - set(lab_values[id_col])
    if missing_in_lab:
        raise ValueError(
            f"Cohort members not found in lab values: {', '.join(missing_in_lab)}"
        )

    return lab_values, cohorts


def load_ids(ids_path: str | Path, *, id_col: str = "id") -> list[str]:
    """Load and validate an IDs TSV file with column `id_col`."""
    ids = pd.read_csv(ids_path, sep="\t", dtype={id_col: str})
    _validate_not_empty(ids, "IDs")
    _validate_required_columns(ids, {id_col}, "IDs")
    _validate_no_missing_values(ids, {id_col}, "IDs")
    return ids[id_col].unique().tolist()
