"""Automated descriptive longitudinal comparison across 71b49b0 (OR-v4), OR-v5, OR-v6, and OR-v7.

Explicitly notes that each revision uses its own native reference normalization and comparator
implementations (descriptive comparison, not identical-evaluator rerun across old revisions).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path


def _load_rev_metrics(merged: Path) -> dict:
    p4_path = merged / "results_phase4_20seeds" / "phase4_summary.csv"
    ed_path = merged / "results_ed24_v23_20seeds" / "ed24_full_summary.csv"
    mg_path = merged / "results_microgrid24_caiso2024_20seeds" / "microgrid24_full_summary.csv"

    p4 = list(csv.DictReader(p4_path.open(encoding="utf-8")))
    ed = {(int(r["budget"]), r["method"]): r for r in csv.DictReader(ed_path.open(encoding="utf-8"))}
    mg = {(int(r["budget"]), r["method"]): r for r in csv.DictReader(mg_path.open(encoding="utf-8"))}

    def _syn_mean(budget: int, method: str, col: str) -> float:
        sub = [float(r[col]) for r in p4 if int(r["budget"]) == budget and r["method"] == method]
        return sum(sub) / len(sub) if sub else float("nan")

    return {
        "syn_shet_hv_500": 100.0 * _syn_mean(500, "S-HetMOO", "hv_ratio_mean"),
        "syn_shet_cvr_500": 100.0 * _syn_mean(500, "S-HetMOO", "cvr_mean"),
        "syn_shet_hv_800": 100.0 * _syn_mean(800, "S-HetMOO", "hv_ratio_mean"),
        "syn_shet_cvr_800": 100.0 * _syn_mean(800, "S-HetMOO", "cvr_mean"),
        "syn_shet_rmse_800": _syn_mean(800, "S-HetMOO", "logvar3_rmse_mean"),
        "syn_pool_hv_800": 100.0 * _syn_mean(800, "Pooled-S-MOO", "hv_ratio_mean"),
        "syn_pool_cvr_800": 100.0 * _syn_mean(800, "Pooled-S-MOO", "cvr_mean"),
        "ed_shet_hv_500": float(ed[(500, "S-HetMOO")]["oos_hv_strict_mean"]),
        "ed_shet_cvr_500": 100.0 * float(ed[(500, "S-HetMOO")]["oos_cvr_strict_mean"]),
        "ed_shet_hv_800": float(ed[(800, "S-HetMOO")]["oos_hv_strict_mean"]),
        "ed_shet_cvr_800": 100.0 * float(ed[(800, "S-HetMOO")]["oos_cvr_strict_mean"]),
        "ed_pool_hv_800": float(ed[(800, "Pooled-S-MOO")]["oos_hv_strict_mean"]),
        "mg_shet_hv_500": float(mg[(500, "S-HetMOO")]["oos_hv_strict_mean"]),
        "mg_shet_cvr_500": 100.0 * float(mg[(500, "S-HetMOO")]["oos_cvr_strict_mean"]),
        "mg_shet_hv_800": float(mg[(800, "S-HetMOO")]["oos_hv_strict_mean"]),
        "mg_shet_cvr_800": 100.0 * float(mg[(800, "S-HetMOO")]["oos_cvr_strict_mean"]),
        "mg_pool_hv_800": float(mg[(800, "Pooled-S-MOO")]["oos_hv_strict_mean"]),
    }


def main() -> None:
    repo = Path(__file__).resolve().parents[2]
    revs = [
        ("OR-v4 (71b49b0)", repo / "results_or_v4_20261124" / "merged"),
        ("OR-v5 (8410fd2)", repo / "results_or_v5_20261126" / "merged"),
        ("OR-v6 (0acef13)", repo / "results_or_v6_20261126" / "merged"),
        ("OR-v7/v8 (canonical, 0 new sim in OR-v8)", repo / "results_or_v8_20261128" / "merged"),
    ]
    out = {}
    for label, path in revs:
        if path.is_dir():
            out[label] = _load_rev_metrics(path)
    out_path = Path(__file__).resolve().parent / "LONGITUDINAL_COMPARISON_ORv4_to_ORv8.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
