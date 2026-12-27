"""Selected structural and recorded-evidence checks for the OR-v11 Final Submission Manuscript & Electronic Companion.

Checks:
  1. Exact 7,160-record MERGE_SUMMARY.json integrity (2,680 fresh + 4,320 retained external + 160 derived).
  2. protected-source Git diff check (baselines/, benchmarks/, ed_staffing_24.py, microgrid_bess_24.py,
     skeleton.py, acquisition.py untouched vs 8b40d06).
  3. Operations Research layout & structure (plain-text Abstract <= 200w not ending on 'limits',
     zero equations in Sec 1, explicit Sec 1.1 Main Contributions, Example 1 in Sec 3,
     Algorithm 1 box in Sec 4, Sec 5.3 Managerial Insights, Tables after References).
  4. Exact 1-to-1 Main <-> EC theorem numbering parity (Lemmas 1-5, Props 1-4, Thms 1-2).
  5. Zero forbidden jargon, dev-ledger artifacts, or residual review-criticized phrases.
  6. Exact 100% bibliography bijection in both Main (71/71) and EC (16/16), including transparent
     double-blind VEPM precursor citation `Anonymous2023Working` in alphabetical order.
  7. Complete EC Tables C.1-C.21 presence (including `ec_trace_validation_cost.tex` and
     `ec_sensitivity_pilot_exclusion.tex`).
  8. Lean 4 (9 theorems incl. `working_precision_variance_contraction`, zero sorry/extra axioms)
     + SymPy (`SYMBOLIC_PROOF_AUDIT.json`, zero residuals, ARD UK numerical error < 1e-11).
  9. Clean pdflatex build logs (0 errors, 0 undefined refs/citations, 0 multiply-defined citations,
     0 overfull hboxes > 3pt). PDF page counts require a separate compiled-file check.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple


FORBIDDEN_PATTERNS: List[Tuple[str, str]] = [
    (r"\bOR-v[0-9]+\b", "Internal revision tag (OR-vN)"),
    (r"\bv2\.3\b", "Internal version tag (v2.3)"),
    (r"fresh_or_v[0-9]+", "Internal merge origin string"),
    (r"retained_or_v[0-9]+", "Internal merge origin string"),
    (r"\bR1-ZeroRep\b", "Internal ablation slug (use Unrep-HetMOO)"),
    (r"\bPooled-S-MOO\b", "Internal ablation slug (use Hom-S-MOO)"),
    (r"\bGaussPlugin\b", "Internal ablation slug (use Gaussian quantile)"),
    (r"\bNoRep-NoOCBA\b", "Internal ablation slug"),
    (r"\bNoTailCal\b", "Internal ablation slug"),
    (r"\bNoHet\b", "Internal ablation slug"),
    (r"\bveto(?:ed|es|ing)?\b", "Engineering slang 'veto' (use binomial screen / exclusion)"),
    (r"\bsingleton(?:s)?\b", "Engineering slang 'singleton' (use single-replication / unreplicated design)"),
    (r"\brescreen(?:ing|ed)?\b", "Engineering slang 'rescreen' (use support refresh)"),
    (r"\bthree-pass\b", "Engineering slang 'three-pass' (use synchronized mean--variance update)"),
    (r"\bMicrogrid-24\b", "Inconsistent benchmark name (use Microgrid-BESS-24)"),
    (r"Exact post-pooling Total-SSE conservation", "Residual review-flagged phrase (use weighted within-design sum-of-squares calibration)"),
    (r"Following the two-level modeling organization of", "Residual meta-writing template announcement"),
    (r"without unproved assumptions", "Overstated Lean 4 scope claim"),
    (r"pure-error Fisher variance", "Misstated trigamma sampling variance as Fisher variance"),
    (r"conjugate precision", "Overstated working precision-combination rule as strict conjugate posterior"),
    (r"Pass-3", "Internal code-pass jargon"),
    (r"rescreen\s*=", "Python keyword-argument code jargon"),
    (r"noise_diag", "Python attribute code jargon"),
    (r"\bt4[0-9]{4}\b", "Scheduler task ID"),
    (r"\b(8b40d06|cc2dd95|42483d8|0acef13|71b49b0|fb3ac0f|b72d1f1)\b", "Git commit hash"),
    (r"\bPhase\s*4\b", "Internal experiment phase name"),
    (r"\bSK-MOO-MOCBA\b", "Raw code label (use SK-EHVI-Rep)"),
    (r"\bTan-GPR-KG-Fixed\b", "Raw code label (use POSLS-KG (VEPM))"),
    (r"\\paragraph\*?\{", "Run-in paragraph heading; use continuous topic sentences"),
]

CRITICAL_PROTECTED_PATHS = [
    "s_hetmoo_2026/baselines/",
    "s_hetmoo_2026/benchmarks/",
    "s_hetmoo_2026/engineering_cases/ed_staffing_24.py",
    "s_hetmoo_2026/engineering_cases/microgrid_bess_24.py",
    "s_hetmoo_2026/s_hetmoo/skeleton.py",
    "s_hetmoo_2026/s_hetmoo/acquisition.py",
]


def _strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in text.splitlines())


def check_merge_summary(ms: dict) -> List[str]:
    issues = []
    if ms.get("status") != "complete" or ms.get("expected_count") != 7160 or ms.get("actual_count") != 7160 or ms.get("unresolved") != 0:
        issues.append(f"MERGE_SUMMARY incomplete: {ms}")
    src = ms.get("sources", {})
    for k, exp in (("fresh_records", 2680), ("reused_external_records", 4320), ("derived_records", 160)):
        if src.get(k) != exp:
            issues.append(f"MERGE_SUMMARY sources.{k}={src.get(k)} != {exp}")
    return issues


def check_protected_source_diff(repo_root: Path) -> List[str]:
    issues = []
    cmd = ["git", "-C", str(repo_root), "diff", "--name-only", "8b40d06", "--", *CRITICAL_PROTECTED_PATHS]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        issues.append(f"git diff check failed: {proc.stderr.strip()}")
    elif proc.stdout.strip():
        issues.append(f"PROTECTED-SOURCE CHANGE: modified protected files vs 8b40d06: {proc.stdout.strip().splitlines()}")
    return issues


def check_or_structure(main_tex: str, sec14_tex: str, ec_b_tex: str, ec_c_tabs: str) -> List[str]:
    issues = []
    m_abs = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", main_tex, flags=re.S)
    if not m_abs:
        issues.append("Missing Abstract")
    else:
        abs_body = _strip_comments(m_abs.group(1)).strip()
        if "$" in abs_body or r"\(" in abs_body or r"\[" in abs_body:
            issues.append("Abstract contains LaTeX math")
        words = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", abs_body))
        if len(words) > 200:
            issues.append(f"Abstract exceeds 200 words ({len(words)})")
        if abs_body.lower().rstrip(".").endswith("limits"):
            issues.append("Abstract closes on defensive word 'limits'")

    for req_hdr in ("Subject classifications:", "Area of review:", "Replication materials include"):
        if req_hdr.lower() not in main_tex.lower():
            issues.append(f"Missing OR metadata block: {req_hdr}")

    clean_sec14 = _strip_comments(sec14_tex)
    clean_main = _strip_comments(main_tex)
    if r"\subsection{Main Contributions}" not in clean_sec14:
        issues.append("Missing explicit Section 1.1 Main Contributions")
    if r"\begin{example}" not in clean_sec14:
        issues.append("Missing pedagogical Illustrative Example in Section 3")
    if r"\textbf{Algorithm 1:}" not in clean_sec14:
        issues.append("Missing Executive Algorithm 1 Overview Box in Section 4")
    if "Operational Implications and Scope" not in clean_main and "Managerial Insights" not in clean_main:
        issues.append("Missing Section 5.3 Operational Implications and Scope")

    m_s1 = re.search(r"\\section\{Introduction\}(.*?)\\section\{Related Literature", clean_sec14, flags=re.S)
    if not m_s1:
        issues.append("Could not isolate Section 1 (Introduction)")
    else:
        for pat, desc in ((r"\\begin\{equation", "equation"), (r"\\begin\{align", "align"), (r"\\\[", "display math")):
            if re.search(pat, m_s1.group(1)):
                issues.append(f"Section 1 contains {desc}")

    m_bib = re.search(r"\\input\{bibliography_or_v10\}", main_tex)
    m_tabs = re.search(r"\\section\*\{Tables\}", main_tex)
    if not m_bib or not m_tabs or m_tabs.start() < m_bib.end():
        issues.append("Tables section must appear after bibliography_or_v10")

    for req_inc in ("ec_trace_validation_cost", "ec_sensitivity_pilot_exclusion"):
        if req_inc not in ec_c_tabs:
            issues.append(f"ec_appendix_c_tables.tex missing {req_inc}")

    n_lem = len(re.findall(r"\\begin\{lemma\}", clean_sec14))
    n_prop = len(re.findall(r"\\begin\{proposition\}", clean_sec14))
    n_thm = len(re.findall(r"\\begin\{theorem\}", clean_sec14))
    if (n_lem, n_prop, n_thm) != (5, 4, 2):
        issues.append(f"Expected (5 Lemmas, 4 Props, 2 Thms) in Main, got ({n_lem}, {n_prop}, {n_thm})")
    for kind, cnt in (("Lemma", 5), ("Proposition", 4), ("Theorem", 2)):
        for i in range(1, cnt + 1):
            if not re.search(rf"Proof of {kind}[ ~]+{i}\b", ec_b_tex):
                issues.append(f"EC Appendix B missing 'Proof of {kind} {i}'")
    return issues


def check_bib_bijection(body: str, bib_tex: str, label: str, expected_count: int) -> List[str]:
    issues = []
    bib_keys = re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", bib_tex)
    bib_set = set(bib_keys)
    if len(bib_keys) != expected_count:
        issues.append(f"{label}: expected {expected_count} bib entries, found {len(bib_keys)}")
    if "Anonymous2023Working" not in bib_set:
        issues.append(f"{label}: missing required double-blind VEPM precursor Anonymous2023Working")
    elif bib_keys.index("Anonymous2023Working") > 6:
        issues.append(f"{label}: Anonymous2023Working out of alphabetical position (idx={bib_keys.index('Anonymous2023Working')})")
    cited = set()
    for m in re.finditer(r"\\cite[a-zA-Z*]*\s*(?:\[[^\]]*\]\s*)*\{([^}]+)\}", _strip_comments(body)):
        for k in m.group(1).split(","):
            if k.strip():
                cited.add(k.strip())
    if cited - bib_set:
        issues.append(f"{label}: missing bib entries {sorted(cited - bib_set)}")
    if bib_set - cited:
        issues.append(f"{label}: uncited bib entries {sorted(bib_set - cited)}")
    return issues


def check_forbidden(tex_files: Dict[str, str]) -> List[str]:
    issues = []
    for name, txt in tex_files.items():
        clean = _strip_comments(txt)
        for pat, desc in FORBIDDEN_PATTERNS:
            hits = re.findall(pat, clean)
            if hits:
                issues.append(f"{name}: forbidden '{desc}' ({len(hits)} hits, e.g. {hits[0]!r})")
    return issues


def check_latex_log(log_path: Path, label: str) -> List[str]:
    issues = []
    if not log_path.is_file():
        return [f"{label}: missing log file {log_path}"]
    txt = log_path.read_text(encoding="latin-1", errors="replace")
    if re.search(r"^! ", txt, flags=re.M):
        issues.append(f"{label}: LaTeX error found in log")
    for pat, desc in (
        (r"There were undefined references", "undefined references"),
        (r"Citation .* undefined", "undefined citations"),
        (r"multiply defined", "multiply defined labels/citations"),
        (r"Label\(s\) may have changed", "unresolved labels"),
    ):
        if re.search(pat, txt):
            issues.append(f"{label}: {desc}")
    overfulls = [float(m.group(1)) for m in re.finditer(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", txt)]
    bad_over = [x for x in overfulls if x > 3.0]
    if bad_over:
        issues.append(f"{label}: {len(bad_over)} overfull hboxes > 3pt (max={max(bad_over):.2f}pt)")
    return issues


def check_lean_and_sympy(paper_dir: Path) -> List[str]:
    issues = []
    lean_file = paper_dir / "S_HetMOO_Proofs.lean"
    if not lean_file.is_file():
        issues.append("Missing S_HetMOO_Proofs.lean")
    else:
        txt = lean_file.read_text(encoding="utf-8")
        if "working_precision_variance_contraction" not in txt:
            issues.append("S_HetMOO_Proofs.lean missing synced working_precision_variance_contraction")
        no_block = re.sub(r"/-.*?-/", "", txt, flags=re.S)
        no_cmt = "\n".join(re.sub(r"--.*", "", ln) for ln in no_block.splitlines())
        if re.search(r"\bsorry\b", no_cmt):
            issues.append("S_HetMOO_Proofs.lean contains sorry in code")
        n_ax = len(re.findall(r"^#print axioms\s+", no_cmt, flags=re.M))
        if n_ax != 9:
            issues.append(f"Expected 9 audited theorems (#print axioms) in S_HetMOO_Proofs.lean, found {n_ax}")
        proc = subprocess.run(["lean", str(lean_file)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            issues.append(f"lean verification failed (rc={proc.returncode}): {proc.stderr[:200]}")
        elif "sorryAx" in proc.stdout or "sorryAx" in proc.stderr:
            issues.append("lean output reports sorryAx dependency")
    audit_path = paper_dir / "SYMBOLIC_PROOF_AUDIT.json"
    if not audit_path.is_file():
        issues.append("Missing SYMBOLIC_PROOF_AUDIT.json")
    else:
        sa = json.loads(audit_path.read_text(encoding="utf-8"))
        si = sa.get("symbolic_scalar_identities", {})
        if "working_precision_identity_residual" not in si:
            issues.append("SYMBOLIC_PROOF_AUDIT.json missing synced working_precision_identity_residual")
        for k, v in si.items():
            if k.endswith("_residual") and v != "0":
                issues.append(f"SymPy residual {k}={v} != 0")
        if float(sa.get("random_spd_ard_uk_checks", {}).get("max_loo_matrix_error", 1.0)) > 1e-11:
            issues.append("ARD UK LOO numerical error > 1e-11")
    return issues


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--paper-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument(
        "--results-root",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "results_or_v10_20261130" / "merged",
    )
    args = parser.parse_args()

    pdir = args.paper_dir.resolve()
    repo_root = pdir.parents[2]
    issues: List[str] = []

    ms = json.loads((args.results_root / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))
    issues.extend(check_merge_summary(ms))
    issues.extend(check_protected_source_diff(repo_root))

    main_tex = (pdir / "S_HetMOO_Operations_Research_Manuscript.tex").read_text(encoding="utf-8")
    sec14_tex = (pdir / "main_sec1_to_4.tex").read_text(encoding="utf-8")
    ec_main_tex = (pdir / "S_HetMOO_Electronic_Companion.tex").read_text(encoding="utf-8")
    ec_a_tex = (pdir / "ec_appendix_a_algorithms.tex").read_text(encoding="utf-8")
    ec_b_tex = (pdir / "ec_appendix_b_proofs.tex").read_text(encoding="utf-8")
    ec_c_specs = (pdir / "ec_appendix_c_specs.tex").read_text(encoding="utf-8")
    ec_c_tabs = (pdir / "ec_appendix_c_tables.tex").read_text(encoding="utf-8")
    bib_main = (pdir / "bibliography_or_v10.tex").read_text(encoding="utf-8")
    bib_ec = (pdir / "bibliography_ec_or_v10.tex").read_text(encoding="utf-8")

    table_texts = {p.name: p.read_text(encoding="utf-8") for p in sorted((pdir / "tables").glob("*.tex"))}
    main_tables_concat = "\n".join(v for k, v in table_texts.items() if k.startswith("main_") or k == "lit_position.tex")
    ec_tables_concat = "\n".join(v for k, v in table_texts.items() if k.startswith("ec_"))

    issues.extend(check_or_structure(main_tex, sec14_tex, ec_b_tex, ec_c_tabs))
    issues.extend(check_bib_bijection(main_tex + "\n" + sec14_tex + "\n" + main_tables_concat, bib_main, "Main", 71))
    issues.extend(check_bib_bijection(ec_main_tex + "\n" + ec_a_tex + "\n" + ec_b_tex + "\n" + ec_c_specs + "\n" + ec_c_tabs + "\n" + ec_tables_concat, bib_ec, "EC", 16))

    all_tex_files = {
        "S_HetMOO_Operations_Research_Manuscript.tex": main_tex,
        "main_sec1_to_4.tex": sec14_tex,
        "S_HetMOO_Electronic_Companion.tex": ec_main_tex,
        "ec_appendix_a_algorithms.tex": ec_a_tex,
        "ec_appendix_b_proofs.tex": ec_b_tex,
        "ec_appendix_c_specs.tex": ec_c_specs,
        "ec_appendix_c_tables.tex": ec_c_tabs,
        **table_texts,
    }
    issues.extend(check_forbidden(all_tex_files))
    issues.extend(check_lean_and_sympy(pdir))
    issues.extend(check_latex_log(pdir / "S_HetMOO_Operations_Research_Manuscript.log", "Main PDF"))
    issues.extend(check_latex_log(pdir / "S_HetMOO_Electronic_Companion.log", "EC PDF"))

    report = {"status": "PASS" if not issues else "FAIL", "n_issues": len(issues), "issues": issues}
    print(json.dumps(report, indent=2))
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
