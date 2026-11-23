"""
Quick Engineering Pilot on ED-Staff-24 (24-Hour Cyclic Emergency Department DES, d=24, N=300):
Compares S-HetMOO (with DCT spectral prior + pure-error micro-rep + tail calibration + Stage-3 OCBA)
against Pooled-S-MOO, GaussPlugin-S-HetMOO, and Tan-GPR-KG-Fixed, with 200-day independent OOS validation.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from baselines.sota_baselines import TanGPRKGScalableBaseline, wrap_s_hetmoo
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig


def main() -> None:
    prob = EDStaffing24Problem(tau_p90_wait_hr=0.75, alpha=0.05)
    budget = 300
    seeds = [3001, 3002, 3003]

    methods = [
        ("S-HetMOO (Full)", lambda s: wrap_s_hetmoo(prob, SHetMOOConfig(total_budget=budget), s, "S-HetMOO")),
        (
            "Pooled-S-MOO",
            lambda s: wrap_s_hetmoo(
                prob, SHetMOOConfig(total_budget=budget, use_heteroscedastic=False), s, "Pooled-S-MOO"
            ),
        ),
        (
            "GaussPlugin-S-HetMOO",
            lambda s: wrap_s_hetmoo(
                prob, SHetMOOConfig(total_budget=budget, use_tail_calibration=False), s, "GaussPlugin"
            ),
        ),
        ("Tan-GPR-KG-Fixed", lambda s: TanGPRKGScalableBaseline(prob, total_budget=budget).run(s)),
    ]

    print(f"[ED-Staff-24 Pilot] d=24, N={budget}, {len(seeds)} seeds, 200-day independent OOS validation")
    summary = []
    for name, fn in methods:
        hvs, cvrs, max_vs, qs, rhos, walls = [], [], [], [], [], []
        for s in seeds:
            r = fn(s)
            rec_x = np.unique(r.recommended_x, axis=0)
            f12_oos, viol_oos, _ = prob.evaluate_oos(rec_x, n_oos=200, seed=77000 + s)
            feas_oos = viol_oos <= prob.alpha + 0.015  # 200-day binomial tolerance ~0.015
            cvr = float(1.0 - np.mean(feas_oos))
            if np.any(feas_oos):
                ff = f12_oos[feas_oos]
                hv = compute_hv_2d(ff[pareto_nondominated_mask(ff)], prob.hv_ref)
            else:
                hv = 0.0
            hvs.append(hv)
            cvrs.append(cvr)
            max_vs.append(float(np.max(viol_oos)))
            qs.append(float(r.extra.get("calibrated_q", np.nan)))
            rhos.append(float(r.extra.get("rho3", np.nan)))
            walls.append(r.wall_time_sec)
        row = {
            "method": name,
            "oos_feas_hv_mean": round(float(np.mean(hvs)), 4),
            "oos_feas_hv_std": round(float(np.std(hvs, ddof=1)), 4),
            "oos_cvr_mean": round(float(np.mean(cvrs)), 4),
            "oos_max_viol_mean": round(float(np.mean(max_vs)), 4),
            "cal_q_mean": round(float(np.nanmean(qs)), 3) if np.any(np.isfinite(qs)) else None,
            "rho3_mean": round(float(np.nanmean(rhos)), 3) if np.any(np.isfinite(rhos)) else None,
            "wall_sec": round(float(np.mean(walls)), 2),
        }
        summary.append(row)
        print(
            f"  {name:22s} | OOS Feas HV={row['oos_feas_hv_mean']:.4f}±{row['oos_feas_hv_std']:.4f} "
            f"| OOS CVR={row['oos_cvr_mean']:.3f} | MaxViol={row['oos_max_viol_mean']:.3f} "
            f"| cal_q={row['cal_q_mean']} | rho3={row['rho3_mean']} | wall={row['wall_sec']:.1f}s"
        )

    out = Path(__file__).resolve().parent / "ed24_pilot_summary.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
