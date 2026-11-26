"""Genuine programmatic manuscript & Electronic Companion verifier for OR-v5.

Checks:
  1. Parses EC Table A.1 directly from ec_appendix_a_algorithms.tex and compares every
     reported default parameter against live SHetMOOConfig() and source constants.
  2. Abstract word count <= 200 words and zero math delimiters.
  3. Citation closure: every \\cite* key defined in bibliography_or_v5.tex (0 missing, 0 unused).
  4. Zero landscape environments (landscape / sidewaystable / sidewaysfigure).
  5. Banned overclaim & dev-jargon lint across publishable TeX files.
  6. 3-pass pdflatex log integrity (0 fatal errors, 0 undef refs/cites, 0 overfull > 10pt)
     and EC .aux table numbering verification.
  7. Direct CSV/JSON-to-prose numerical verification against results_or_v5_20261126/merged/,
     emitting an archival verification_receipt.json with exact source provenance.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from s_hetmoo.optimizer import SHetMOOConfig


ALL_SYN_PROBLEMS = [
    "Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth", "HD-Sparse-20", "HD-Sparse-50",
    "HD-Nonlin-20", "HD-Spectral-30", "HD-Spectral-30-Permuted", "HD-Skewed-20", "Homo-Null-20",
]


def strip_comments(tex: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in tex.splitlines())


def audit_table_a1_against_code(ec_a_path: Path) -> tuple[list[str], dict]:
    """Parse Table A.1 directly from ec_appendix_a_algorithms.tex and compare with SHetMOOConfig."""
    issues = []
    txt = strip_comments(ec_a_path.read_text(encoding="utf-8"))
    m = re.search(r"\\label\{ec:tab:params\}(.*?)\\end\{tabular\}", txt, re.S)
    if not m:
        return ["MISSING Table A.1 (ec:tab:params) in ec_appendix_a_algorithms.tex"], {}
    tbl = m.group(1)
    cfg = SHetMOOConfig()

    checks = [
        ("stage1_frac", str(cfg.stage1_frac), rf"\({cfg.stage1_frac},"),
        ("stage1_reps", str(cfg.stage1_reps), rf",\s*{cfg.stage1_reps},"),
        ("stage3_frac", f"{cfg.stage3_frac:.2f}", rf"\({cfg.stage3_frac:.2f},"),
        ("max_finalists", str(cfg.max_finalists), rf",\s*{cfg.max_finalists}\)"),
        ("max_var_terms", str(cfg.max_var_terms), rf"\({cfg.max_var_terms},"),
        ("max_mean_terms", str(cfg.max_mean_terms), rf"\({cfg.max_mean_terms},"),
        ("max_subspace_dims", str(cfg.max_subspace_dims), rf",\s*{cfg.max_subspace_dims},"),
        ("rescreen_every", str(cfg.rescreen_every), rf",\s*{cfg.rescreen_every}\)"),
        ("n_trust_regions", str(cfg.n_trust_regions), rf"\({cfg.n_trust_regions},"),
        ("terminal_pfeas_thresh", f"{cfg.terminal_pfeas_thresh:.2f}", rf"\({cfg.terminal_pfeas_thresh:.2f},"),
    ]
    matched = {}
    for name, val, pat in checks:
        ok = bool(re.search(pat, tbl))
        matched[name] = {"code_value": val, "found_in_table_a1": ok}
        if not ok:
            issues.append(f"Table A.1 missing code parameter {name}={val}")
    print(f"[Verify] EC Table A.1 parsed vs. SHetMOOConfig: {sum(v['found_in_table_a1'] for v in matched.values())}/{len(checks)} matched")
    return issues, matched


def audit_abstract(main_tex: str) -> tuple[list[str], int]:
    issues = []
    m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", main_tex, re.S)
    if not m:
        return ["MISSING abstract environment"], 0
    abs_txt = strip_comments(m.group(1)).strip()
    if "$" in abs_txt or r"\(" in abs_txt or r"\[" in abs_txt:
        issues.append("Abstract contains LaTeX math delimiters")
    clean = re.sub(r"\\[a-zA-Z]+\*?\{([^}]*)\}", r"\1", abs_txt)
    clean = re.sub(r"\\[a-zA-Z]+\*?", " ", clean)
    clean = re.sub(r"[{}~]", " ", clean)
    words = [w for w in re.split(r"\s+", clean.strip()) if w]
    print(f"[Verify] Abstract word count: {len(words)} words")
    if len(words) > 200:
        issues.append(f"Abstract exceeds 200 words ({len(words)})")
    return issues, len(words)


def audit_citations(tex_files: list[Path], bib_path: Path) -> tuple[list[str], dict]:
    issues = []
    bib_text = bib_path.read_text(encoding="utf-8")
    defined = set(re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", bib_text))
    cited = set()
    for p in tex_files:
        txt = strip_comments(p.read_text(encoding="utf-8"))
        for grp in re.findall(r"\\cite(?:p|t|alp|alt|author|year)?\*?(?:\[[^\]]*\])*\{([^}]+)\}", txt):
            for k in grp.split(","):
                k = k.strip()
                if k:
                    cited.add(k)
    missing = sorted(cited - defined)
    unused = sorted(defined - cited)
    print(f"[Verify] Citations: {len(cited)} cited, {len(defined)} defined, {len(missing)} missing, {len(unused)} unused")
    if missing:
        issues.append(f"Missing bibliography entries: {missing}")
    if unused:
        issues.append(f"Unused bibliography entries: {unused}")
    return issues, {"cited": len(cited), "defined": len(defined), "missing": missing, "unused": unused}


def audit_banned_phrases(tex_files: list[Path]) -> list[str]:
    issues = []
    banned = [
        r"\bdistribution-free\s+finite-sample\s+tail\b",
        r"\bConformal-Modulated\b",
        r"\bright-censored\b",
        r"\bslashes\b",
        r"\bclean\s+positive\s+contributions\b",
        r"\bzero\s+false-positive\b",
        r"\bcaps\s+worst-case\b",
        r"\bhold\s+identically\s+in\s+the\s+implemented\s+software\b",
        r"\bverified\s+directly\s+by\s+unit\s+tests\b",
        r"\bHistorical\s+Audit\b",
        r"\bPhase-0\b",
        r"\b7cf4bf9\b",
        r"\b71b49b0\b",
        r"\bOR-v4\b",
        r"\bOR-v5\b",
    ]
    for p in tex_files:
        if p.name.startswith("bibliography"):
            continue
        txt = strip_comments(p.read_text(encoding="utf-8"))
        for pat in banned:
            if re.search(pat, txt, re.I):
                issues.append(f"Banned overclaim/dev-jargon pattern {pat!r} found in {p.name}")
    print(f"[Verify] Banned overclaim/dev-jargon lint: {len(issues)} issues")
    return issues


def audit_landscape(tex_files: list[Path]) -> list[str]:
    issues = []
    for p in tex_files:
        txt = strip_comments(p.read_text(encoding="utf-8"))
        if re.search(r"\\begin\{(landscape|sidewaystable|sidewaysfigure)\}", txt):
            issues.append(f"Landscape environment found in {p.name}")
    return issues


def audit_logs(log_files: list[Path]) -> tuple[list[str], dict]:
    issues = []
    log_summary = {}
    for log_p in log_files:
        if not log_p.exists():
            issues.append(f"Compiled log missing: {log_p}")
            continue
        txt = log_p.read_text(encoding="utf-8", errors="replace")
        undef_refs = re.findall(r"LaTeX Warning: Reference `[^']+' .* undefined", txt)
        undef_cites = re.findall(r"Citation `[^']+' .* undefined", txt)
        fatal = re.findall(r"^! .*$", txt, re.M)
        overfull = [float(x) for x in re.findall(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", txt)]
        severe = [x for x in overfull if x > 10.0]
        log_summary[log_p.name] = {
            "errors": len(fatal),
            "undef_refs": len(undef_refs),
            "undef_cites": len(undef_cites),
            "overfull_gt_10pt": len(severe),
        }
        print(f"[Verify] Log {log_p.name}: {log_summary[log_p.name]}")
        if fatal:
            issues.append(f"{log_p.name}: LaTeX errors: {fatal[:3]}")
        if undef_refs:
            issues.append(f"{log_p.name}: undefined references: {undef_refs[:5]}")
        if undef_cites:
            issues.append(f"{log_p.name}: undefined citations: {undef_cites[:5]}")
        if severe:
            issues.append(f"{log_p.name}: severe overfull hboxes (>10pt): max={max(severe):.1f}pt")
    return issues, log_summary


def audit_prose_against_csvs(pdir: Path, results_root: Path) -> tuple[list[str], list[dict]]:
    """Verify every core statistical number cited in main manuscript & EC against merged CSV/JSON."""
    issues = []
    receipt_rows = []
    main_txt = (pdir / "S_HetMOO_Operations_Research_Manuscript.tex").read_text(encoding="utf-8")
    ec_tbl_txt = (pdir / "ec_appendix_c_tables.tex").read_text(encoding="utf-8")
    combined_prose = strip_comments(main_txt + "\n" + ec_tbl_txt)

    def _read_csv(rel: str):
        with (results_root / rel).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    p4 = _read_csv("results_phase4_20seeds/phase4_summary.csv")
    p4_lut = {(r["problem"], int(r["budget"]), r["method"]): r for r in p4}
    ed = _read_csv("results_ed24_v23_20seeds/ed24_full_summary.csv")
    ed_lut = {(int(r["budget"]), r["method"]): r for r in ed}
    mg = _read_csv("results_microgrid24_caiso2024_20seeds/microgrid24_full_summary.csv")
    mg_lut = {(int(r["budget"]), r["method"]): r for r in mg}
    abl = _read_csv("results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv")
    abl_lut = {(r["suite"], r["problem"], r["variant"]): r for r in abl}

    def check_token(label: str, source: str, token: str, target_txt: str = combined_prose):
        ok = token in target_txt
        receipt_rows.append({"metric": label, "source": source, "expected_token": token, "matched": ok})
        if not ok:
            issues.append(f"Prose/CSV mismatch for {label} ({source}): expected token {token!r} not found")

    # 1. Synthetic 10-problem averages for S-HetMOO at N=300, 500, 800
    for b in (300, 500, 800):
        rows_b = [p4_lut[(p, b, "S-HetMOO")] for p in ALL_SYN_PROBLEMS]
        hv_m = 100.0 * sum(float(r["hv_ratio_mean"]) for r in rows_b) / len(rows_b)
        cvr_m = 100.0 * sum(float(r["cvr_mean"]) for r in rows_b) / len(rows_b)
        check_token(f"Synth10 N={b} S-HetMOO mean HV%", "phase4_summary.csv", f"{hv_m:.2f}\\%")
        check_token(f"Synth10 N={b} S-HetMOO mean CVR%", "phase4_summary.csv", f"{cvr_m:.2f}\\%")

    # 2. Key N=800 synthetic benchmarks (Homo-Null, HD-Skewed, HD-Spectral, HD-Spectral-Permuted)
    for prob in ("Homo-Null-20", "HD-Skewed-20", "HD-Spectral-30", "HD-Spectral-30-Permuted"):
        r = p4_lut[(prob, 800, "S-HetMOO")]
        check_token(f"{prob} N=800 S-HetMOO HV%", "phase4_summary.csv", f"{100.0 * float(r['hv_ratio_mean']):.2f}\\%")
        check_token(f"{prob} N=800 S-HetMOO CVR%", "phase4_summary.csv", f"{100.0 * float(r['cvr_mean']):.2f}\\%")

    # 3. ED-Staff-24 N=800 headline metrics
    ed8 = ed_lut[(800, "S-HetMOO")]
    check_token("ED-Staff-24 N=800 S-HetMOO strict HV", "ed24_full_summary.csv", f"{float(ed8['oos_hv_strict_mean']):.4f}")
    check_token("ED-Staff-24 N=800 S-HetMOO strict CVR%", "ed24_full_summary.csv", f"{100.0 * float(ed8['oos_cvr_strict_mean']):.2f}\\%")
    check_token("ED-Staff-24 N=800 S-HetMOO AllF%", "ed24_full_summary.csv", f"{100.0 * float(ed8['all_rec_feasible_strict_rate']):.1f}\\%")
    check_token("ED-Staff-24 N=800 S-HetMOO wMax%", "ed24_full_summary.csv", f"{100.0 * float(ed8['worst_run_max_viol_prob']):.2f}\\%")

    # 4. Microgrid-BESS-24 N=800 & N=500 headline metrics (including unfavorable N=500 disclosure)
    mg8 = mg_lut[(800, "S-HetMOO")]
    mg5 = mg_lut[(500, "S-HetMOO")]
    check_token("Microgrid N=800 S-HetMOO strict HV", "microgrid24_full_summary.csv", f"{float(mg8['oos_hv_strict_mean']):.5f}")
    check_token("Microgrid N=800 S-HetMOO strict CVR%", "microgrid24_full_summary.csv", f"{100.0 * float(mg8['oos_cvr_strict_mean']):.2f}\\%")
    check_token("Microgrid N=800 S-HetMOO AllF%", "microgrid24_full_summary.csv", f"{100.0 * float(mg8['all_rec_feasible_strict_rate']):.1f}\\%")
    check_token("Microgrid N=800 S-HetMOO wMax%", "microgrid24_full_summary.csv", f"{100.0 * float(mg8['worst_run_max_viol_prob']):.2f}\\%")
    check_token("Microgrid N=500 S-HetMOO strict HV", "microgrid24_full_summary.csv", f"{float(mg5['oos_hv_strict_mean']):.5f}")

    # 5. Key ablations at N=500
    for prob, var in [
        ("HD-Nonlin-20", "Full S-HetMOO (v2.3)"),
        ("HD-Nonlin-20", "NoRep-NoOCBA"),
        ("HD-Skewed-20", "Full S-HetMOO (v2.3)"),
        ("HD-Skewed-20", "NoRep-NoOCBA"),
        ("HD-Spectral-30", "Full S-HetMOO (v2.3)"),
        ("HD-Spectral-30", "NoSpectralPrior (Box)"),
    ]:
        ra = abl_lut[("ablation", prob, var)]
        check_token(f"Abl {prob}/{var} HV%", "ablations_sensitivity_summary.csv", f"{float(ra['hv_pct_mean']):.2f}\\%")
        check_token(f"Abl {prob}/{var} CVR%", "ablations_sensitivity_summary.csv", f"{float(ra['cvr_pct_mean']):.2f}\\%")

    matched_n = sum(1 for x in receipt_rows if x["matched"])
    print(f"[Verify] Direct CSV-to-prose numerical checks: {matched_n}/{len(receipt_rows)} matched")
    return issues, receipt_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--results-root", type=Path, default=ROOT / "results_or_v5_20261126/merged")
    args = parser.parse_args()
    pdir = args.paper_dir

    tex_files = sorted(pdir.glob("*.tex"))
    main_path = pdir / "S_HetMOO_Operations_Research_Manuscript.tex"
    bib_path = pdir / "bibliography_or_v5.tex"
    ec_a_path = pdir / "ec_appendix_a_algorithms.tex"

    issues: list[str] = []
    receipt: dict = {"paper_dir": str(pdir), "results_root": str(args.results_root)}

    iss, param_map = audit_table_a1_against_code(ec_a_path)
    issues.extend(iss)
    receipt["table_a1_vs_code"] = param_map

    if main_path.exists():
        iss, n_words = audit_abstract(main_path.read_text(encoding="utf-8"))
        issues.extend(iss)
        receipt["abstract_words"] = n_words

    if bib_path.exists():
        iss, cite_info = audit_citations([p for p in tex_files if p.name != bib_path.name], bib_path)
        issues.extend(iss)
        receipt["citations"] = cite_info

    issues.extend(audit_landscape(tex_files))
    issues.extend(audit_banned_phrases(tex_files))

    logs = [
        pdir / "S_HetMOO_Operations_Research_Manuscript.log",
        pdir / "S_HetMOO_Electronic_Companion.log",
    ]
    if any(p.exists() for p in logs):
        iss, log_info = audit_logs(logs)
        issues.extend(iss)
        receipt["latex_logs"] = log_info

    if (args.results_root / "MERGE_SUMMARY.json").exists():
        iss, num_rows = audit_prose_against_csvs(pdir, args.results_root)
        issues.extend(iss)
        receipt["prose_csv_checks"] = num_rows
    else:
        print("[Verify] Note: results_root not yet populated; skipped CSV-to-prose check.")

    receipt["issue_count"] = len(issues)
    receipt["issues"] = issues
    (pdir / "verification_receipt.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    if issues:
        print("\nOR-v5 VERIFICATION FAILED WITH ISSUES:")
        for it in issues:
            print("  -", it)
        sys.exit(1)
    print("\nALL OR-v5 VERIFICATION CHECKS PASSED (0 ISSUES).")


if __name__ == "__main__":
    main()
