"""Generate exact three-revision longitudinal comparison (7cf4bf9 vs. 71b49b0 vs. OR-v5)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALL_SYN = [
    "Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth", "HD-Sparse-20", "HD-Sparse-50",
    "HD-Nonlin-20", "HD-Spectral-30", "HD-Spectral-30-Permuted", "HD-Skewed-20", "Homo-Null-20",
]


def _read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    revs = [
        ("7cf4bf9", ROOT / "results_revision_20261124"),
        ("71b49b0", ROOT / "results_or_v4_20261124/merged"),
        ("OR-v5", ROOT / "results_or_v5_20261126/merged"),
    ]
    p4 = {}
    ed = {}
    mg = {}
    abl = {}
    for name, rdir in revs:
        p4[name] = {(r["problem"], int(r["budget"]), r["method"]): r for r in _read_csv(rdir / "results_phase4_20seeds/phase4_summary.csv")}
        ed[name] = {(int(r["budget"]), r["method"]): r for r in _read_csv(rdir / "results_ed24_v23_20seeds/ed24_full_summary.csv")}
        mg[name] = {(int(r["budget"]), r["method"]): r for r in _read_csv(rdir / "results_microgrid24_caiso2024_20seeds/microgrid24_full_summary.csv")}
        abl[name] = {(r["suite"], r["problem"], r["variant"]): r for r in _read_csv(rdir / "results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv")}

    lines = ["# Three-Revision Longitudinal Comparison (`7cf4bf9` vs. `71b49b0` vs. `OR-v5`)", ""]
    lines.append("## 1. Synthetic 10-Problem Averages (`S-HetMOO`, 20 Paired Seeds)")
    lines.append("| Budget | `7cf4bf9` (HV / CVR / RMSE) | `71b49b0` (HV / CVR / RMSE) | **`OR-v5` (HV / CVR / RMSE)** |")
    lines.append("|---|---:|---:|---:|")
    for b in (300, 500, 800):
        vals = []
        for name, _ in revs:
            rs = [p4[name][(p, b, "S-HetMOO")] for p in ALL_SYN]
            hv = 100.0 * sum(float(r["hv_ratio_mean"]) for r in rs) / 10.0
            cvr = 100.0 * sum(float(r["cvr_mean"]) for r in rs) / 10.0
            rm = sum(float(r["logvar3_rmse_mean"]) for r in rs) / 10.0
            vals.append(f"{hv:.2f}% / {cvr:.2f}% / {rm:.3f}")
        lines.append(f"| N={b} | {vals[0]} | {vals[1]} | **{vals[2]}** |")

    lines.append("\n## 2. Synthetic Per-Problem at N=800 (`S-HetMOO`)")
    lines.append("| Benchmark | `7cf4bf9` | `71b49b0` | **`OR-v5`** | `OR-v5` Pooled | `OR-v5` R1 |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for p in ALL_SYN:
        def _fmt(lut, m):
            r = lut[(p, 800, m)]
            return f"{100*float(r['hv_ratio_mean']):.2f}% ({100*float(r['cvr_mean']):.2f}%, {float(r['logvar3_rmse_mean']):.3f})"
        lines.append(f"| `{p}` | {_fmt(p4['7cf4bf9'], 'S-HetMOO')} | {_fmt(p4['71b49b0'], 'S-HetMOO')} | **{_fmt(p4['OR-v5'], 'S-HetMOO')}** | {_fmt(p4['OR-v5'], 'Pooled-S-MOO')} | {_fmt(p4['OR-v5'], 'R1-ZeroRep-S-HetMOO')} |")

    lines.append("\n## 3. Operational Case Studies (`S-HetMOO`, Strict 5% OOS)")
    lines.append("| Case (Budget) | `7cf4bf9` (HV / CVR5 / AllF / mMax / wMax / |A|) | `71b49b0` | **`OR-v5`** |")
    lines.append("|---|---|---|---|")
    for cname, lut_map, prec in [("ED-Staff-24", ed, 4), ("Microgrid-BESS-24", mg, 5)]:
        for b in (300, 500, 800):
            cols = []
            for name, _ in revs:
                r = lut_map[name][(b, "S-HetMOO")]
                cols.append(
                    f"{float(r['oos_hv_strict_mean']):.{prec}f}±{float(r['oos_hv_strict_std']):.{prec}f} / "
                    f"{100*float(r['oos_cvr_strict_mean']):.2f}% / {100*float(r['all_rec_feasible_strict_rate']):.1f}% / "
                    f"{100*float(r['mean_run_max_viol_prob']):.2f}% / {100*float(r['worst_run_max_viol_prob']):.2f}% / {float(r['n_rec_mean']):.2f}"
                )
            lines.append(f"| {cname} (N={b}) | {cols[0]} | {cols[1]} | **{cols[2]}** |")

    lines.append("\n## 4. Component Ablations at N=500 (HV / CVR / RMSE)")
    lines.append("| Problem | Variant | `7cf4bf9` | `71b49b0` | **`OR-v5`** |")
    lines.append("|---|---|---:|---:|---:|")
    abl_keys = [
        ("HD-Nonlin-20", "Full S-HetMOO (v2.3)"),
        ("HD-Nonlin-20", "NoHet (Pooled-S-MOO)"),
        ("HD-Nonlin-20", "NoRep-NoOCBA"),
        ("HD-Skewed-20", "Full S-HetMOO (v2.3)"),
        ("HD-Skewed-20", "NoHet (Pooled-S-MOO)"),
        ("HD-Skewed-20", "NoRep-NoOCBA"),
        ("HD-Skewed-20", "NoTailCal (GaussPlugin)"),
        ("HD-Spectral-30", "Full S-HetMOO (v2.3)"),
        ("HD-Spectral-30", "NoHet (Pooled-S-MOO)"),
        ("HD-Spectral-30", "NoSpectralPrior (Box)"),
    ]
    for p, v in abl_keys:
        cols = []
        for name, _ in revs:
            r = abl[name][("ablation", p, v)]
            cols.append(f"{float(r['hv_pct_mean']):.2f}% / {float(r['cvr_pct_mean']):.2f}% / {float(r['logvar3_rmse_mean']):.3f}")
        lines.append(f"| `{p}` | `{v}` | {cols[0]} | {cols[1]} | **{cols[2]}** |")

    out_path = ROOT / "results_or_v5_20261126/merged/publication_details/longitudinal_comparison_3revs.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
