"""Exact coverage and two-witness report optimization for fixed archives."""

from .coverage_dp import (
    CoverageSolution,
    NeutralL2Solution,
    RealizedUtilityBreakdown,
    coverage_and_deletions,
    evaluate_neutral_l2,
    evaluate_sharp_w,
    forbid_pair_value,
    realized_utilities,
    solve_coverage_all_deletions,
    solve_coverage_cubic_ref,
    solve_neutral_l2,
)
from ._coverage_dp_c import solve_batch_coverage_w, solve_batch_neutral_l2

__all__ = [
    "CoverageSolution", "NeutralL2Solution", "RealizedUtilityBreakdown",
    "coverage_and_deletions", "evaluate_neutral_l2", "evaluate_sharp_w",
    "forbid_pair_value", "realized_utilities", "solve_batch_coverage_w",
    "solve_batch_neutral_l2", "solve_coverage_all_deletions",
    "solve_coverage_cubic_ref", "solve_neutral_l2",
]
