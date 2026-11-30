"""Summarize Stage-0 5-Seed Stress-Gate Pilot shards on HPC (compact stdout + JSON only)."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shards-dir", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    args = parser.parse_args()

    recs = []
    for p in sorted(args.shards_dir.glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                recs.append(json.loads(line))

    synth = defaultdict(list)
    eng = defaultdict(list)
    for r in recs:
        tt = r.get("_task_type")
        if tt == "phase4":
            synth[(r["problem"], int(r["budget"]))].append(r)
        else:
            eng[(r["problem"], int(r["budget"]))].append(r)

    summary = {"total_records": len(recs), "synthetic": {}, "engineering": {}}

    print(f"=== STAGE-0 PILOT SUMMARY ({len(recs)} records) ===")
    print("\n--- SYNTHETIC (5 seeds: 4000..4004) ---")
    for (p, b), items in sorted(synth.items()):
        hvs = [float(x["hv_ratio"]) for x in items]
        gds = [float(x["gd_feas"]) for x in items if x.get("gd_feas") is not None]
        igds = [float(x["igd_feas"]) for x in items if x.get("igd_feas") is not None]
        cvrs = [float(x["cvr"]) for x in items]
        lvs = [float(x["logvar3_rmse"]) for x in items if x.get("logvar3_rmse") is not None]
        rhos = [float((x.get("extra") or {}).get("rho3", 0.0)) for x in items]
        s2r = [float((x.get("extra") or {}).get("s2_rep", 0.0)) for x in items]
        ws = [float(x["wall_time_sec"]) for x in items]
        row = {
            "n_seeds": len(items),
            "hv_mean": round(float(np.mean(hvs)), 4),
            "hv_std": round(float(np.std(hvs, ddof=1)), 4) if len(hvs) > 1 else 0.0,
            "gd_mean": round(float(np.mean(gds)), 4) if gds else None,
            "igd_mean": round(float(np.mean(igds)), 4) if igds else None,
            "cvr_mean": round(float(np.mean(cvrs)), 4),
            "lv3_rmse": round(float(np.mean(lvs)), 4) if lvs else None,
            "rho3_mean": round(float(np.mean(rhos)), 3),
            "s2_rep_mean": round(float(np.mean(s2r)), 1),
            "wall_sec": round(float(np.mean(ws)), 1),
        }
        summary["synthetic"][f"{p}|N{b}"] = row
        print(
            f"  {p:16s} N={b:3d} (n={len(items)}) | HV={row['hv_mean']*100:5.2f}%±{row['hv_std']*100:4.2f}% "
            f"| GD={row['gd_mean']:.4f} IGD={row['igd_mean']:.4f} | CVR={row['cvr_mean']*100:5.2f}% "
            f"| lvRMSE={row['lv3_rmse']:.3f} rho3={row['rho3_mean']:.3f} s2rep={row['s2_rep_mean']:4.1f} wall={row['wall_sec']:5.1f}s"
        )

    print("\n--- ENGINEERING (5 seeds, 1000-day CRN OOS) ---")
    for (p, b), items in sorted(eng.items()):
        hvs = [float(x["oos_hv_strict"]) for x in items]
        cvrs = [float(x["oos_cvr_strict"]) for x in items]
        mvs = [float(x["oos_mean_viol"]) for x in items]
        nrec = [float(x["n_rec"]) for x in items]
        rhos = [float((x.get("extra") or {}).get("rho3", 0.0)) for x in items]
        s2r = [float((x.get("extra") or {}).get("s2_rep", 0.0)) for x in items]
        ws = [float(x["wall_time_sec"]) for x in items]
        row = {
            "n_seeds": len(items),
            "oos_hv_strict_mean": round(float(np.mean(hvs)), 4),
            "oos_hv_strict_std": round(float(np.std(hvs, ddof=1)), 4) if len(hvs) > 1 else 0.0,
            "oos_cvr_strict_mean": round(float(np.mean(cvrs)), 4),
            "oos_mean_viol": round(float(np.mean(mvs)), 4),
            "n_rec_mean": round(float(np.mean(nrec)), 1),
            "rho3_mean": round(float(np.mean(rhos)), 3),
            "s2_rep_mean": round(float(np.mean(s2r)), 1),
            "wall_sec": round(float(np.mean(ws)), 1),
        }
        summary["engineering"][f"{p}|N{b}"] = row
        print(
            f"  {p:17s} N={b:3d} (n={len(items)}) | OOS_HV={row['oos_hv_strict_mean']:.4f}±{row['oos_hv_strict_std']:.4f} "
            f"| CVR={row['oos_cvr_strict_mean']*100:5.2f}% mviol={row['oos_mean_viol']:.4f} n_rec={row['n_rec_mean']:4.1f} "
            f"| rho3={row['rho3_mean']:.3f} s2rep={row['s2_rep_mean']:4.1f} wall={row['wall_sec']:5.1f}s"
        )

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
