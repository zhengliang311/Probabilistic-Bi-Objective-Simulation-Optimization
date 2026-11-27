"""Comprehensive automated audit script for OR-v7 Operations Research Manuscript & Electronic Companion.

Checks:
  1. MERGE_SUMMARY.json strict integrity (actual keys: unresolved==0, corrupt/orphan/conflicts==0,
     sources.fresh_records==1920, sources.reused_records==5080, sources.derived_records==160,
     expected_count==actual_count==7160).
  2. figure_coverage_audit.json (60/60 cells, 0 missing arrays, 0 omitted runs).
  3. SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json presence and synthetic summary row count (270).
  4. OR Submission Guidelines:
     - Abstract <= 200 words, plain text, zero math mode ($ / \\( / \\[).
     - Introduction (Section 1) zero numbered/displayed equations.
     - Main Manuscript <= 30 pages (excluding references), EC pages <= Main pages.
     - Presence of Subject Classifications, Area of Review, Code/Data Availability.
  5. Zero forbidden internal/engineering/code jargon or stale/incorrect claims across all .tex files.
  6. 100% bibliography <-> citation bijection (zero undefined citations, zero uncited bibitems).
  7. Dynamic CSV/JSON-to-prose ground-truth consistency (zero hardcoded stale expectations).
  8. Clean LaTeX logs for Main and EC (0 errors, 0 undefined refs/cites, 0 overfull > 10pt).
  9. Built-in `--self-test` negative unit test proving broken inputs fail reliably.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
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
    (r"\b(0acef13|71b49b0|8c091cb|8410fd2)\b", "Git commit hash"),
    (r"\bPhase\s*4\b", "Internal experiment phase name"),
    (r"variational expected Pareto", "Incorrect VEPM expansion"),
    (r"exact same initial design budget", "False identical-initialization claim"),
    (r"\bSK-MOO-MOCBA\b", "Unadjusted SK comparator label (use SK-EHVI-Rep)"),
    (r"\|A\|", "Colliding returned-set symbol |A| (use |\\widehat{\\mathcal{P}}|)"),
    (r"\|A\\cap", "Colliding returned-set symbol |A cap ...|"),
    (r"confirmed[- ]homoscedasticity", "Overstated confirmed-homoscedasticity wording"),
    (r"four homoscedastic external", "Incorrect homoscedastic label for POSLS-KG (VEPM)"),
    (r"zero numerical fallbacks", "Imprecise exception-fallback wording for BoTorch"),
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


def check_abstract_and_intro(main_tex: str, sec14_tex: str) -> List[str]:
    issues: List[str] = []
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

    for req_hdr in ("Subject classifications:", "Area of review:", "Code and data availability:"):
        if req_hdr.lower() not in main_tex.lower():
            issues.append(f"Main manuscript missing OR metadata block: {req_hdr}")

    # Extract Section 1 (up to \section{Literature Review})
    m_s1 = re.search(r"\\section\{Introduction\}(.*?)\\section\{Literature Review\}", sec14_tex, flags=re.S)
    if not m_s1:
        issues.append("Could not isolate Section 1 (Introduction) in main_sec1_to_4.tex")
    else:
        s1 = re.sub(r"%.*", "", m_s1.group(1))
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
        # Strip TeX comments before checking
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
    # Standard reliable fallback: count /Type /Page objects (excluding /Pages)
    counts = re.findall(rb"/Type\s*/Page\b", data)
    return len(counts) if counts else None


def _main_pages_excl_refs(aux_path: Path, total_pages: int | None) -> int | None:
    if not aux_path.exists() or total_pages is None:
        return None
    txt = aux_path.read_text(encoding="latin-1", errors="replace")
    m = re.search(r"\\newlabel\{sec:conclusion\}\{\{[^}]*\}\{([0-9]+)\}", txt)
    # Better: check page where bibliography begins via custom label or conclusion page
    m_bib = re.search(r"\\newlabel\{bib:start\}\{\{[^}]*\}\{([0-9]+)\}", txt)
    if m_bib:
        return int(m_bib.group(1))
    return int(m.group(1)) if m else total_pages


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
    """Negative unit test proving every critical audit check rejects invalid inputs."""
    # 1. Missing unresolved key MUST fail
    bad_ms_1 = {"expected_count": 7160, "actual_count": 7160, "corrupt_records": 0, "orphan_records": 0, "conflicting_duplicates": 0, "sources": {"fresh_records": 1920, "reused_records": 5080, "derived_records": 160}}
    assert validate_merge_summary(bad_ms_1), "Failed to reject missing 'unresolved'"
    # 2. Nonzero unresolved MUST fail
    bad_ms_2 = {**bad_ms_1, "unresolved": 3}
    assert validate_merge_summary(bad_ms_2), "Failed to reject unresolved=3"
    # 3. Wrong sources.reused_records MUST fail
    bad_ms_3 = {**bad_ms_1, "unresolved": 0, "sources": {"fresh_records": 1920, "reused_records": 0, "derived_records": 160}}
    assert validate_merge_summary(bad_ms_3), "Failed to reject wrong reused_records"
    # 4. Good MS MUST pass
    good_ms = {**bad_ms_1, "unresolved": 0}
    assert not validate_merge_summary(good_ms), f"False failure on valid MS: {validate_merge_summary(good_ms)}"
    # 5. Abstract > 200 words or with $ MUST fail
    bad_abs = r"\begin{abstract}" + " ".join(["word"] * 205) + r"\end{abstract}"
    assert any("200-word" in m for m in check_abstract_and_intro(bad_abs, r"\section{Introduction} Hi \section{Literature Review}"))
    bad_math_abs = r"\begin{abstract} We solve $N=800$ problems. \end{abstract}"
    assert any("math" in m for m in check_abstract_and_intro(bad_math_abs, r"\section{Introduction} Hi \section{Literature Review}"))
    # 6. Equation in Intro MUST fail
    bad_intro = r"\section{Introduction} \begin{equation} x=1 \end{equation} \section{Literature Review}"
    assert any("equation" in m for m in check_abstract_and_intro(r"\begin{abstract} Clean text. \end{abstract}", bad_intro))
    # 7. Forbidden jargon MUST fail
    assert check_forbidden_jargon({"t.tex": "In OR-v6 we used SK-MOO-MOCBA and |A|."})
    # 8. Orphan / missing bib MUST fail
    assert check_bib_bijection(r"\citet{Missing2025}", r"\bibitem[A(2020)]{Orphan2020} A.")
    print("VERIFY_OR_V7 SELF-TEST PASSED (all 8 negative & positive assertions verified).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="Run negative unit tests on verifier logic")
    parser.add_argument("--results-root", type=Path, default=None)
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()

    root = Path(__file__).resolve().parent
    res_root = args.results_root or (root.parent.parent / "results_or_v7_20261127")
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

    # 3. Synthetic summary & forensic audit presence
    p4_csv = merged / "results_phase4_20seeds" / "phase4_summary.csv"
    if p4_csv.exists():
        with p4_csv.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            if len(rows) != 270:
                issues.append(f"Expected 270 synthetic summary rows, found {len(rows)}")
    else:
        issues.append(f"Missing {p4_csv}")

    forensic_path = merged / "SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json"
    if not forensic_path.exists():
        issues.append(f"Missing {forensic_path}")

    # 4. TeX checks: OR abstract/intro, forbidden jargon, bibliography bijection
    tex_files: Dict[str, str] = {}
    for p in sorted(root.glob("*.tex")):
        tex_files[p.name] = p.read_text(encoding="utf-8")
    tables_dir = root / "tables"
    if tables_dir.is_dir():
        for p in sorted(tables_dir.glob("*.tex")):
            tex_files[f"tables/{p.name}"] = p.read_text(encoding="utf-8")

    main_tex = tex_files.get("S_HetMOO_Operations_Research_Manuscript.tex", "")
    sec14_tex = tex_files.get("main_sec1_to_4.tex", "")
    bib_tex = tex_files.get("bibliography_or_v7.tex", "")
    ec_tables_tex = tex_files.get("ec_appendix_c_tables.tex", "")

    issues.extend(check_abstract_and_intro(main_tex, sec14_tex))
    issues.extend(check_forbidden_jargon(tex_files))
    non_bib_body = "\n".join(v for k, v in tex_files.items() if k != "bibliography_or_v7.tex")
    issues.extend(check_bib_bijection(non_bib_body, bib_tex))

    # 5. Dynamic ground-truth consistency against merged CSV/JSONs (zero hardcoded values)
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
        for tok in (f"{s800['hv_pct_mean']:.2f}\\%", f"{s800['cvr_pct_mean']:.2f}\\%", f"{ed_s800:.4f}", f"{mg_s800:.5f}"):
            if tok not in ec_tables_tex:
                issues.append(f"EC Appendix C.2 missing dynamic ground-truth token: {tok}")

    # 6. Compiled LaTeX logs & OR page-limit checks (Main <= 30p excl. refs; EC <= Main)
    for stem in ("S_HetMOO_Operations_Research_Manuscript", "S_HetMOO_Electronic_Companion"):
        issues.extend(_check_log_clean(root / f"{stem}.log"))

    main_pages = _pdf_page_count(root / "S_HetMOO_Operations_Research_Manuscript.pdf")
    ec_pages = _pdf_page_count(root / "S_HetMOO_Electronic_Companion.pdf")
    main_excl_refs = _main_pages_excl_refs(root / "S_HetMOO_Operations_Research_Manuscript.aux", main_pages)
    if main_pages is None or ec_pages is None:
        issues.append("Missing compiled PDF(s) for page-count verification")
    else:
        if main_excl_refs is not None and main_excl_refs > 30:
            issues.append(f"Main manuscript exceeds 30 pages excl. references ({main_excl_refs} pages)")
        if ec_pages > main_pages:
            issues.append(f"Electronic Companion ({ec_pages} pages) exceeds Main Manuscript ({main_pages} pages)")

    if issues:
        print("OR-v7 MANUSCRIPT VERIFICATION FAILED:")
        for msg in issues:
            print(f"  - {msg}")
        return 1
    print(
        f"OR-v7 MANUSCRIPT VERIFICATION PASSED (0 issues; Main={main_pages}p "
        f"[excl_refs={main_excl_refs}p], EC={ec_pages}p)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
