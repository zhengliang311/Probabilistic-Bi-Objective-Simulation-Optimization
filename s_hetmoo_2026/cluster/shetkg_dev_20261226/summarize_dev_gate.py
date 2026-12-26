"""Remote zero-conflict aggregator & Go/No-Go gate evaluator for Stage-2 SHetKG Dev Gate."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=str)
    parser.add_argument("--shards-dir", required=True, type=str)
    parser.add_argument("--out-dir", required=True, type=str)
    args = parser.parse_args()

    m_data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    expected_keys = {it["item_key"]: it for it in m_data["items"]}
    records: Dict[str, Dict[str, Any]] = {}
    dups = 0

    for p in sorted(Path(args.shards_dir).glob("shard_*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            k = obj["_item_key"]
            if k not in expected_keys:
                raise ValueError(f"Unexpected item key {k} in {p}")
            if k in records:
                dups += 1
            records[k] = obj

    missing = sorted(set(expected_keys) - set(records))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    groups: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    for rec in records.values():
        groups[(rec["problem"], int(rec["budget"]), rec["method"])].append(rec)

    summary_rows = []
    for (prob, budget, method), recs in sorted(groups.items()):
        is_ops = prob in ("ED-Staff-24", "Microgrid-BESS-24")
        hvs = [r["oos_hv_strict"] if is_ops else r["hv_ratio"] for r in recs]
        cvrs = [r["oos_cvr_strict"] if is_ops else r["cvr"] for r in recs]
        igds = [r["igd_feas"] for r in recs if not is_ops and r.get("igd_feas") is not None]
        lvs = [r["logvar3_rmse"] for r in recs if not is_ops and r.get("logvar3_rmse") is not None]
        reps = [r["extra"].get("n_seq_rep", 0) for r in recs]
        recs_n = [r["n_rec"] for r in recs]
        wall = [r["wall_time_sec"] for r in recs]
        spec_rate = float(np.mean([1.0 if r["extra"].get("basis") == "spectral" else 0.0 for r in recs]))
        mu_d0 = [r["extra"].get("mu_delta0", 0.0) for r in recs if "mu_delta0" in r.get("extra", {})]
        nv3 = [r["extra"].get("n_var3_terms", 0) for r in recs if "n_var3_terms" in r.get("extra", {})]

        # Unified Bayes-risk utility proxy: HV * (1 - CVR) or raw HV & CVR
        row = {
            "problem": prob,
            "budget": budget,
            "method": method,
            "n_seeds": len(recs),
            "hv_mean": round(float(np.mean(hvs)), 6 if is_ops else 4),
            "hv_std": round(float(np.std(hvs)), 6 if is_ops else 4),
            "cvr_mean": round(float(np.mean(cvrs)), 4),
            "igd_mean": round(float(np.mean(igds)), 4) if igds else "",
            "lv3_rmse": round(float(np.mean(lvs)), 3) if lvs else "",
            "n_rec_mean": round(float(np.mean(recs_n)), 1),
            "rep_mean": round(float(np.mean(reps)), 1),
            "spec_rate": round(spec_rate, 2),
            "mu_d0_mean": round(float(np.mean(mu_d0)), 3) if mu_d0 else "",
            "nv3_mean": round(float(np.mean(nv3)), 1) if nv3 else "",
            "wall_sec": round(float(np.mean(wall)), 1),
        }
        summary_rows.append(row)

    csv_path = out_dir / "dev_gate_summary.csv"
    if summary_rows:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
            w.writeheader()
            w.writerows(summary_rows)

    cert = {
        "expected": len(expected_keys),
        "found": len(records),
        "missing_count": len(missing),
        "duplicate_lines": dups,
        "missing_sample": missing[:10],
    }
    (out_dir / "MERGE_CERT.json").write_text(json.dumps(cert, indent=2), encoding="utf-8")
    print(json.dumps(cert, indent=2))
    print(f"Summary written to {csv_path} ({len(summary_rows)} rows).")


if __name__ == "__main__":
    main()
