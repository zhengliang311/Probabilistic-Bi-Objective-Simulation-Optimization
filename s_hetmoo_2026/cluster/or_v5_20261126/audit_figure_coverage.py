"""Zero-new-simulation audit of per-design OOS point-array coverage in engineering figures.

Inspects merged ED-Staff-24 and Microgrid-BESS-24 JSONL archives on GPU2 and outputs an exact
per-(case, budget, method) table documenting:
  - n_runs (always 20)
  - has_full_point_arrays (both oos_f12 and oos_viol_probs present)
  - missing_point_arrays
  - recovered_via_oos_f12_feas (missing full arrays, but n_feas_strict > 0 and n_feas_strict == n_feas_tol)
  - runs_with_strict_feas (n_feas_strict > 0)
  - strict_feas_runs_included_in_pareto
  - strict_feas_runs_omitted_from_pareto (n_feas_strict > 0 yet unavailable to strict pooled front)
  - omitted_seeds
  - cdf_mode ("plan_level" if all 180 runs at that budget have oos_viol_probs else "run_mean_risk")
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path


CASES = (
    ("ED-Staff-24", "results_ed24_v23_20seeds/ed24_runs.jsonl"),
    ("Microgrid-BESS-24", "results_microgrid24_caiso2024_20seeds/microgrid24_runs.jsonl"),
)


def audit_case(case_name: str, jsonl_path: Path) -> list[dict]:
    records = [
        json.loads(line)
        for line in jsonl_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_budget = defaultdict(list)
    for r in records:
        by_budget[int(r["budget"])].append(r)

    rows = []
    for budget in sorted(by_budget):
        b_recs = by_budget[budget]
        all_have_arrays = all(("oos_f12" in r and "oos_viol_probs" in r) for r in b_recs)
        cdf_mode = "plan_level_exceedance" if all_have_arrays else "run_mean_exceedance"
        by_method = defaultdict(list)
        for r in b_recs:
            by_method[r["method"]].append(r)
        for method in sorted(by_method):
            m_runs = sorted(by_method[method], key=lambda x: int(x["seed"]))
            n_runs = len(m_runs)
            has_arr = 0
            recov = 0
            strict_runs = 0
            included = 0
            omitted_seeds = []
            for r in m_runs:
                n_fs = int(r.get("n_feas_strict", 0))
                n_ft = int(r.get("n_feas_tol", -1))
                if n_fs > 0:
                    strict_runs += 1
                if "oos_f12" in r and "oos_viol_probs" in r:
                    has_arr += 1
                    if n_fs > 0:
                        included += 1
                else:
                    if n_fs > 0:
                        if n_fs == n_ft and len(r.get("oos_f12_feas", [])) > 0:
                            recov += 1
                            included += 1
                        else:
                            omitted_seeds.append(int(r["seed"]))
            rows.append(
                {
                    "case": case_name,
                    "budget": budget,
                    "method": method,
                    "n_runs": n_runs,
                    "has_full_point_arrays": has_arr,
                    "missing_point_arrays": n_runs - has_arr,
                    "recovered_via_oos_f12_feas": recov,
                    "runs_with_strict_feas": strict_runs,
                    "strict_feas_runs_included_in_pareto": included,
                    "strict_feas_runs_omitted_from_pareto": len(omitted_seeds),
                    "omitted_seeds": ",".join(str(s) for s in omitted_seeds),
                    "cdf_mode": cdf_mode,
                }
            )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, required=True)
    args = parser.parse_args()

    all_rows = []
    for case_name, rel in CASES:
        all_rows.extend(audit_case(case_name, args.results_root / rel))

    out_dir = args.results_root / "publication_details"
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "figure_coverage_audit.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)

    summary = {
        "total_cells": len(all_rows),
        "total_missing_point_arrays": sum(r["missing_point_arrays"] for r in all_rows),
        "total_recovered_via_oos_f12_feas": sum(r["recovered_via_oos_f12_feas"] for r in all_rows),
        "total_strict_feas_runs_omitted_from_pareto": sum(
            r["strict_feas_runs_omitted_from_pareto"] for r in all_rows
        ),
        "omitted_cells": [r for r in all_rows if r["strict_feas_runs_omitted_from_pareto"] > 0],
        "rows": all_rows,
    }
    json_path = out_dir / "figure_coverage_audit.json"
    json_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k != "rows"},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
