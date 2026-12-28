# Round 2 audit

**Overall Verdict: FAIL (P0 > 0)**

| Check | Result | Finding |
|---|---|---|
| 1. Simulator definitions and report counts | **PASS** | ED-Staff-24 and Microgrid-BESS-24 match the manuscript’s limits, \(\alpha\), reference corners, and 183/183 CAISO split. The four strata reconcile to 2,899/875; adding 5,120 and 1 gives 8,020. |
| 2. Rational verifier | **PASS** | Exited 0 and reported the requested first-discount, Study 1, moving-geometry, and CHT checks. |
| 3. Generated tables | **PASS** | All eight fragments matched in-memory regeneration byte-for-byte; no absolute paths or `\texttt{}` found. |
| 4. Round 2 math and proof additions | **FAIL** | Theorem 1(i)’s first-discount jump formula is false for the stated class of arbitrary nonnegative charges. The other checked additions—including the truncation bound, moving-geometry example, grafting proof, and algorithm specs—were consistent. |
| 5. LaTeX hygiene | **PASS** | 51/51 bibliography entries cited; no undefined citations or uncited entries. Main and EC references resolve, including `cor:acquisition_bound` and the prefixed `ec:alg:cht_l2`. No checked backticks, anonymization leaks, precursor names, or internal workflow tags found. |
| 6. Protected-directory Git state | **PARTIAL** | `git diff --name-only HEAD` was empty; scoped status for `s_hetmoo_cov` and the frozen review directory was empty. The prompt does not name the 22 protected directories, so I could not verify that part of the requested scope. |

## P0 finding

The theorem says that when \(k\) is the first multiplicity with \(\gamma_k<\lambda\), the jump is \(J_k=(\lambda-\gamma_k)(1-p_*)I\). That requires \(\gamma_1=\cdots=\gamma_{k-1}=\lambda\), which does not follow for the theorem’s arbitrary nonnegative charge sequences.

For example, with \(\lambda=3\), \((\gamma_1,\gamma_2,\gamma_3)=(3,4,2)\), the construction’s jump includes both the singly covered and jointly covered regions:
\[
(1-p_*)\bigl[(3-4)A_1+(4-2)I\bigr],
\]
rather than the stated \((1-p_*)I\). The same unsupported implication appears in the proof’s parenthetical. The broader continuity iff nondecreasing characterization remains supported; this exact jump and associated first-discount claim do not hold as stated. See [Theorem 1(i)](E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_option1_structural_20261228/sections/sec5_remedy_dp.tex:39), [its proof](E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_option1_structural_20261228/ec/ec_a_proofs.tex:164), and the [EC verification description](E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_option1_structural_20261228/ec/ec_b_lean_and_checks.tex:29).

**P1/P2:** No additional findings.

## Exact verification command log

- `python -B -W error s_hetmoo_2026/paper/or_option1_structural_20261228/scripts/verify_first_discount_rational.py` — exit 0.
- `git diff --name-only HEAD` — empty.
- `git status --short -- s_hetmoo_2026/s_hetmoo_cov s_hetmoo_2026/paper/review_revision_30f27f0_20261201` — empty.
- Read-only inline `python -B -c` audits — checked simulator/count reconciliation, regenerated tables in memory, citation and cross-document reference resolution, and TeX hygiene. No files were written.

PowerShell emitted a profile dot-source warning at startup; the Python and Git commands still ran and returned the results above. The repository also reports the new manuscript directory and `workflow/04_revise/` as untracked; I did not read inside the excluded workflow directory.

