"""Rebuild OR-v3 (or 5c23163) tables, figures, and PDFs from a verified MERGE_SUMMARY.json."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAPERS = ["S_HetMOO_Electronic_Companion", "S_HetMOO_Operations_Research_Manuscript"]
TABLES = [
    "main_synthetic",
    "main_ablation",
    "main_engineering",
    "ec_synthetic",
    "ec_pairwise",
    "ec_components",
    "ec_engineering",
    "ec_threshold",
    "ec_allocation",
    "ec_costs",
]
FIG_STEMS = [
    "fig1_scaling_synthetic",
    "fig2_mechanism_diagnostics",
    "fig3_ed24_operational",
    "fig4_microgrid24_operational",
]


def _run(cmd, cwd=ROOT, env=None):
    print(">>> " + " ".join(map(str, cmd)), flush=True)
    subprocess.run(list(map(str, cmd)), cwd=str(cwd), env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description="Rebuild tables, figures, and PDFs from a verified OR-v3 merge")
    parser.add_argument(
        "--results-root",
        type=Path,
        default=ROOT / "results_or_v3_20261123" / "merged",
        help="Verified merged result root containing MERGE_SUMMARY.json",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "paper" / "or_v3_build",
        help="Isolated build output directory (preserves paper/ in-place historical/canonical files)",
    )
    parser.add_argument("--skip-pdf", action="store_true", help="Prepare tables/figures only and skip pdflatex")
    args = parser.parse_args()

    res_root = args.results_root.resolve()
    output = args.out_dir.resolve()
    if output in ((ROOT / "paper").resolve(), (ROOT / "paper" / "figures").resolve(), (ROOT / "paper" / "revision_20261123").resolve()):
        raise ValueError("Choose a dedicated --out-dir so canonical paper/ and historical paper/revision_20261123/ are preserved")

    receipt_path = res_root / "MERGE_SUMMARY.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    exp_cnt = receipt.get("expected_count")
    if receipt.get("status") != "complete" or receipt.get("unresolved") != 0 or exp_cnt not in (6320, 6440) or receipt.get("actual_count") != exp_cnt:
        raise ValueError(f"Incomplete merge receipt at {receipt_path}: {receipt}")

    status = {
        "results_root": str(res_root),
        "expected_count": exp_cnt,
        "output_dir": str(output),
        "figures": "pending",
        "tables": "pending",
        "pdfs": "skipped" if args.skip_pdf else "pending",
        "compiled_pdfs": [],
    }
    try:
        fig_out = output / "figures"
        fig_out.mkdir(parents=True, exist_ok=True)
        has_raw_jsonl = (res_root / "results_ed24_v23_20seeds" / "ed24_runs.jsonl").exists()
        if has_raw_jsonl:
            fig_mod = "paper.generate_or_v3_figures" if exp_cnt == 6440 else "paper.generate_figures"
            _run([sys.executable, "-m", fig_mod, "--results-root", res_root, "--out-dir", fig_out])
            status["figures"] = f"regenerated from server JSONL via {fig_mod}"
        else:
            # Local compact archive mode (raw per-run JSONLs stay on GPU2 per scheduleurm policy)
            checked_in_figs = ROOT / "paper" / "figures"
            for stem in FIG_STEMS:
                for ext in (".pdf", ".png"):
                    src_f = checked_in_figs / (stem + ext)
                    if not src_f.exists():
                        raise FileNotFoundError(f"Missing checked-in figure {src_f}")
                    shutil.copy2(src_f, fig_out / (stem + ext))
            status["figures"] = "copied 4 verified PDF+PNG figures from checked-in paper/figures/"

        # Regenerate all 10 portrait LaTeX tables directly from verified CSV/JSON summaries
        _run([sys.executable, "-m", "paper.generate_result_tables", "--results-root", res_root])
        table_source = res_root / "publication_tables"
        table_output = output / "tables"
        table_output.mkdir(parents=True, exist_ok=True)
        present_tables = TABLES if exp_cnt == 6440 else [t for t in TABLES if t != "main_ablation"]
        for stem in present_tables:
            shutil.copy2(table_source / (stem + ".tex"), table_output / (stem + ".tex"))
        status["tables"] = f"regenerated and staged {len(present_tables)} portrait TeX tables"

        if not args.skip_pdf:
            pdflatex = shutil.which("pdflatex")
            if pdflatex is None:
                raise FileNotFoundError("pdflatex is unavailable; install TeX or pass --skip-pdf")
            env = os.environ.copy()
            env["TEXINPUTS"] = str(output) + os.pathsep + str(ROOT / "paper") + os.pathsep + env.get("TEXINPUTS", "")
            for stem in PAPERS:
                source = ROOT / "paper" / (stem + ".tex")
                if not source.exists():
                    raise FileNotFoundError(source)
                for pass_number in range(3):
                    _run([pdflatex, "-interaction=nonstopmode", "-halt-on-error", "-output-directory", output, source], cwd=output, env=env)
                    log = (output / (stem + ".log")).read_text(encoding="utf-8", errors="replace")
                    rerun = "Rerun to get cross-references right" in log or "Label(s) may have changed" in log
                    undefined = "There were undefined references" in log or "There were undefined citations" in log
                    if pass_number >= 1 and not (rerun or undefined):
                        break
                if rerun or undefined:
                    raise RuntimeError(f"Unresolved references in {stem}; inspect {output / (stem + '.log')}")
                pdf = output / (stem + ".pdf")
                if not pdf.exists() or pdf.stat().st_size == 0:
                    raise RuntimeError(f"Expected PDF was not created: {pdf}")
                status["compiled_pdfs"].append(str(pdf))
            status["pdfs"] = "compiled: 2 PDFs; 0 unresolved references/citations"
        status["build_status"] = "complete"
    except Exception as exc:
        status["build_status"] = "failed"
        status["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        output.mkdir(parents=True, exist_ok=True)
        (output / "rebuild_status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
        print(json.dumps(status, indent=2), flush=True)


if __name__ == "__main__":
    main()
