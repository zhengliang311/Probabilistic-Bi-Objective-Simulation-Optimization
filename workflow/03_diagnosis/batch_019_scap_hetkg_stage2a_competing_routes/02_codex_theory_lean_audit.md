## 1. Verdict

**FAIL — 2 P0, 2 P1**

The Lean kernel verification passes. The analytical derivations in equations (1)–(25) are mathematically sound under their stated assumptions. Two discrepancies prevent complete code-to-theory alignment.

All five permitted Python source files match `ecc4678` line for line.

## 2. Lean Kernel Verification

| Check | Result |
|---|---|
| Lean version | **4.37.1**, release |
| Direct kernel execution | **PASS**, exit 0 |
| Errors / warnings | 0 / 0 |
| `sorry` / `admit` / custom `axiom` | 0 / 0 / 0 |
| `#print axioms` | 16/16 passed |
| `propext` only | 8 |
| `propext, Quot.sound` | 8 |
| `Classical.choice` / `sorryAx` | 0 / 0 |
| Non-vacuity | All 55 declarations have satisfiable hypotheses |
| `pytest -W error` | **PASS**, exit 0, 1 passed |

The 39 auxiliary lemmas are covered transitively by the 16 printed results. `SCAPTheorems.lean:308–317` proves only the algebraic rearrangement of an assumed subgradient inequality. The analytical proof supplies convexity and optimization. The appendix accurately distinguishes these scopes.

## 3. Itemized Findings

### P0 — Code-to-theory discrepancies

**P0-1. Duplicate designs can enter the planning slate.**

- `mean_proposals.py:281–284`
- `acquisition_report.py:183–187,237–243`
- `THEORY_PROOFS_THEOREMS_1_TO_4.md:343–345,446`

When fewer than 768 distinct global candidates survive, the global and local index slices overlap. For example, 500 global and 100 local candidates produce 700 rows representing only 600 designs.

The comparison excludes identical indices but can consequently select the same physical design twice as two distinct singleton openings. The allocation risk sum can also count that design twice.

**Minimal fix:** Replace `idx[:768]` with `idx[:min(split, 768)]`.

**P0-2. The stated nomination rule differs from the implemented rule.**

- `THEORY_PROOFS_THEOREMS_1_TO_4.md:140,553`
- `variance_event.py:28–33,183–190`

The analytical score is correct. The implementation additionally requires a denominator exceeding \(10^{-12}\), maximizes the score across columns belonging to each axis, retains scores exceeding \(10^{-14}\), and nominates at most four axes.

**Minimal fix:** Specify these numerical selection rules immediately after the analytical ratio.

### P1 — Mathematical scope and notation

**P1-1. The cell-rate argument omits finite-lattice saturation.**

- `THEORY_PROOFS_THEOREMS_1_TO_4.md:241–247`
- `SCAP_Stage0_Review.md:364–370`
- `variance_event.py:69`

The derived optimal cell count grows indefinitely, whereas the lattice is finite and the implemented tree permits at most four leaves.

**Minimal fix:** Identify the rate as a pre-saturation calculation for regular supports with positive Lipschitz constant.

**P1-2. Symbol hygiene is incomplete.**

- `THEORY_PROOFS_THEOREMS_1_TO_4.md:20,23,30,117,137,215,265–275,304–311,331`

Specific collisions include:

- \(p_i\) for exact posterior probability, mixture score and guarded score.
- \(u_1,u_2\) for block means and instances of the truncation sequence \(u_k\).
- \(a_i\) for precision-weighted residuals and \(a_1,a_2\) for standard deviations.

**Minimal fix:** Separate the three probability quantities and rename the local block means and standard deviations.

### P2 — Citation precision

`THEORY_PROOFS_THEOREMS_1_TO_4.md:548,555` should additionally cite `mean_proposals.py:130–134` for kernel normalization and `variance_event.py:15` for the twelve fixed anchors.

### Confirmed correct

- All requested numerical constants, including \(\beta=.25\), \(c=.75\), \(\kappa_s=16\), the logistic prior, margin clipping and coalescing threshold.
- Gaussian concentration constants, predictive-loss identity, convex relaxation, paired comparison radius, frontier inequality and GD counterexample.
- Theorem 4 explicitly acknowledges the missing infinite-horizon continuation at line 535.
- **Zero references** to `POSLS-KG`, `VEPM` or `Tan-GPR` across the nine permitted files.

### Verification limitations

The appendix at lines 541, 558, 562, 564 and 568–570 cites four excluded files. Their internal implementations and imported defaults remain unverified, including the implicit risk parameter at `acquisition_report.py:167,264` and `runner.py:188`.

No files were edited. No experiments or cluster jobs were executed.