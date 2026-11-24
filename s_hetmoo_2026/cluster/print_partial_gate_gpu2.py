"""Print live summary of completed Gate-3B records on GPU2."""
from __future__ import annotations
import glob, json, sys
import numpy as np

shards_dir = sys.argv[1]
recs = [json.loads(line) for p in sorted(glob.glob(f"{shards_dir}/*.jsonl")) for line in open(p, encoding="utf-8") if line.strip()]
print(f"Loaded {len(recs)} verified Gate-3B records")

for tt, lbl in [("ed24", "ED-Staff-24"), ("microgrid24", "Microgrid-BESS-24")]:
    sub = [r for r in recs if r["_task_type"] == tt]
    for b in sorted({int(r["budget"]) for r in sub}):
        print(f"\n=== {lbl} (N={b}) ===")
        for m in sorted({r["method"] for r in sub if int(r["budget"]) == b}):
            it = [r for r in sub if int(r["budget"]) == b and r["method"] == m]
            shv = np.mean([x["oos_hv_strict"] for x in it])
            scvr = 100.0 * np.mean([x["oos_cvr_strict"] for x in it])
            mv = 100.0 * np.mean([x["oos_mean_viol"] for x in it])
            nrec = np.mean([x["n_rec"] for x in it])
            print(f"  {m:22s} n={len(it)} StrictHV={shv:.4f} StrictCVR={scvr:5.1f}% MeanViol={mv:5.2f}% n_rec={nrec:5.1f}")

for prob, b in sorted({(r["problem"], int(r["budget"])) for r in recs if r["_task_type"] == "phase4"}):
    print(f"\n=== {prob} (N={b}) ===")
    for m in sorted({r["method"] for r in recs if r["_task_type"] == "phase4" and r["problem"] == prob and int(r["budget"]) == b}):
        it = [r for r in recs if r["_task_type"] == "phase4" and r["problem"] == prob and int(r["budget"]) == b and r["method"] == m]
        hv = 100.0 * np.mean([x["hv_ratio"] for x in it])
        cvr = 100.0 * np.mean([x["cvr"] for x in it])
        rmse = np.mean([x["logvar3_rmse"] for x in it])
        nrec = np.mean([x["n_rec"] for x in it])
        rhos = [x["extra"].get("rho3") for x in it if isinstance(x.get("extra"), dict) and x["extra"].get("rho3") is not None]
        rm = f"{np.mean(rhos):.3f}" if rhos else "-"
        print(f"  {m:22s} n={len(it)} HV={hv:6.2f}% CVR={cvr:5.2f}% RMSE={rmse:.4f} n_rec={nrec:5.1f} rho3={rm}")
