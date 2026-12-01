# Rebuild & Verification Guide (`OR-v11` Final Submission Package)

This directory (`s_hetmoo_2026/paper/or_v11_20261201/`) is the self-contained, zero-simulation submission-ready package derived from `b72d1f1` (`or_v10_20261130`) after applying the `review_b72d1f1_20261130` independent review revisions and closing all remaining visual, typographic, companion-script, and metadata alignment items. All prior experimental results (`results_or_v10_20261130/merged/`, 7,160 canonical records / 7,000 distinct evaluated runs) and core algorithm logic remain unchanged (`new_simulations = 0`).

## Contents

- **Main Manuscript**: `S_HetMOO_Operations_Research_Manuscript.tex` (inputs `main_sec1_to_4.tex`, `bibliography_or_v10.tex`, `tables/{lit_position,main_synthetic,main_ablation,main_engineering}.tex`, and `figures/fig1..fig6`) -> `S_HetMOO_Operations_Research_Manuscript.pdf` (**35 pages**: 30 pages incl. Tables 1–4 + 5 pages References; 71/71 citations).
- **Electronic Companion**: `S_HetMOO_Electronic_Companion.tex` (inputs `ec_appendix_a_algorithms.tex`, `ec_appendix_b_proofs.tex`, `ec_appendix_c_specs.tex`, `ec_appendix_c_tables.tex`, `bibliography_ec_or_v10.tex`, and `tables/ec_*.tex`) -> `S_HetMOO_Electronic_Companion.pdf` (**35 pages**: Tables A.1 & C.1–C.21; 16/16 citations).
- **Formal & Symbolic Companion Checks**:
  - `S_HetMOO_Proofs.lean` (Lean 4.36.0; 9 scalar/integer algebraic cores incl. `working_precision_variance_contraction`, zero `sorry`, standard axioms only).
  - `verify_symbolic_proofs.py` -> `SYMBOLIC_PROOF_AUDIT.json` (7 SymPy zero residuals, 25×8×8 random SPD ARD UK matrix checks, $r_0\in\{2..10\}$ cumulant table, 15 binomial KL checks).
- **Automated Manuscript & Notation Audits**:
  - `verify_or_v11_manuscript.py` (13-point semantic, structural, bibliography, zero-cheating Git diff, Lean 4, SymPy, and `pdflatex` log audit).
  - `generate_sfa_audit.py` -> `../../Symbol_Formula_Acronym_Audit_ORv11_20261201.md` (37 notation groups, 76 displayed math blocks, 55/55 first-use acronym scan).
- **Zero-Simulation Recomputation & Comparison Ledger**:
  - `../../cluster/or_v11_20261201/` (`audit_trace_costs.py`, `redraw_figure3.py`, `TRACE_COST_AUDIT.json`, `PILOT_IT2_EXISTING_EVIDENCE.json`, `sensitivity_summary.csv`, `sensitivity_wilcoxon_holm.csv`, `SENSITIVITY_HIGHLIGHTS.json`, `TASK_RECEIPTS.md`, `compare_revisions_b72d1f1_to_or_v11.py`, `COMPARISON_b72d1f1_to_ORv11.json`, `comparison_b72d1f1_to_or_v11.md`).
- **Figure & Table Reproducibility**:
  - `../generate_or_v10_figures.py`, `../generate_or_v10_tables.py`, and `../generate_or_v11_closure_assets.py` (collision-free Fig. 3 redraw & `figures/FIGURE_INPUT_AND_COVERAGE.json` trace metadata sync, reading self-contained inputs from `../../cluster/or_v11_20261201/TRACE_COST_AUDIT.json`).
- **Submission Support**: `Cover_Letter_OR_Draft.md` (transparent disclosure of `Anonymous2023Working` lineage under double-blind review).

## Exact Rebuild Commands

```powershell
# 1. Regenerate collision-free Figure 3 and coverage metadata (zero simulations)
python ..\generate_or_v11_closure_assets.py

# 2. Verify Lean 4 (9/9) and SymPy symbolic/numerical proof audits
lean S_HetMOO_Proofs.lean
python verify_symbolic_proofs.py

# 3. Compile Main and EC (3 alternating passes for xr-hyper cross-references)
for ($i = 1; $i -le 3; $i++) {
  pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
  pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
}

# 4. Run full notation/acronym and 13-point manuscript verification
python generate_sfa_audit.py
python verify_or_v11_manuscript.py
```
