# Independent Read-Only Forensic Audit — Round 17 (`s_hetmoo_cov` Option 1 Structural OR Package)

You are acting as an **independent read-only forensic auditor (`gpt-6.3-astra @ ultra`, `sandbox=read-only`)**.
Do NOT edit any files. Inspect the actual source code, Lean 4 proof, test suite, git status, and verification JSONs on disk and produce a strict, factual P0/P1/P2 audit report in **English**.

## Scope of Audit
Inspect ALL 7 source files under `s_hetmoo_2026/s_hetmoo_cov/`:
1. `s_hetmoo_2026/s_hetmoo_cov/__init__.py`
2. `s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py`
3. `s_hetmoo_2026/s_hetmoo_cov/_coverage_dp_c.py`
4. `s_hetmoo_2026/s_hetmoo_cov/structural_theorems.py`
5. `s_hetmoo_2026/s_hetmoo_cov/offline_studies.py`
6. `s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py`
7. `s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean`

And inspect the verification outputs under `s_hetmoo_2026/s_hetmoo_cov/verification/`:
- `structural_theorems.json`, `attribution_mg.json`, `fh_dev.json`, `shetkg_prod.json`, `v72_mech.json`, `terminal_selectors.json`, `lean.log`, `pytest.log`.

## Mandatory Checks (Verify Directly from Code & Commands)
1. **Protected Directory & Blind Seed Integrity**:
   - Run `git diff --name-only HEAD` and confirm ZERO of the 21 protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`..`s_hetmoo_v8/`, `cluster/fh_hetkg_dev_20261227/`..`cluster/rpr_hetkg_v8_dev_20261228/`) were modified.
   - Confirm ZERO runs on blind confirmation seeds `300..319` exist anywhere in `s_hetmoo_cov/` or its verification artifacts.
   - Confirm ZERO unpublished Tan precursor citations, algorithms (`POSLS-KG`, `VEPM`, `Tan-GPR`), or data appear in `s_hetmoo_cov/`.
2. **Lean 4 Formal Verification Audit (`StructuralOR.lean`)**:
   - Inspect every definition and theorem in `StructuralOR.lean` (no `sorry`, no `admit`, no `axiom`, no `native_decide`, no vacuous hypotheses).
   - Run `lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean` (locate `lean.exe` if needed via `C:\Users\Liang\.elan\bin\lean.exe`) and confirm exit code 0 and only standard axioms (`propext`, `Quot.sound`, `Classical.choice` at most).
   - Check specifically whether each Lean theorem faithfully proves the claimed mathematical statement (no hidden weakening or mismatched sign/domain):
     - `proposition1_pathwise_identity`
     - `corollary1_redundancy_premium_and_jump`
     - `proposition3_lipschitz_and_martingale_voi`
     - `proposition4_pair_forbidding_and_pivot_decomp` (check the zero-abstention / `Option Int` semantics carefully!).
3. **Exact Algorithm & C-vs-Python Parity Audit (`coverage_dp.py` & `_coverage_dp_c.py`)**:
   - Verify mathematical correctness of `realized_utilities`, `evaluate_sharp_w`, `solve_coverage_all_deletions` (especially the strided `children()` views, boundary cases $m=0, 1, 2$, tied $x$ or $y$ coordinates, negative $f$ coordinates, $q_i = 0$ eligible sites at $p_i = 1-\beta$, and `outside` prefix/suffix max accumulation for deletion values!).
   - Verify mathematical correctness of `evaluate_neutral_l2` and `solve_neutral_l2`.
   - Audit `_coverage_dp_c.py` line-by-line for uninitialized memory reads in `work`/`d`, buffer overflow, floating-point contraction, tie-breaking parity with Python, edge cases ($n=0$, $m=0$, $m=1$, `samples=0`), and temp-file concurrency safety when multiple processes share a node (note: on Linux `cache_dir = Path(tempfile.gettempdir()) / "s_hetmoo_cov"` — check whether concurrent `os.replace` is atomic and safe).
4. **Statistical & Numerical Fidelity Audit (`structural_theorems.py` & `offline_studies.py`)**:
   - Check Fieller 95% one-sided LCB (`_ratio`), exact two-sided Wilcoxon signed-rank test (`_signed_rank`, especially tie handling and zero differences), Holm-Bonferroni correction (`_contrasts` — check whether divisor uses `len(_EXTERNAL) - i` vs `len(family) - i` when fewer than 5 comparators exist!), and split-scramble held-out inference (`_menu_level`, `_regret`) for any leakage or bias.
   - Verify `dual_utility_audit`: confirm zero resimulation of operational cases, exact match (`<= 1e-9`) against stored `u_beta` across `fh_dev` and `v72_mech`, transparent reporting of `missing_reports` (`5,120` synthetic production records lacking `recommended_x`) and `incomplete_cells` (`1` missing `fh_dev` ablation record), and exact HV units distinction.
   - Verify `attribution_mg`: confirm all 16 raw scramble vectors are saved verbatim, `pair_226` vs `cluster_226` logic is exact (`p[:, [210, 211]] = 0.`), and no stale snapshot draws are reused for inference (`_TAG = 99` vs snapshot scrambles).
5. **Run Full Test Suite**:
   - Execute `pytest -p no:cacheprovider -W error -q s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py` (with `PYTHONPATH=s_hetmoo_2026` or `cwd=s_hetmoo_2026`) and report exact pass count and runtime.

## Output Format
Produce a concise, structured report with:
- **Overall Verdict**: `PASS (P0 = 0)` or `FAIL (P0 > 0)`
- **P0 Findings** (mathematical error, memory bug, data/statistical leakage, silent omission, Lean vacuity, or broken parity — cite exact file:line)
- **P1 Findings** (non-critical edge case, numerical robustness, or documentation/reporting precision gap — cite exact file:line)
- **P2 Notes** (minor style/cleanup suggestions)
- **Verification Command Log** (exact commands and exit codes observed).
