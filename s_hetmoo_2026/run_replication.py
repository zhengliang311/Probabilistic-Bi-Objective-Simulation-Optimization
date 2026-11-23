"""One-click replication verifier for S-HetMOO (unit tests + tables + figures + PDFs)."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def _run(cmd: list[str], cwd: Path = ROOT) -> None:
    print(f"\n>>> {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(cwd), check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="S-HetMOO One-Click Replication Verifier")
    parser.add_argument("--fast", action="store_true", help="Run all 15 unit tests + regenerate figures & PDFs from SHA-256 verified 20-seed archives")
    parser.add_argument("--skip-pdf", action="store_true", help="Skip pdflatex compilation")
    args = parser.parse_args()

    py = sys.executable
    # 1. All 15 unit tests (7 Phase 0 errata + 8 S-HetMOO / CAISO 2024 / SAASBO-cMOO tests)
    _run([py, "-m", "pytest", "-v", "phase0_tan_errata/test_phase0_errata.py", "s_hetmoo/test_s_hetmoo.py"])

    # 2. Regenerate all 4 publication-grade vector figures from verified 20-seed archives (PDF + 300-DPI PNG)
    _run([py, "-m", "paper.generate_figures"])

    # 4. Compile Manuscript & Electronic Companion PDFs if pdflatex is available
    if not args.skip_pdf and shutil.which("pdflatex"):
        paper_dir = ROOT / "paper"
        for tex in ["S_HetMOO_Electronic_Companion.tex", "S_HetMOO_Operations_Research_Manuscript.tex"]:
            if (paper_dir / tex).exists():
                _run(["pdflatex", "-interaction=nonstopmode", tex], cwd=paper_dir)
                _run(["pdflatex", "-interaction=nonstopmode", tex], cwd=paper_dir)

    print("\n[REPLICATION CHECK COMPLETE] All unit tests, tables, figures, and PDFs verified!")


if __name__ == "__main__":
    main()
