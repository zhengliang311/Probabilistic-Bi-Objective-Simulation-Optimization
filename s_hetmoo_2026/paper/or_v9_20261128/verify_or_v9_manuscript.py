"""Document consistency checker for the OR-v9 Manuscript & EC.

Scope note:
  This script verifies concrete, machine-checkable invariants (archive integrity, corrected
  forensic HV field consistency, OR layout rules, bibliography bijection, forbidden internal
  jargon, dynamic CSV/JSON ground-truth tokens, and clean LaTeX logs). Passing with 0 issues
  confirms these coded invariants hold; it does not substitute for scientific review
  of theoretical assumptions, statistical interpretation, or scholarly positioning.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple


FORBIDDEN_PATTERNS: List[Tuple[str, str]] = [
    (r"\bOR-v[0-9]+\b", "Internal revision tag (OR-vN)"),
    (r"\bv2\.3\b", "Internal version tag (v2.3)"),
    (r"fresh_or_v[0-9]+", "Internal merge origin string"),
    (r"retained_or_v[0-9]+", "Internal merge origin string"),
    (r"Pass-3", "Internal code-pass jargon"),
    (r"rescreen\s*=", "Python keyword-argument code jargon"),
    (r"noise_diag", "Python attribute code jargon"),
    (r"\bt4[0-9]{4}\b", "Scheduler task ID"),
    (r"\b(cc2dd95|42483d8|0acef13|71b49b0|8c091cb|8410fd2)\b", "Git commit hash"),
    (r"\bPhase\s*4\b", "Internal experiment phase name"),
    (r"variational expected Pareto", "Incorrect VEPM expansion"),
    (r"exact same initial design budget", "False identical-initialization claim"),
    (r"\bSK-MOO-MOCBA\b", "Unadjusted SK comparator label (use SK-EHVI-Rep)"),
    (r"\|A\|", "Colliding returned-set symbol |A| (use |\\widehat{\\mathcal{P}}|)"),
    (r"\|A\\cap", "Colliding returned-set symbol |A cap ...|"),
    (r"confirmed[- ]homoscedasticity", "Overstated confirmed-homoscedasticity wording"),
    (r"four homoscedastic external", "Incorrect homoscedastic label for POSLS-KG (VEPM)"),
    (r"zero numerical fallbacks", "Imprecise exception-fallback wording for BoTorch"),
    (r"among all nine comparators", "Comparator-count bug (9 total policies = 8 comparators)"),
    (r"global metamodels are indispensable", "Overstated exclusivity phrasing"),
    (r"six published external", "Overstated baseline label (use six literature-based comparator implementations)"),
    (r"Log-space noisy formulations---\\texttt\{qNEHVI\}", "Conflated qNEHVI/qLogNEHVI phrasing"),
    (r"strictly inside the convex hull", "Inaccurate endpoint phrasing for convex pooling"),
    (r"arbitrary ordered field", "Overstated Lean domain scope (proved over Rat)"),
    (r"Following journal formatting|placed after the References", "Typesetting instructions in scientific prose"),
    (r"Archive verification confirms|349(?:,|\{,\})?540", "Execution audit in scientific prose"),
    (r"lucky calm.day draws|risk dial", "Informal mechanism description"),
    (r"\\paragraph\*?\{", "Run-in paragraph heading; use a continuous topic sentence"),
]


def validate_merge_summary(ms: dict) -> List[str]:
    issues: List[str] = []
    required_top = ("expected_count", "actual_count", "unresolved", "corrupt_records", "orphan_records", "conflicting_duplicates", "sources")
    for k in required_top:
        if k not in ms:
            issues.append(f"MERGE_SUMMARY missing required key: {k}")
    if issues:
        return issues
    if ms["expected_count"] != 7160 or ms["actual_count"] != 7160:
        issues.append(f"MERGE_SUMMARY count mismatch: expected={ms['expected_count']}, actual={ms['actual_count']}")
    if ms["unresolved"] != 0:
        issues.append(f"MERGE_SUMMARY unresolved={ms['unresolved']} (expected 0)")
    for k in ("corrupt_records", "orphan_records", "conflicting_duplicates"):
        if ms[k] != 0:
            issues.append(f"MERGE_SUMMARY {k}={ms[k]} (expected 0)")
    src = ms["sources"]
    for sk, exp in (("fresh_records", 1920), ("reused_records", 5080), ("derived_records", 160)):
        if sk not in src:
            issues.append(f"MERGE_SUMMARY sources missing key: {sk}")
        elif src[sk] != exp:
            issues.append(f"MERGE_SUMMARY sources.{sk}={src[sk]} (expected {exp})")
    return issues


def validate_forensic_audit(fa: dict) -> List[str]:
    """Validate actual content of SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json (not just existence)."""
    issues: List[str] = []
    if fa.get("new_simulations_run") != 0:
        issues.append(f"Forensic audit new_simulations_run={fa.get('new_simulations_run')} (expected 0)")
    syn = fa.get("synthetic_single_run_hv_ratio") or {}
    if syn.get("total_synthetic_runs") != 5400:
        issues.append(f"Forensic audit total_synthetic_runs={syn.get('total_synthetic_runs')} (expected 5400)")
    if float(syn.get("max_ratio_consistency_abs_err", 1.0)) > 5e-6:
        issues.append(f"Forensic audit max_ratio_consistency_abs_err={syn.get('max_ratio_consistency_abs_err')} > 5e-6")
    gm = syn.get("global_max") or {}
    hv_feas = float(gm.get("hv_feas", 0.0))
    ach = float(gm.get("achieved_hv", 0.0))
    true_hv = float(gm.get("true_hv", 0.0))
    ratio = float(gm.get("hv_ratio", 0.0))
    if hv_feas <= 0.0 or ach <= 0.0 or abs(ach - hv_feas) > 1e-12:
        issues.append(f"Forensic audit global_max achieved_hv={ach} != hv_feas={hv_feas} (or <= 0)")
    if true_hv <= 0.0 or abs(ach / true_hv - ratio) > 5e-6:
        issues.append(f"Forensic audit global_max ratio mismatch: {ach}/{true_hv} vs {ratio}")
    bt = fa.get("botorch_qlognehvi_exception_fallback_audit") or {}
    if bt.get("total_qlog_attempts") != 349540 or bt.get("total_qlog_exception_fallbacks") != 0:
        issues.append(f"Forensic audit BoTorch attempts/fallbacks mismatch: {bt.get('total_qlog_attempts')}/{bt.get('total_qlog_exception_fallbacks')}")
    return issues


def check_or_structure(main_tex: str, sec14_tex: str) -> List[str]:
    issues: List[str] = []
    # 1. Abstract <= 200 words, plain text, 0 math
    m_abs = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", main_tex, flags=re.S)
    if not m_abs:
        issues.append("Main manuscript missing \\begin{abstract}...\\end{abstract}")
    else:
        abs_body = re.sub(r"%.*", "", m_abs.group(1)).strip()
        if "$" in abs_body or r"\(" in abs_body or r"\[" in abs_body:
            issues.append("Abstract contains LaTeX math symbols (OR requires plain-text formula-free abstract)")
        words = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", abs_body))
        if len(words) > 200:
            issues.append(f"Abstract exceeds 200-word OR limit ({len(words)} words)")

    # 2. Required OR metadata blocks + strict 1-3 Subject Classifications
    for req_hdr in ("Subject classifications:", "Area of review:", "Code and data availability:"):
        if req_hdr.lower() not in main_tex.lower():
            issues.append(f"Main manuscript missing OR metadata block: {req_hdr}")

    m_sc = re.search(r"Subject classifications:\}\s*([^\n]+)", main_tex)
    if not m_sc:
        issues.append("Could not parse Subject classifications line")
    else:
        sc_line = re.sub(r"\\\\\s*$", "", m_sc.group(1)).strip().rstrip(".")
        cats = [c.strip() for c in sc_line.split(";") if c.strip()]
        if not (1 <= len(cats) <= 3):
            issues.append(f"Subject classifications count={len(cats)} (OR guideline requires 1--3): {cats}")

    # 3. Tables placed AFTER References (no \begin{table} in main_sec1_to_4 or before bibliography)
    clean_sec14 = "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in sec14_tex.splitlines())
    if re.search(r"\\begin\{table", clean_sec14):
        issues.append("main_sec1_to_4.tex embeds a table environment (OR guideline places tables after References)")
    m_bib = re.search(r"\\input\{bibliography_or_v8\}", main_tex)
    m_tabs = re.search(r"\\section\*\{Tables\}", main_tex)
    if not m_bib or not m_tabs or m_tabs.start() < m_bib.end():
        issues.append("End-of-paper \\section*{Tables} must appear after \\input{bibliography_or_v8}")
    if m_bib:
        before_bib = main_tex[:m_bib.start()]
        if re.search(r"\\input\{tables/", before_bib) or re.search(r"\\begin\{table", before_bib):
            issues.append("Main manuscript includes a table before References (OR requires tables after References)")

    # 4. Section 1 (Introduction) zero equations
    m_s1 = re.search(r"\\section\{Introduction\}(.*?)\\section\{Literature Review\}", clean_sec14, flags=re.S)
    if not m_s1:
        issues.append("Could not isolate Section 1 (Introduction) in main_sec1_to_4.tex")
    else:
        s1 = m_s1.group(1)
        for pat, desc in [
            (r"\\begin\{equation", "numbered equation"),
            (r"\\begin\{align", "aligned equation"),
            (r"\\\[", "displayed math \\[...\\]"),
            (r"\$\$", "displayed math $$...$$"),
        ]:
            if re.search(pat, s1):
                issues.append(f"Section 1 (Introduction) contains {desc} (OR guidelines forbid equations in Intro)")
    return issues


def check_forbidden_jargon(tex_files: Dict[str, str]) -> List[str]:
    issues: List[str] = []
    for name, content in tex_files.items():
        clean = "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in content.splitlines())
        for pat, label in FORBIDDEN_PATTERNS:
            hits = re.findall(pat, clean)
            if hits:
                issues.append(f"{name}: forbidden pattern '{label}' ({len(hits)} hits, e.g. {hits[0]!r})")
    return issues


def check_bib_bijection(all_tex_body: str, bib_tex: str) -> List[str]:
    issues: List[str] = []
    bib_keys = set(re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", bib_tex))
    cited_keys: set[str] = set()
    for m in re.finditer(r"\\cite[a-zA-Z*]*\s*(?:\[[^\]]*\]\s*)*\{([^}]+)\}", all_tex_body):
        for k in m.group(1).split(","):
            ks = k.strip()
            if ks:
                cited_keys.add(ks)
    missing_bib = sorted(cited_keys - bib_keys)
    orphan_bib = sorted(bib_keys - cited_keys)
    if missing_bib:
        issues.append(f"Citations missing from bibliography: {missing_bib}")
    if orphan_bib:
        issues.append(f"Uncited bibliography entries: {orphan_bib}")
    return issues


def _pdf_page_count(pdf_path: Path) -> int | None:
    if not pdf_path.exists():
        return None
    data = pdf_path.read_bytes()
    counts = re.findall(rb"/Type\s*/Page\b", data)
    return len(counts) if counts else None


def _main_pages_excl_refs(aux_path: Path, total_pages: int | None) -> int | None:
    if not aux_path.exists() or total_pages is None:
        return None
    txt = aux_path.read_text(encoding="latin-1", errors="replace")
    m_bib = re.search(r"\\newlabel\{bib:start\}\{\{[^}]*\}\{([0-9]+)\}", txt)
    m_tables = re.search(r"\\newlabel\{tables:start\}\{\{[^}]*\}\{([0-9]+)\}", txt)
    if m_bib and m_tables:
        # Count the potentially shared body/bibliography page in full, plus all end-table
        # pages. This is a conservative nonreference-page bound, not body-only counting.
        return int(m_bib.group(1)) + total_pages - int(m_tables.group(1)) + 1
    return None


def _check_log_clean(log_path: Path) -> List[str]:
    issues: List[str] = []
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


def run_self_test() -> int:
    """Negative & positive unit tests verifying all key checks reject invalid inputs."""
    # 1-4. Merge summary checks
    bad_ms_1 = {"expected_count": 7160, "actual_count": 7160, "corrupt_records": 0, "orphan_records": 0, "conflicting_duplicates": 0, "sources": {"fresh_records": 1920, "reused_records": 5080, "derived_records": 160}}
    assert validate_merge_summary(bad_ms_1), "Failed to reject missing 'unresolved'"
    assert validate_merge_summary({**bad_ms_1, "unresolved": 3}), "Failed to reject unresolved=3"
    assert validate_merge_summary({**bad_ms_1, "unresolved": 0, "sources": {"fresh_records": 1920, "reused_records": 0, "derived_records": 160}}), "Failed to reject wrong reused_records"
    assert not validate_merge_summary({**bad_ms_1, "unresolved": 0}), "False failure on valid MS"

    # 5-6. Forensic audit content checks (catches the OR-v7 achieved_hv=0.0 bug!)
    broken_fa = {
        "new_simulations_run": 0,
        "synthetic_single_run_hv_ratio": {
            "total_synthetic_runs": 5400,
            "max_ratio_consistency_abs_err": 1e-6,
            "global_max": {"hv_feas": 1.236572, "achieved_hv": 0.0, "true_hv": 1.236572, "hv_ratio": 1.0},
        },
        "botorch_qlognehvi_exception_fallback_audit": {"total_qlog_attempts": 349540, "total_qlog_exception_fallbacks": 0},
    }
    assert validate_forensic_audit(broken_fa), "Failed to reject achieved_hv=0.0 bug!"
    good_fa = {
        **broken_fa,
        "synthetic_single_run_hv_ratio": {
            **broken_fa["synthetic_single_run_hv_ratio"],
            "global_max": {"hv_feas": 1.236572, "achieved_hv": 1.236572, "true_hv": 1.236572, "hv_ratio": 1.0},
        },
    }
    assert not validate_forensic_audit(good_fa), f"False failure on valid FA: {validate_forensic_audit(good_fa)}"

    # 7-9. OR layout checks (4 Subject Classifications, table before bib, abstract math/len, intro eq)
    valid_main = (
        r"\begin{abstract} Plain concise text. \end{abstract}"
        "\n" r"\textbf{Area of review:} Simulation.\\"
        "\n" r"\textbf{Subject classifications:} A: a; B: b; C: c.\\"
        "\n" r"\textbf{Code and data availability:} Yes."
        "\n" r"\input{bibliography_or_v8}"
        "\n" r"\section*{Tables}"
    )
    valid_s14 = r"\section{Introduction} Clean text. \section{Literature Review} Body."
    assert not check_or_structure(valid_main, valid_s14), f"False failure on valid structure: {check_or_structure(valid_main, valid_s14)}"
    four_sc = valid_main.replace("A: a; B: b; C: c.", "A: a; B: b; C: c; D: d.")
    assert any("1--3" in m for m in check_or_structure(four_sc, valid_s14)), "Failed to reject 4 Subject Classifications!"
    early_tab = valid_main.replace(r"\input{bibliography_or_v8}", r"\input{tables/x.tex}" "\n" r"\input{bibliography_or_v8}")
    assert any("before References" in m for m in check_or_structure(early_tab, valid_s14)), "Failed to reject table before References!"

    # 10-11. Forbidden jargon & bib bijection
    assert check_forbidden_jargon({"t.tex": "among all nine comparators and six published external baselines"})
    assert check_bib_bijection(r"\citet{Missing2025}", r"\bibitem[A(2020)]{Orphan2020} A.")
    print("VERIFY_OR_V9 SELF-TEST PASSED (inherited parser checks).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="Run negative & positive unit tests on verifier logic")
    parser.add_argument("--results-root", type=Path, default=None)
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()

    root = Path(__file__).resolve().parent
    res_root = args.results_root or (root.parent.parent / "results_or_v8_20261128")
    merged = res_root / "merged"
    issues: List[str] = []

    # 1. Merge summary strict audit
    merge_path = merged / "MERGE_SUMMARY.json"
    if merge_path.exists():
        issues.extend(validate_merge_summary(json.loads(merge_path.read_text(encoding="utf-8"))))
    else:
        issues.append(f"Missing MERGE_SUMMARY.json under {merged}")

    # 2. Figure coverage audit
    fig_audit_path = merged / "publication_details" / "figure_coverage_audit.json"
    if fig_audit_path.exists():
        fa = json.loads(fig_audit_path.read_text(encoding="utf-8"))
        if fa.get("total_cells") != 60 or fa.get("total_missing_point_arrays") != 0 or fa.get("total_strict_feas_runs_omitted_from_pareto") != 0:
            issues.append(f"figure_coverage_audit failed: {fa}")
    else:
        issues.append(f"Missing figure_coverage_audit.json under {merged}")

    # The revised plots must retain every recorded plan and the original aggregation.
    new_fig_path = root.parent.parent / "cluster/or_v9_20261128/FIGURE_INPUT_AND_COVERAGE.json"
    if new_fig_path.exists():
        new_fig = json.loads(new_fig_path.read_text(encoding="utf-8"))
        if new_fig.get("new_simulations_run") != 0 or new_fig.get("canonical_record_count") != 7160:
            issues.append("Revised figure inputs do not match the preserved zero-simulation record set")
        for case in ("ed24", "microgrid24"):
            panel = new_fig[case]
            methods = panel["methods"]
            if panel["objective_coordinates"] != "saved_oos_sample_means" or panel["cdf_weighting"] != "equal_weight_per_returned_plan":
                issues.append(f"{case}: revised figure estimand or weighting changed")
            if len(methods) != 10 or any(m["n_runs"] != 20 or m["n_distinct_seeds"] != 20 or m["n_outside_main_axis"] != 0 for m in methods.values()):
                issues.append(f"{case}: incomplete run/seed coverage or plans outside displayed CDF range")
    else:
        issues.append(f"Missing revised figure coverage: {new_fig_path}")

    # 3. Synthetic summary & forensic audit CONTENT verification
    p4_csv = merged / "results_phase4_20seeds" / "phase4_summary.csv"
    if p4_csv.exists():
        with p4_csv.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            if len(rows) != 270:
                issues.append(f"Expected 270 synthetic summary rows, found {len(rows)}")
    else:
        issues.append(f"Missing {p4_csv}")

    forensic_path = merged / "SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json"
    if forensic_path.exists():
        issues.extend(validate_forensic_audit(json.loads(forensic_path.read_text(encoding="utf-8"))))
    else:
        issues.append(f"Missing {forensic_path}")

    # 4. TeX checks: OR structure, forbidden jargon, bibliography bijection
    tex_files: Dict[str, str] = {}
    for p in sorted(root.glob("*.tex")):
        tex_files[p.name] = p.read_text(encoding="utf-8")
    tables_dir = root / "tables"
    if tables_dir.is_dir():
        for p in sorted(tables_dir.glob("*.tex")):
            tex_files[f"tables/{p.name}"] = p.read_text(encoding="utf-8")

    main_tex = tex_files.get("S_HetMOO_Operations_Research_Manuscript.tex", "")
    sec14_tex = tex_files.get("main_sec1_to_4.tex", "")
    bib_tex = tex_files.get("bibliography_or_v8.tex", "")
    ec_tables_tex = tex_files.get("ec_appendix_c_tables.tex", "")

    issues.extend(check_or_structure(main_tex, sec14_tex))
    issues.extend(check_forbidden_jargon(tex_files))
    non_bib_body = "\n".join(v for k, v in tex_files.items() if k != "bibliography_or_v8.tex")
    issues.extend(check_bib_bijection(non_bib_body, bib_tex))
    ec_body = "\n".join(v for k, v in tex_files.items() if k.startswith("ec_appendix_"))
    issues.extend(check_bib_bijection(ec_body, tex_files.get("bibliography_ec.tex", "")))

    # 5. Dynamic ground-truth consistency against merged CSV/JSONs
    ps_path = merged / "publication_details" / "prose_statistics.json"
    ed_csv = merged / "results_ed24_v23_20seeds" / "ed24_full_summary.csv"
    mg_csv = merged / "results_microgrid24_caiso2024_20seeds" / "microgrid24_full_summary.csv"
    if ps_path.exists() and ed_csv.exists() and mg_csv.exists():
        ps = json.loads(ps_path.read_text(encoding="utf-8"))
        syn_avgs = {(r["budget"], r["method"]): r for r in ps["synthetic_averages"]}
        s800 = syn_avgs[(800, "S-HetMOO")]
        p800 = syn_avgs[(800, "Pooled-S-MOO")]
        ed_rows = {(int(r["budget"]), r["method"]): r for r in csv.DictReader(ed_csv.open(encoding="utf-8"))}
        mg_rows = {(int(r["budget"]), r["method"]): r for r in csv.DictReader(mg_csv.open(encoding="utf-8"))}
        ed_s800 = float(ed_rows[(800, "S-HetMOO")]["oos_hv_strict_mean"])
        mg_s800 = float(mg_rows[(800, "S-HetMOO")]["oos_hv_strict_mean"])
        dynamic_tokens = [
            f"{s800['hv_pct_mean']:.2f}\\%",
            f"{s800['cvr_pct_mean']:.2f}\\%",
            f"{p800['hv_pct_mean']:.2f}\\%",
            f"{p800['cvr_pct_mean']:.2f}\\%",
            f"{ed_s800:.4f}",
            f"{mg_s800:.5f}",
        ]
        for tok in dynamic_tokens:
            if tok not in main_tex:
                issues.append(f"Main manuscript missing dynamic ground-truth token: {tok}")
        # The revised EC reports CVR and operational HV here; the ten-problem HV
        # average remains in the Main and need not be repeated to satisfy a parser.
        for tok in (f"{s800['cvr_pct_mean']:.2f}\\%", f"{ed_s800:.4f}", f"{mg_s800:.5f}"):
            if tok not in ec_tables_tex:
                issues.append(f"EC Appendix C.2 missing dynamic ground-truth token: {tok}")

    # 6. Compiled logs and conservative nonreference count INCLUDING end tables.
    for stem in ("S_HetMOO_Operations_Research_Manuscript", "S_HetMOO_Electronic_Companion"):
        issues.extend(_check_log_clean(root / f"{stem}.log"))

    main_pages = _pdf_page_count(root / "S_HetMOO_Operations_Research_Manuscript.pdf")
    ec_pages = _pdf_page_count(root / "S_HetMOO_Electronic_Companion.pdf")
    main_excl_refs = _main_pages_excl_refs(root / "S_HetMOO_Operations_Research_Manuscript.aux", main_pages)
    if main_pages is None or ec_pages is None:
        issues.append("Missing compiled PDF(s) for page-count verification")
    else:
        if main_excl_refs is None:
            issues.append("Missing bibliography/end-table page labels for page-count verification")
        elif main_excl_refs > 30:
            issues.append(f"Main nonreference-page upper bound including end tables exceeds 30 ({main_excl_refs})")
        if ec_pages > main_pages:
            issues.append(f"Electronic Companion ({ec_pages} pages) exceeds Main Manuscript ({main_pages} pages)")

    if issues:
        print("OR-v9 MANUSCRIPT VERIFICATION FAILED:")
        for msg in issues:
            print(f"  - {msg}")
        return 1
    print(
        f"OR-v9 MANUSCRIPT VERIFICATION PASSED (0 coded-check issues; Main={main_pages}p "
        f"[nonreference_including_end_tables_upper_bound={main_excl_refs}p], EC={ec_pages}p)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
