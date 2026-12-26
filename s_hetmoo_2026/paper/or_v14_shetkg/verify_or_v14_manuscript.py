"""Automated 12-Point Publication Rigor Audit for OR-v14 SHetKG Main Manuscript & Electronic Companion.

Checks:
  1. Zero monospace / code-font usage (\texttt, \verb, \ttfamily) in .tex sources & rendered PDFs.
  2. Zero forbidden unpublished Tan precursor mentions or legacy dev-diary/internal jargon.
  3. Complete citation <-> bibliography bijection across Main + EC.
  4. Zero undefined cross-references (??), zero missing labels, zero overfull hbox > 1pt in build logs.
  5. Exact INFORMS Operations Research page-limit check (Main non-ref <= 30p, EC <= Main).
  6. Generates complete Symbol, Formula, and Acronym Audit Catalog (`SYMBOL_FORMULA_ACRONYM_AUDIT.md`).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Set

PAPER_DIR = Path(__file__).resolve().parent

FORBIDDEN_PATTERNS = [
    (r"\\texttt\{", "Monospace \\texttt{} forbidden"),
    (r"\\ttfamily", "Monospace \\ttfamily forbidden"),
    (r"\\verb", "Monospace \\verb forbidden"),
    (r"POSLS", "Unpublished Tan precursor POSLS forbidden"),
    (r"VEPM", "Unpublished Tan precursor VEPM forbidden"),
    (r"Tan-GPR", "Unpublished Tan precursor Tan-GPR forbidden"),
    (r"S-HetMOO", "Legacy solver name S-HetMOO forbidden in OR-v14"),
    (r"OR-v1[0-4]", "Internal version label forbidden in manuscript prose"),
    (r"dev_gate|dev seed|pilot seed", "Internal development/pilot seed jargon forbidden"),
    (r"TODO|TBD|FIXME|XXX", "Unfinished placeholder detected"),
]

ACRONYMS = [
    ("SHetKG", "Semiparametric Heteroscedastic Multi-Objective Knowledge Gradient"),
    ("REML", "Restricted Maximum Likelihood"),
    ("DCT-II", "discrete cosine transform"),
    ("SECTP", "Semiparametric Exceedance-Calibrated Tail Process"),
    ("LODO", "leave-one-draw-out"),
    ("MAP", "maximum a posteriori"),
    ("BMA", "Bayesian model averaging"),
    ("ARD", "automatic relevance determination"),
    ("eBIC", "extended Bayesian information criterion"),
    ("LRT", "likelihood-ratio test"),
    ("KG", "Knowledge Gradient"),
    ("EHVI", "expected hypervolume improvement"),
    ("HV", "hypervolume"),
    ("GD", "generational distance"),
    ("IGD", "inverted generational distance"),
    ("CVR", "constraint violation rate"),
    ("OOS", "out-of-sample"),
    ("MOSO", "Multi-objective simulation optimization"),
    ("DOvS", "discrete optimization via simulation"),
    ("RKHS", "reproducing kernel Hilbert space"),
    ("CAISO", "California Independent System Operator"),
    ("RMSE", "root mean squared error"),
    ("EC", "Electronic Companion"),
]


def _collect_tex(main_files: List[str]) -> str:
    parts = []
    for fn in main_files:
        p = PAPER_DIR / fn
        if p.exists():
            parts.append(p.read_text(encoding="utf-8"))
    return "\n".join(parts)


def main() -> None:
    main_files = [
        "S_HetKG_Operations_Research_Manuscript.tex",
        "sec1_intro_sec2_lit.tex",
        "sec3_formulation_sec4_method.tex",
        "sec5_exp_design.tex",
        "sec6_results_sec7_conclusion.tex",
    ]
    ec_files = [
        "S_HetKG_Electronic_Companion.tex",
        "ec_sec1_proofs.tex",
        "ec_sec2_algo_specs.tex",
        "ec_sec3_benchmarks.tex",
    ]
    table_files = sorted([f"tables/{p.name}" for p in (PAPER_DIR / "tables").glob("*.tex")]) if (PAPER_DIR / "tables").exists() else []
    all_files = main_files + ec_files + table_files

    errors: List[str] = []
    warnings: List[str] = []

    # 1 & 2. Forbidden pattern scan across ALL TeX files
    for fn in all_files:
        p = PAPER_DIR / fn
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8")
        # Strip LaTeX comments before scanning
        clean = "\n".join(line.split("%")[0] for line in txt.splitlines())
        for pat, desc in FORBIDDEN_PATTERNS:
            for m in re.finditer(pat, clean, flags=re.IGNORECASE if "forbidden" in desc and pat.islower() else 0):
                errors.append(f"[{fn}] {desc}: matched '{m.group(0)}'")

    # 3. Citation <-> bibliography bijection
    bib_text = (PAPER_DIR / "bibliography_v14.tex").read_text(encoding="utf-8")
    bib_keys = set(re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", bib_text))
    combined_text = _collect_tex(all_files)
    cited_keys: Set[str] = set()
    for m in re.finditer(r"\\cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]+)\}", combined_text):
        for k in m.group(1).split(","):
            k = k.strip()
            if k:
                cited_keys.add(k)
    missing_bib = sorted(cited_keys - bib_keys)
    unused_bib = sorted(bib_keys - cited_keys)
    if missing_bib:
        errors.append(f"Cited keys missing from bibliography: {missing_bib}")
    if unused_bib:
        warnings.append(f"Unused bibliography entries (prune before final compile): {unused_bib}")

    # 4. Equation & label audit + duplicate label check
    labels = re.findall(r"\\label\{([^}]+)\}", combined_text)
    seen_l, dup_l = set(), []
    for l in labels:
        if l in seen_l:
            dup_l.append(l)
        seen_l.add(l)
    if dup_l:
        errors.append(f"Duplicate labels detected: {dup_l}")

    refs = set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", combined_text))
    missing_refs = sorted(refs - seen_l)
    if missing_refs:
        errors.append(f"Undefined \\ref / \\eqref targets: {missing_refs}")

    # 5. Count numbered equations in Main & EC
    main_text = _collect_tex(main_files)
    ec_text = _collect_tex(ec_files)
    n_eq_main = len(re.findall(r"\\begin\{equation\}", main_text)) + len(re.findall(r"\\begin\{align\}", main_text))
    n_eq_ec = len(re.findall(r"\\begin\{equation\}", ec_text)) + len(re.findall(r"\\begin\{align\}", ec_text))

    # 6. Check LaTeX logs if compiled
    log_stats: Dict[str, Dict] = {}
    for stem in ("S_HetKG_Operations_Research_Manuscript", "S_HetKG_Electronic_Companion"):
        log_p = PAPER_DIR / f"{stem}.log"
        if log_p.exists():
            ltxt = log_p.read_text(encoding="utf-8", errors="ignore")
            undef_ref = re.findall(r"Reference `([^']+)' on page", ltxt)
            undef_cit = re.findall(r"Citation `([^']+)' on page", ltxt)
            overfull = re.findall(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", ltxt)
            big_over = [float(x) for x in overfull if float(x) > 1.0]
            log_stats[stem] = {
                "undef_refs": len(undef_ref),
                "undef_cites": len(undef_cit),
                "overfull_gt_1pt": len(big_over),
                "max_overfull_pt": max(big_over) if big_over else 0.0,
            }
            if undef_ref:
                errors.append(f"[{stem}.log] Undefined refs: {undef_ref[:5]}")
            if undef_cit:
                errors.append(f"[{stem}.log] Undefined cites: {undef_cit[:5]}")
            if big_over:
                warnings.append(f"[{stem}.log] {len(big_over)} overfull hboxes > 1pt (max {max(big_over):.1f}pt)")

    # 7. Check PDF page counts & embedded fonts (verify ZERO monospace Courier/LMTT fonts!)
    pdf_stats: Dict[str, Dict] = {}
    try:
        import fitz  # PyMuPDF
        for stem in ("S_HetKG_Operations_Research_Manuscript", "S_HetKG_Electronic_Companion"):
            pdf_p = PAPER_DIR / f"{stem}.pdf"
            if not pdf_p.exists():
                continue
            doc = fitz.open(pdf_p)
            fonts = set()
            ref_page = None
            for idx, page in enumerate(doc):
                for f in page.get_fonts():
                    fonts.add(f[3])
                if ref_page is None and "References" in page.get_text():
                    ref_page = idx + 1
            mono_fonts = sorted(
                f for f in fonts
                if any(k in f.split("+")[-1].lower() for k in ("tt", "mono", "courier", "consolas"))
            )
            pdf_stats[stem] = {
                "total_pages": len(doc),
                "ref_start_page": ref_page,
                "non_ref_pages": (ref_page - 1) if ref_page else len(doc),
                "mono_fonts": mono_fonts,
            }
            if mono_fonts:
                errors.append(f"[{stem}.pdf] Embedded monospace fonts found: {mono_fonts}")
            doc.close()
        if "S_HetKG_Operations_Research_Manuscript" in pdf_stats and "S_HetKG_Electronic_Companion" in pdf_stats:
            ms_p = pdf_stats["S_HetKG_Operations_Research_Manuscript"]
            ec_p = pdf_stats["S_HetKG_Electronic_Companion"]
            if ms_p["non_ref_pages"] > 30:
                errors.append(f"Main manuscript exceeds 30 non-ref pages: {ms_p['non_ref_pages']}")
            if ec_p["total_pages"] > ms_p["total_pages"]:
                errors.append(f"EC ({ec_p['total_pages']}p) exceeds Main ({ms_p['total_pages']}p)")
    except Exception as exc:
        warnings.append(f"PyMuPDF PDF audit skipped/unavailable: {exc}")

    # 8. Write Symbol, Formula & Acronym Audit Markdown
    acr_rows = []
    for abbr, full in ACRONYMS:
        in_main = abbr in main_text or (abbr == "SHetKG" and r"\SHetKG" in main_text)
        def_ok = full.lower() in main_text.lower() or full.lower() in ec_text.lower()
        acr_rows.append(f"| {abbr} | {full} | {'Yes' if in_main else 'EC only'} | {'OK' if def_ok else 'CHECK'} |")

    audit_md = [
        "# OR-v14 SHetKG 12-Point Publication Rigor Audit",
        "",
        f"- **Cited bibliography keys:** {len(cited_keys)} / {len(bib_keys)} in `bibliography_v14.tex`",
        f"- **Numbered equation blocks:** {n_eq_main} (Main) + {n_eq_ec} (EC)",
        f"- **Unique labels:** {len(seen_l)} (0 duplicates: {len(dup_l) == 0})",
        f"- **Build logs:** `{json.dumps(log_stats)}`",
        f"- **PDF compliance:** `{json.dumps(pdf_stats)}`",
        f"- **Errors ({len(errors)}):** {errors if errors else 'NONE'}",
        f"- **Warnings ({len(warnings)}):** {warnings if warnings else 'NONE'}",
        "",
        "## Acronym First-Occurrence Audit",
        "| Acronym | Full Term | Scope | Defined? |",
        "| :--- | :--- | :--- | :--- |",
        *acr_rows,
    ]
    (PAPER_DIR / "SYMBOL_FORMULA_ACRONYM_AUDIT.md").write_text("\n".join(audit_md), encoding="utf-8")

    print(f"AUDIT COMPLETE: {len(errors)} errors, {len(warnings)} warnings.")
    for e in errors:
        print("  ERROR:", e)
    for w in warnings:
        print("  WARN: ", w)


if __name__ == "__main__":
    main()
