"""Zero-simulation GPU2 forensic audit fix & OR-v8 figure re-renderer.

Fixes the OR-v7 forensic field-read bug (`max_r.get("hv", 0.0)` -> strict `max_r["hv_feas"]`)
directly from the existing verified OR-v7 merged JSONL archives on GPU2 (0 new simulations),
asserts exact consistency `|hv_feas / true_hv - hv_ratio| <= 5e-6` (6-decimal JSONL float rounding) across all 5,400 synthetic runs,
and re-renders all 5 OR-v8 vector PDF figures with unified `mu_1(x)` / `mu_2(x)` objective symbols.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


def _read_jsonl(path: Path):
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def recompute_forensic_audit(or_v7_merged_root: Path, out_json: Path) -> dict:
    # Load existing verified audit to preserve exact stage3_diff block verbatim
    prev_audit = json.loads((or_v7_merged_root / "SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json").read_text(encoding="utf-8"))

    phase4_rows = _read_jsonl(or_v7_merged_root / "results_phase4_20seeds" / "phase4_runs.jsonl")
    ed24_rows = _read_jsonl(or_v7_merged_root / "results_ed24_v23_20seeds" / "ed24_runs.jsonl")
    mg24_rows = _read_jsonl(or_v7_merged_root / "results_microgrid24_caiso2024_20seeds" / "microgrid24_runs.jsonl")

    if len(phase4_rows) != 5400:
        raise ValueError(f"Expected 5,400 synthetic phase4 runs, found {len(phase4_rows)}")

    by_prob = defaultdict(list)
    max_ratio_consistency_err = 0.0
    for r in phase4_rows:
        if "hv_feas" not in r or "true_hv" not in r or "hv_ratio" not in r:
            raise KeyError(f"Missing required HV field in record: {r.get('_item_key')}")
        hv_feas = float(r["hv_feas"])
        true_hv = float(r["true_hv"])
        hv_ratio = float(r["hv_ratio"])
        if true_hv <= 0:
            raise ValueError(f"Non-positive true_hv in {r.get('_item_key')}: {true_hv}")
        err = abs(hv_feas / true_hv - hv_ratio)
        if err > 5e-6:
            raise ValueError(
                f"HV consistency mismatch at {r.get('_item_key')}: "
                f"hv_feas={hv_feas}, true_hv={true_hv}, hv_ratio={hv_ratio}, err={err}"
            )
        max_ratio_consistency_err = max(max_ratio_consistency_err, err)
        by_prob[r["problem"]].append(r)

    per_problem = {}
    global_max_ratio = -1.0
    global_max_info = None
    for prob in sorted(by_prob):
        recs = by_prob[prob]
        max_r = max(recs, key=lambda x: float(x["hv_ratio"]))
        ratio_val = float(max_r["hv_ratio"])
        hv_feas_val = float(max_r["hv_feas"])
        true_hv_val = float(max_r["true_hv"])
        gt1 = sum(1 for r in recs if float(r["hv_ratio"]) > 1.0)
        gt1_eps = sum(1 for r in recs if float(r["hv_ratio"]) > 1.0 + 1e-6)
        if ratio_val > global_max_ratio:
            global_max_ratio = ratio_val
            global_max_info = {
                "problem": prob,
                "method": max_r["method"],
                "budget": int(max_r["budget"]),
                "seed": int(max_r["seed"]),
                "hv_ratio": ratio_val,
                "true_hv": true_hv_val,
                "hv_feas": hv_feas_val,
                "achieved_hv": hv_feas_val,
                "ratio_reconstruction_abs_err": abs(hv_feas_val / true_hv_val - ratio_val),
            }
        per_problem[prob] = {
            "n_runs": len(recs),
            "max_hv_ratio": ratio_val,
            "max_hv_feas": hv_feas_val,
            "true_hv": true_hv_val,
            "max_method": max_r["method"],
            "max_budget": int(max_r["budget"]),
            "max_seed": int(max_r["seed"]),
            "count_gt_1_0": gt1,
            "count_gt_1_0_plus_1e6": gt1_eps,
        }

    # Re-verify BoTorch exception-fallback telemetry strictly from merged JSONL
    bt_by_task = {}
    tot_att = 0
    tot_fb = 0
    observed_extra_keys = set()
    for tt, rows in (("phase4", phase4_rows), ("ed24", ed24_rows), ("microgrid24", mg24_rows)):
        bt = [r for r in rows if r.get("method") == "BoTorch-qLogNEHVI"]
        for r in bt:
            observed_extra_keys.update((r.get("extra") or {}).keys())
        att = sum(int(round(float((r.get("extra") or {})["qlog_attempts"]))) for r in bt)
        fb = sum(int(round(float((r.get("extra") or {})["qlog_fallbacks"]))) for r in bt)
        tot_att += att
        tot_fb += fb
        bt_by_task[tt] = {
            "n_runs": len(bt),
            "qlog_attempts_total": att,
            "qlog_exception_fallbacks_total": fb,
            "exception_fallback_rate": (fb / att) if att > 0 else 0.0,
            "runs_with_any_exception_fallback": sum(
                1 for r in bt if float((r.get("extra") or {})["qlog_fallbacks"]) > 0
            ),
        }

    out = {
        "audit_revision": "or_v8_20261128_zero_sim_fix",
        "source_merged_root": str(or_v7_merged_root),
        "new_simulations_run": 0,
        "synthetic_single_run_hv_ratio": {
            "total_synthetic_runs": len(phase4_rows),
            "max_ratio_consistency_abs_err": max_ratio_consistency_err,
            "global_max": global_max_info,
            "per_problem": per_problem,
        },
        "botorch_qlognehvi_exception_fallback_audit": {
            "note": "Counts qlog_fallbacks recorded by exception handler during per-step native qLogNEHVI attempts; non-finite/flat tie-breaks are not incremented in qlog_fallbacks.",
            "total_runs": sum(v["n_runs"] for v in bt_by_task.values()),
            "observed_extra_keys": sorted(observed_extra_keys),
            "total_qlog_attempts": tot_att,
            "total_qlog_exception_fallbacks": tot_fb,
            "overall_exception_fallback_rate": (tot_fb / tot_att) if tot_att > 0 else 0.0,
            "by_task_type": bt_by_task,
        },
        "or_v7_vs_or_v6_stage3_joint_c1_c2_diff": prev_audit["or_v7_vs_or_v6_stage3_rerun_diff"],
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--or-v7-merged-root", required=True, type=Path)
    parser.add_argument("--out-root", required=True, type=Path)
    args = parser.parse_args()

    out_json = args.out_root / "SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json"
    audit = recompute_forensic_audit(args.or_v7_merged_root, out_json)
    print("FORENSIC_AUDIT_FIXED:", json.dumps(audit["synthetic_single_run_hv_ratio"]["global_max"]))

    fig_dir = args.out_root / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            sys.executable, "-u", "-m", "paper.generate_or_v8_figures",
            "--results-root", str(args.or_v7_merged_root),
            "--out-dir", str(fig_dir),
        ],
        check=True,
    )
    print("OR_V8_FIGURES_DONE:", sorted(p.name for p in fig_dir.glob("*.pdf")))


if __name__ == "__main__":
    main()
