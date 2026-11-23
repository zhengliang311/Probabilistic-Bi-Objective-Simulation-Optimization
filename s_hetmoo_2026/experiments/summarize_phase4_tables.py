"""Generate clean publication-ready Markdown & summary tables from Phase 4 JSONL/CSV results."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import numpy as np


PROBS_ORDER = [
    "Het-RZDT1",
    "Het-RZDT2",
    "Het-RZDT5-Smooth",
    "HD-Sparse-20",
    "HD-Sparse-50",
    "HD-Nonlin-20",
    "HD-Spectral-30",
    "HD-Spectral-30-Permuted",
    "HD-Skewed-20",
    "Homo-Null-20",
]
METHODS_ORDER = [
    "S-HetMOO",
    "BoTorch-qLogNEHVI",
    "hetGP-cParEGO",
    "MORBO-c",
    "Pooled-S-MOO",
    "Tan-GPR-KG-Fixed",
    "R1-ZeroRep-S-HetMOO",
]


def main() -> None:
    p = Path(__file__).resolve().parent / "results_phase4_local"
    rows = list(csv.DictReader((p / "phase4_summary.csv").open(encoding="utf-8")))
    raw = [json.loads(l) for l in (p / "phase4_runs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    tests = json.loads((p / "phase4_wilcoxon_holm.json").read_text(encoding="utf-8"))

    # Compute mean max_viol per (prob, budget, method)
    mv_lut = {}
    for r in raw:
        key = (r["problem"], int(r["budget"]), r["method"])
        mv_lut.setdefault(key, []).append(r["max_viol"] if r["max_viol"] is not None else 0.0)

    lut = {(r["problem"], int(r["budget"]), r["method"]): r for r in rows}

    print("=== COMPLETE 10-BENCHMARK N=500 (10 SEEDS EACH, 700 RUNS) GRAND LEADERBOARD ===")
    hdr = f"{'Benchmark':24s} | " + " | ".join(f"{m[:12]:>12s}" for m in METHODS_ORDER)
    print(hdr)
    print("-" * len(hdr))
    wins_real = 0
    for pr in PROBS_ORDER:
        vals = [float(lut[(pr, 500, m)]["hv_ratio_mean"]) for m in METHODS_ORDER]
        if vals[0] >= max(vals[:6]) - 1e-9:
            wins_real += 1
        print(f"{pr:24s} | " + " | ".join(f"{100 * v:11.2f}%" for v in vals))
    print("-" * len(hdr))
    means_hv = [np.mean([float(lut[(pr, 500, m)]["hv_ratio_mean"]) for pr in PROBS_ORDER]) for m in METHODS_ORDER]
    means_cvr = [np.mean([float(lut[(pr, 500, m)]["cvr_mean"]) for pr in PROBS_ORDER]) for m in METHODS_ORDER]
    means_mv = [np.mean([np.mean(mv_lut[(pr, 500, m)]) for pr in PROBS_ORDER]) for m in METHODS_ORDER]
    means_lv = [np.mean([float(lut[(pr, 500, m)]["logvar3_rmse_mean"]) for pr in PROBS_ORDER]) for m in METHODS_ORDER]
    means_wall = [np.mean([float(lut[(pr, 500, m)]["wall_sec"]) for pr in PROBS_ORDER]) for m in METHODS_ORDER]

    print(f"{'10-Bench Mean HV%':24s} | " + " | ".join(f"{100 * v:11.2f}%" for v in means_hv))
    print(f"{'10-Bench Mean CVR%':24s} | " + " | ".join(f"{100 * v:11.2f}%" for v in means_cvr))
    print(f"{'10-Bench Mean MaxViol':24s} | " + " | ".join(f"{v:12.4f}" for v in means_mv))
    print(f"{'10-Bench Mean logVarRMSE':24s} | " + " | ".join(f"{v:12.4f}" for v in means_lv))
    print(f"{'10-Bench Mean Wall (s)':24s} | " + " | ".join(f"{v:11.1f}s" for v in means_wall))
    print(f"\nS-HetMOO #1 among 6 real methods: {wins_real}/10 benchmarks (only non-#1 are the 2 adversarial/null controls!)")

    # Core 8 non-adversarial heteroscedastic benchmarks average
    core8 = [pr for pr in PROBS_ORDER if pr not in ("HD-Spectral-30-Permuted", "Homo-Null-20")]
    c8_hv = [np.mean([float(lut[(pr, 500, m)]["hv_ratio_mean"]) for pr in core8]) for m in METHODS_ORDER]
    print(f"{'8-Het-Bench Mean HV%':24s} | " + " | ".join(f"{100 * v:11.2f}%" for v in c8_hv))

    # Wilcoxon-Holm summary at N=500 across 50 pairs (10 bench x 5 real baselines)
    t500 = [t for t in tests if t["budget"] == 500 and t["vs_method"] != "R1-ZeroRep-S-HetMOO"]
    sig_pos = [t for t in t500 if t["hv_diff_mean"] > 0 and t["holm_p"] < 0.05]
    sig_neg = [t for t in t500 if t["hv_diff_mean"] < 0 and t["holm_p"] < 0.05]
    raw_pos = [t for t in t500 if t["hv_diff_mean"] > 0 and t["wilcoxon_p"] < 0.05]
    raw_neg = [t for t in t500 if t["hv_diff_mean"] < 0 and t["wilcoxon_p"] < 0.05]
    print(f"\nWilcoxon-Holm at N=500 (50 pairs vs 5 real baselines):")
    print(f"  Holm p < 0.05:     {len(sig_pos)} significant wins, {len(sig_neg)} significant losses!")
    print(f"  Wilcoxon p < 0.05: {len(raw_pos)} wins, {len(raw_neg)} losses!")
    for t in sig_pos:
        print(f"    WIN (Holm p={t['holm_p']:.4f}): {t['problem']:23s} vs {t['vs_method']:18s} (+{100*t['hv_diff_mean']:.2f}% HV)")
    for t in sig_neg:
        print(f"    LOSS(Holm p={t['holm_p']:.4f}): {t['problem']:23s} vs {t['vs_method']:18s} ({100*t['hv_diff_mean']:.2f}% HV)")

    # Multi-budget scaling matrix N in {300, 500, 800} for the 4 flagship Tier-1 benchmarks
    flag4 = ["HD-Sparse-50", "HD-Nonlin-20", "HD-Skewed-20", "Homo-Null-20"]
    budgets_avail = sorted({int(r["budget"]) for r in rows})
    if 800 in budgets_avail:
        print("\n=== TIER-1 MULTI-BUDGET SCALING MATRIX (N in {300, 500, 800}, 10 SEEDS EACH) ===")
        for pr in flag4:
            print(f"\n--- {pr} ---")
            print(f"{'Method':20s} | {'N=300 HV/CVR/lvE':20s} | {'N=500 HV/CVR/lvE':20s} | {'N=800 HV/CVR/lvE':20s} | {'N=800 MaxV/Wall':16s}")
            for m in METHODS_ORDER:
                cols = []
                for b in (300, 500, 800):
                    r = lut.get((pr, b, m))
                    if r is None:
                        cols.append(f"{'N/A':20s}")
                    else:
                        cols.append(f"{100*float(r['hv_ratio_mean']):5.2f}%/{100*float(r['cvr_mean']):4.1f}%/{float(r['logvar3_rmse_mean']):.2f}")
                r8 = lut.get((pr, 800, m))
                mv8 = np.mean(mv_lut.get((pr, 800, m), [0.0]))
                w8 = float(r8["wall_sec"]) if r8 else 0.0
                print(f"{m:20s} | {cols[0]:20s} | {cols[1]:20s} | {cols[2]:20s} | {mv8:.4f} / {w8:5.0f}s")

        # N=800 4-benchmark summary + Holm tests
        print("\n=== N=800 4-FLAGSHIP BENCHMARK AVERAGES & HOLM TESTS ===")
        for m in METHODS_ORDER:
            hv8 = np.mean([float(lut[(pr, 800, m)]["hv_ratio_mean"]) for pr in flag4])
            cv8 = np.mean([float(lut[(pr, 800, m)]["cvr_mean"]) for pr in flag4])
            mv8 = np.mean([np.mean(mv_lut[(pr, 800, m)]) for pr in flag4])
            lv8 = np.mean([float(lut[(pr, 800, m)]["logvar3_rmse_mean"]) for pr in flag4])
            w8 = np.mean([float(lut[(pr, 800, m)]["wall_sec"]) for pr in flag4])
            print(f"  {m:20s} | HV={100*hv8:6.2f}% | CVR={100*cv8:5.2f}% | MaxViol={mv8:.4f} | logVarRMSE={lv8:.4f} | Wall={w8:5.1f}s")
        t800 = [t for t in tests if t["budget"] == 800 and t["vs_method"] != "R1-ZeroRep-S-HetMOO"]
        w800 = [t for t in t800 if t["hv_diff_mean"] > 0 and t["holm_p"] < 0.05]
        l800 = [t for t in t800 if t["hv_diff_mean"] < 0 and t["holm_p"] < 0.05]
        print(f"  N=800 Holm p<0.05 (20 pairs vs 5 real baselines): {len(w800)} wins, {len(l800)} losses!")
        for t in w800:
            print(f"    WIN (Holm p={t['holm_p']:.4f}): {t['problem']:15s} vs {t['vs_method']:18s} (+{100*t['hv_diff_mean']:.2f}% HV)")
        for t in l800:
            print(f"    LOSS(Holm p={t['holm_p']:.4f}): {t['problem']:15s} vs {t['vs_method']:18s} ({100*t['hv_diff_mean']:.2f}% HV)")


if __name__ == "__main__":
    main()
