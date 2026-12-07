"""Functions to build genetically matched cohorts."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
from scipy.spatial import cKDTree

from .io import get_pc_columns

DEFAULT_N_PCS = 10
MIN_MAF = 0.05
# plink2 --indep-pairwise window size (variants), step size (variants), r^2
LD_PRUNE = ("50", "5", "0.2")


def run_plink2(*args: str) -> None:
    try:
        subprocess.run(["plink2", *args], check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"plink2 failed:\n{e.stdout}\n{e.stderr}") from e


# TODO: revisit & revise this method later, especially if want to re-generate
# AoU PCs
def compute_pcs(
    vcf_path: str | Path,
    n_pcs: int = DEFAULT_N_PCS,
    *,
    id_col: str = "id",
) -> pd.DataFrame:
    """Simple computation of genetic PCs from a VCF with plink2."""
    if shutil.which("plink2") is None:
        raise RuntimeError(
            "plink2 not found on PATH; it's needed to compute PCs from --vcf. "
            "Install it with `conda install -c bioconda plink2` or see the README."
        )
    with tempfile.TemporaryDirectory() as tmp_dir:
        prefix = str(Path(tmp_dir) / "genotypes")
        run_plink2(
            "--vcf", str(vcf_path),
            "--snps-only", "just-acgt",
            "--max-alleles", "2",
            "--maf", str(MIN_MAF),
            "--set-all-var-ids", "@:#:$r:$a",
            "--autosome",
            "--make-pgen",
            "--out", prefix,
        )  # fmt: skip
        run_plink2("--pfile", prefix, "--indep-pairwise", *LD_PRUNE, "--out", prefix)
        run_plink2(
            "--pfile", prefix,
            "--extract", f"{prefix}.prune.in",
            "--pca", str(n_pcs),
            "--out", prefix,
        )  # fmt: skip

        pcs = pd.read_csv(f"{prefix}.eigenvec", sep="\t", dtype={"#IID": str})

    # plink2 writes "#IID PC1 .. PCN" for VCF input
    return pcs.rename(columns={"#IID": id_col})


def build_pc_cohorts(
    pcs: pd.DataFrame,
    k_neighbors: int = 100,
    *,
    id_col: str = "id",
    n_pcs: int | None = None,
    ids: list[str] | None = None,
    member_ids: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Get each individual's `k_neighbors` nearest neighbors by Euclidean
    distance in genetic PC space.

    Cohorts are built for `ids` with members drawn from `member_ids`; each
    defaults to everyone in `pcs`.
    """
    if k_neighbors < 2:
        raise ValueError("`k_neighbors` must be at least 2.")
    for name, subset in [("ids", ids), ("member_ids", member_ids)]:
        missing = set(subset or []) - set(pcs[id_col])
        if missing:
            raise ValueError(
                f"Individuals in `{name}` not found in PCs: {', '.join(missing)}"
            )
    queries = pcs if ids is None else pcs[pcs[id_col].isin(ids)]
    pool = pcs if member_ids is None else pcs[pcs[id_col].isin(member_ids)]
    if k_neighbors >= len(pool):
        raise ValueError(
            f"`k_neighbors` ({k_neighbors}) must be less than the number of "
            f"possible cohort members ({len(pool)})."
        )

    pc_columns = get_pc_columns(pcs, n_pcs=n_pcs)
    pool_matrix = pool[pc_columns].to_numpy(dtype=float)
    query_matrix = queries[pc_columns].to_numpy(dtype=float)
    pool_ids = pool[id_col].to_numpy()
    query_ids = queries[id_col].to_numpy()
    n_indv = len(query_ids)

    distances, indices = cKDTree(pool_matrix).query(query_matrix, k=k_neighbors + 1)

    # Remove self if present, otherwise remove farthest neighbor
    is_self = pool_ids[indices] == query_ids[:, None]
    is_self[~is_self.any(axis=1), -1] = True
    keep = ~is_self
    indices = indices[keep].reshape(n_indv, k_neighbors)
    distances = distances[keep].reshape(n_indv, k_neighbors)

    ranks = range(1, k_neighbors + 1)
    cohorts = pd.DataFrame(pool_ids[indices], columns=[f"member_{i}" for i in ranks])
    cohorts.insert(0, id_col, query_ids)
    cohort_distances = pd.DataFrame(distances, columns=[f"dist_{i}" for i in ranks])
    cohort_distances.insert(0, id_col, query_ids)

    return cohorts, cohort_distances


def build_genosis_cohorts(
    vcf_path: str | Path,
    k_neighbors: int = 100,
    *,
    id_col: str = "id",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """TODO: to be implemented."""
    raise NotImplementedError("GenoSiS cohorts are not implemented yet.")
