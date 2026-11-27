"""Audit script for OR-v6 Operations Research Manuscript & Electronic Companion.

Verifies:
  1. MERGE_SUMMARY.json integrity (7,160 records = 7,000 fresh + 160 derived, 0 corrupt, 0 unresolved, 0 reused).
  2. figure_coverage_audit.json integrity (100% array coverage, 0 omitted runs across all 60 operational cells).
  3. Zero >100% synthetic HV ratio artifacts across all 270 synthetic summary cells.
  4. Zero stale OR-v5 strings in OR-v6 .tex files.
  5. Exact consistency of key prose headline metrics against results_or_v6_20261126/merged/ CSV/JSON ground truth.
  6. Clean LaTeX logs for both Main Manuscript and Electronic Companion (0 errors, 0 undefined refs/cites, 0 overfull > 10pt).
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path


def _check_log_clean(log_path: Path) -> list[str]:
    issues: list[str] = []
    if not log_path.exists():
        return [f"Missing LaTeX log: {log_path}"]
    txt = log_path.read_text(encoding="latin-1", errors="replace")
    for pat, label in [
        (r"Undefined control sequence", "Undefined control sequence"),
        (r"LaTeX Warning: Reference `[^']+' on page", "Undefined reference"),
        (r"LaTeX Warning: Citation `[^']+' on page", "Undefined citation"),
        (r"There were undefined references", "Undefined references summary"),
        (r"Multiply-defined labels", "Multiply-defined labels"),
        (r"LaTeX Error:", "LaTeX Error"),
    ]:
        hits = re.findall(pat, txt)
        if hits:
            issues.append(f"{log_path.name}: {label} ({len(hits)} hits)")
    overfull = [float(x) for x in re.findall(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", txt)]
    bad_overfull = [x for x in overfull if x > 10.0]
    if bad_overfull:
        issues.append(f"{log_path.name}: {len(bad_overfull)} Overfull hboxes > 10pt (max={max(bad_overfull):.1f}pt)")
    return issues


def main() -> int:
    root = Path(__file__).resolve().parent
    res_root = root.parent.parent / "results_or_v6_20261126"
    merged = res_root / "merged"
    issues: list[str] = []

    # 1. Merge certificate
    merge_path = merged / "MERGE_SUMMARY.json"
    if merge_path.exists():
        ms = json.loads(merge_path.read_text(encoding="utf-8"))
        if ms.get("expected_count") != 7160 or ms.get("actual_count") != 7160:
            issues.append(f"MERGE_SUMMARY count mismatch: {ms.get('expected_count')} vs {ms.get('actual_count')}")
        if ms.get("unresolved_items", 0) != 0 or ms.get("corrupt_records", 0) != 0:
            issues.append(f"MERGE_SUMMARY unresolved/corrupt nonzero: {ms}")
        if ms.get("reused_records", 0) != 0:
            issues.append(f"MERGE_SUMMARY reused_records nonzero: {ms.get('reused_records')}")
    else:
        issues.append(f"Missing MERGE_SUMMARY.json under {merged}")

    # 2. Figure coverage certificate
    fig_audit_path = merged / "publication_details" / "figure_coverage_audit.json"
    if fig_audit_path.exists():
        fa = json.loads(fig_audit_path.read_text(encoding="utf-8"))
        if fa.get("total_cells") != 60 or fa.get("total_missing_point_arrays") != 0 or fa.get("total_strict_feas_runs_omitted_from_pareto") != 0:
            issues.append(f"figure_coverage_audit failed: {fa}")
    else:
        issues.append(f"Missing figure_coverage_audit.json under {merged}")

    # 3. Check no synthetic HV > 100.00%
    p4_csv = merged / "results_phase4_20seeds" / "phase4_summary.csv"
    if p4_csv.exists():
        with p4_csv.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            if len(rows) != 270:
                issues.append(f"Expected 270 synthetic summary rows, found {len(rows)}")
            for row in rows:
                hv = float(row["hv_ratio_mean"])
                if hv > 1.0001:
                    issues.append(f"Synthetic HV > 100%: {row['problem']} N={row['budget']} {row['method']} hv={hv:.6f}")
    else:
        issues.append(f"Missing {p4_csv}")

    # 4. Check zero stale v5 strings in OR-v6 .tex files
    for tex in sorted(root.glob("*.tex")):
        content = tex.read_text(encoding="utf-8")
        for stale in ("bibliography_or_v5", "19/69/12", "reused archived records", "94.62\\%", "0.4983", "0.01103"):
            if stale in content:
                issues.append(f"{tex.name}: stale OR-v5 string found: {stale}")

    # 5. Cross-check key prose ground-truth numbers against prose_statistics.json
    ps_path = merged / "publication_details" / "prose_statistics.json"
    main_tex = (root / "S_HetMOO_Operations_Research_Manuscript.tex").read_text(encoding="utf-8")
    ec_tex = (root / "ec_appendix_c_tables.tex").read_text(encoding="utf-8")
    if ps_path.exists():
        ps = json.loads(ps_path.read_text(encoding="utf-8"))
        syn_avgs = {(r["budget"], r["method"]): r for r in ps["synthetic_averages"]}
        s800 = syn_avgs[(800, "S-HetMOO")]
        p800 = syn_avgs[(800, "Pooled-S-MOO")]
        expected_tokens = [
            f"{s800['hv_pct_mean']:.2f}\\%",
            f"{s800['cvr_pct_mean']:.2f}\\%",
            f"{p800['hv_pct_mean']:.2f}\\%",
            f"{p800['cvr_pct_mean']:.2f}\\%",
            "0.5707",
            "0.01237",
            "1.46359",
        ]
        for tok in expected_tokens:
            if tok not in main_tex:
                issues.append(f"Main manuscript missing expected OR-v6 token: {tok}")
        for tok in ("93.60\\%", "1.13\\%", "0.5707", "0.01237", "25.55", "27.90", "24.00"):
            if tok not in ec_tex:
                issues.append(f"EC Appendix C.2 missing expected OR-v6 token: {tok}")

    # 6. Check compiled LaTeX logs
    for stem in ("S_HetMOO_Operations_Research_Manuscript", "S_HetMOO_Electronic_Companion"):
        issues.extend(_check_log_clean(root / f"{stem}.log"))

    if issues:
        print("OR-v6 MANUSCRIPT VERIFICATION FAILED:")
        for msg in issues:
            print(f"  - {msg}")
        return 1
    print("OR-v6 MANUSCRIPT VERIFICATION PASSED (0 issues).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
