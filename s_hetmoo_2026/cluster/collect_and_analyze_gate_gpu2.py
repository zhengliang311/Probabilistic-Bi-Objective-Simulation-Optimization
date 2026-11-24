"""
Collect, strictly validate, and summarize Stage-3 Gate Verification (`gate_v3_pilot`)
on GPU2 jump/analysis server.

Guarantees zero shard/item confusion:
  1. Verifies every expected `.done.json` and `.jsonl` shard against `gate_v3_pilot.json`.
  2. Verifies 270/270 unique item keys, exact budgets, and zero corrupt/duplicate conflicts.
  3. Prints & writes structured Gate A (Operational Strict 5%) and Gate B (Synthetic) tables
     and `GATE_AUDIT_CERTIFICATE.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from cluster.verify_and_merge_or_v3 import _load_and_verify_wave


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--shards-dir", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()

    records_map, status = _load_and_verify_wave(args.manifest, args.shards_dir)
    records = [records_map[k] for k in sorted(records_map)]
    args.out_dir.mkdir(parents=True, exist_ok=True)

    merged_jsonl = args.out_dir / "gate_v3_verified.jsonl"
    with merged_jsonl.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, allow_nan=False) + "\n")
    digest = hashlib.sha256(merged_jsonl.read_bytes()).hexdigest()

    lines: List[str] = []
    lines.append("# Stage-3 Gate Verification Summary (OR-v3, 2026-11-23)")
    lines.append(f"- Verified items: `{len(records)} / {status['expected_reruns']}` (`sha256={digest[:16]}`)")
    lines.append("")
    lines.append("## Gate A: Operational Case Studies (Strict 5% Primary Criterion, n_oos=1000)")

    for tt, label in [("ed24", "ED-Staff-24"), ("microgrid24", "Microgrid-BESS-24")]:
        sub = [r for r in records if r["_task_type"] == tt]
        for b in sorted({int(r["budget"]) for r in sub}):
            lines.append(f"\n### {label} (N = {b}, 5 seeds)")
            lines.append("| Method | Strict HV | Tol HV | Strict CVR | Mean Viol | n_rec | q_cal | rho3 |")
            lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
            for m in sorted({r["method"] for r in sub if int(r["budget"]) == b}):
                items = [r for r in sub if int(r["budget"]) == b and r["method"] == m]
                shv = float(np.mean([x["oos_hv_strict"] for x in items]))
                thv = float(np.mean([x["oos_hv_tol"] for x in items]))
                scvr = float(np.mean([x["oos_cvr_strict"] for x in items]))
                mv = float(np.mean([x["oos_mean_viol"] for x in items]))
                nrec = float(np.mean([x["n_rec"] for x in items]))
                qs = [x["extra"].get("calibrated_q") for x in items if isinstance(x.get("extra"), dict) and x["extra"].get("calibrated_q") is not None]
                rhos = [x["extra"].get("rho3") for x in items if isinstance(x.get("extra"), dict) and x["extra"].get("rho3") is not None]
                qm = f"{np.mean(qs):.3f}" if qs else "-"
                rm = f"{np.mean(rhos):.3f}" if rhos else "-"
                lines.append(f"| {m} | {shv:.4f} | {thv:.4f} | {100*scvr:.1f}% | {100*mv:.2f}% | {nrec:.1f} | {qm} | {rm} |")

    lines.append("\n## Gate B: Synthetic Diagnostic Benchmarks (5 seeds)")
    sub_syn = [r for r in records if r["_task_type"] == "phase4"]
    for prob, b in sorted({(r["problem"], int(r["budget"])) for r in sub_syn}):
        lines.append(f"\n### {prob} (N = {b}, 5 seeds)")
        lines.append("| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for m in sorted({r["method"] for r in sub_syn if r["problem"] == prob and int(r["budget"]) == b}):
            items = [r for r in sub_syn if r["problem"] == prob and int(r["budget"]) == b and r["method"] == m]
            hvr = 100.0 * float(np.mean([x["hv_ratio"] for x in items]))
            cvr = 100.0 * float(np.mean([x["cvr"] for x in items]))
            vrm = float(np.mean([x["logvar3_rmse"] for x in items]))
            nrec = float(np.mean([x["n_rec"] for x in items]))
            rhos = [x["extra"].get("rho3") for x in items if isinstance(x.get("extra"), dict) and x["extra"].get("rho3") is not None]
            rm = f"{np.mean(rhos):.3f}" if rhos else "-"
            lines.append(f"| {m} | {hvr:.2f}% | {cvr:.2f}% | {vrm:.4f} | {nrec:.1f} | {rm} |")

    report_md = "\n".join(lines) + "\n"
    (args.out_dir / "GATE_V3_REPORT.md").write_text(report_md, encoding="utf-8")
    cert = {
        "status": "complete",
        "verified_count": len(records),
        "sha256": digest,
        "wave_status": status,
    }
    (args.out_dir / "GATE_AUDIT_CERTIFICATE.json").write_text(json.dumps(cert, indent=2), encoding="utf-8")
    print(report_md)


if __name__ == "__main__":
    main()
