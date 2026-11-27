"""Generate exact longitudinal comparison from 71b49b0 (OR-v4) -> 8410fd2 (OR-v5) -> OR-v6."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALL_SYN = [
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
ALL_SYN_METHODS = [
    "S-HetMOO",
    "Pooled-S-MOO",
    "R1-ZeroRep-S-HetMOO",
    "SAASBO-cMOO",
    "BoTorch-qLogNEHVI",
    "SK-MOO-MOCBA",
    "hetGP-cParEGO",
    "Tan-GPR-KG-Fixed",
    "MORBO-c",
]
ALL_ENG_METHODS = [
    "S-HetMOO",
    "Pooled-S-MOO",
    "GaussPlugin-S-HetMOO",
    "R1-ZeroRep-S-HetMOO",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
    "Tan-GPR-KG-Fixed",
    "MORBO-c",
]


def _read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    revs = [
        ("71b49b0 (OR-v4)", ROOT / "results_or_v4_20261124/merged"),
        ("8410fd2 (OR-v5)", ROOT / "results_or_v5_20261126/merged"),
        ("OR-v6", ROOT / "results_or_v6_20261126/merged"),
    ]
    p4, ed, mg, abl = {}, {}, {}, {}
    for name, rdir in revs:
        p4[name] = {
            (r["problem"], int(r["budget"]), r["method"]): r
            for r in _read_csv(rdir / "results_phase4_20seeds/phase4_summary.csv")
        }
        ed[name] = {
            (int(r["budget"]), r["method"]): r
            for r in _read_csv(rdir / "results_ed24_v23_20seeds/ed24_full_summary.csv")
        }
        mg[name] = {
            (int(r["budget"]), r["method"]): r
            for r in _read_csv(rdir / "results_microgrid24_caiso2024_20seeds/microgrid24_full_summary.csv")
        }
        abl[name] = {
            (r["suite"], r["problem"], r["variant"]): r
            for r in _read_csv(rdir / "results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv")
        }

    lines = [
        "# Longitudinal Numerical Comparison (`71b49b0 [OR-v4]` -> `8410fd2 [OR-v5]` -> `OR-v6`)",
        "",
        "All entries are generated directly from verified 20-seed merged CSV summaries under "
        "`results_or_v4_20261124/merged/`, `results_or_v5_20261126/merged/`, and `results_or_v6_20261126/merged/`.",
        "",
        "## 1. Synthetic 10-Problem Averages Across Budgets (`S-HetMOO`, 20 Paired Seeds)",
        "| Budget | `71b49b0` (HV / CVR / RMSE) | `OR-v5` (HV / CVR / RMSE) | **`OR-v6` (HV / CVR / RMSE)** |",
        "|---|---:|---:|---:|",
    ]
    for b in (300, 500, 800):
        vals = []
        for name, _ in revs:
            rs = [p4[name][(p, b, "S-HetMOO")] for p in ALL_SYN]
            hv = 100.0 * sum(float(r["hv_ratio_mean"]) for r in rs) / 10.0
            cvr = 100.0 * sum(float(r["cvr_mean"]) for r in rs) / 10.0
            rm = sum(float(r["logvar3_rmse_mean"]) for r in rs) / 10.0
            vals.append(f"{hv:.2f}% / {cvr:.2f}% / {rm:.3f}")
        lines.append(f"| N={b} | {vals[0]} | {vals[1]} | **{vals[2]}** |")

    lines.extend([
        "",
        "## 2. All-Comparator 10-Problem Synthetic Averages at N=800 (HV / CVR / RMSE / Wall s)",
        "| Method | `71b49b0` | `OR-v5` | **`OR-v6`** |",
        "|---|---:|---:|---:|",
    ])
    for m in ALL_SYN_METHODS:
        cols = []
        for name, _ in revs:
            if (ALL_SYN[0], 800, m) not in p4[name]:
                cols.append("N/A (added in OR-v6)")
            else:
                rs = [p4[name][(p, 800, m)] for p in ALL_SYN]
                hv = 100.0 * sum(float(r["hv_ratio_mean"]) for r in rs) / 10.0
                cvr = 100.0 * sum(float(r["cvr_mean"]) for r in rs) / 10.0
                rm = sum(float(r["logvar3_rmse_mean"]) for r in rs) / 10.0
                ws = sum(float(r["wall_sec"]) for r in rs) / 10.0
                cols.append(f"{hv:.2f}% / {cvr:.2f}% / {rm:.3f} / {ws:.1f}s")
        lines.append(f"| `{m}` | {cols[0]} | {cols[1]} | **{cols[2]}** |")

    lines.extend([
        "",
        "## 3. Synthetic Per-Problem at N=800 (`S-HetMOO` + `OR-v6` Pooled & R1)",
        "| Benchmark | `71b49b0` | `OR-v5` | **`OR-v6`** | `OR-v6` Pooled | `OR-v6` R1 |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for p in ALL_SYN:
        def _fmt(lut, m):
            r = lut[(p, 800, m)]
            return f"{100*float(r['hv_ratio_mean']):.2f}% ({100*float(r['cvr_mean']):.2f}%, {float(r['logvar3_rmse_mean']):.3f})"
        lines.append(
            f"| `{p}` | {_fmt(p4['71b49b0 (OR-v4)'], 'S-HetMOO')} | {_fmt(p4['8410fd2 (OR-v5)'], 'S-HetMOO')} | "
            f"**{_fmt(p4['OR-v6'], 'S-HetMOO')}** | {_fmt(p4['OR-v6'], 'Pooled-S-MOO')} | {_fmt(p4['OR-v6'], 'R1-ZeroRep-S-HetMOO')} |"
        )

    lines.extend([
        "",
        "## 4. Operational Case Studies Across Budgets (`S-HetMOO`, Strict 5% OOS)",
        "| Case (Budget) | `71b49b0` (HV / CVR5 / AllF / mMax / wMax / |A|) | `OR-v5` | **`OR-v6`** |",
        "|---|---|---|---|",
    ])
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

    lines.extend([
        "",
        "## 5. All-Comparator Operational Strict 5% HV & CVR at N=800",
        "| Method | ED `71b49b0` | ED `OR-v5` | **ED `OR-v6`** | MG `71b49b0` | MG `OR-v5` | **MG `OR-v6`** |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for m in ALL_ENG_METHODS:
        ed_cols, mg_cols = [], []
        for name, _ in revs:
            if (800, m) not in ed[name]:
                ed_cols.append("N/A")
                mg_cols.append("N/A")
            else:
                re = ed[name][(800, m)]
                rm = mg[name][(800, m)]
                ed_cols.append(f"{float(re['oos_hv_strict_mean']):.4f} ({100*float(re['oos_cvr_strict_mean']):.1f}%)")
                mg_cols.append(f"{float(rm['oos_hv_strict_mean']):.5f} ({100*float(rm['oos_cvr_strict_mean']):.1f}%)")
        lines.append(
            f"| `{m}` | {ed_cols[0]} | {ed_cols[1]} | **{ed_cols[2]}** | {mg_cols[0]} | {mg_cols[1]} | **{mg_cols[2]}** |"
        )

    lines.extend([
        "",
        "## 6. Component Ablations at N=500 (HV / CVR / RMSE)",
        "| Problem | Variant | `71b49b0` | `OR-v5` | **`OR-v6`** |",
        "|---|---|---:|---:|---:|",
    ])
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

    out_path = ROOT / "results_or_v6_20261126/merged/publication_details/longitudinal_comparison_71b49b0_to_or_v6.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
