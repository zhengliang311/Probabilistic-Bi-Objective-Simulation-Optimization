## Completed and verified

All three permitted deliverables have been created against commit `ecc4678`.

- [THEORY_PROOFS_THEOREMS_1_TO_4.md](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md>) — Theorems 1–4, Propositions 1–2, assumptions A1–A5, proofs, limitations and source traceability.
- [SCAPTheorems.lean](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap/lean/SCAPTheorems.lean>) — 16 kernel-audited formal results.
- [test_lean_scap.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py>) — pytest verification wrapper.

## Lean theorem audit

**P** denotes `propext`. **Q** denotes `Quot.sound`.

| Pillar | Lean theorem | Axioms |
|---|---|---|
| T1 | `welford_block_sse_identity` | P |
| T1 | `compressed_quadratic_decomposition` | P, Q |
| T1 | `projection_leakage` | P, Q |
| T1 | `orthogonal_projection_zero_leakage` | P, Q |
| T2 | `fresh_block_shrinkage_error_bound` | P, Q |
| T2 | `section10a_site_blend_error_bound` | P |
| T2 | `section10a_mean_blend_error_bound` | P |
| T3 | `margin_lipschitz_sqrt_and_floor` | P |
| T3 | `section11_site_guard_soundness` | P |
| Architecture I | `architecture1_pointwise_density_change_and_binary_identity` | P |
| Architecture I | `convex_subgradient_optimality_gap` | P, Q |
| T4 | `grid_union_sandwich` | P, Q |
| T4 | `theorem4_pathwise_dp_frontier_inequality` | P, Q |
| T4 | `theorem4_utility_shortfall_identity` | P |
| T4 | `theorem4_disjoint_square_igd_bound` | P |
| T4 | `theorem4_gd_counterexample` | P, Q |

## Verification results

| Check | Result |
|---|---|
| Lean 4.37.1 compilation | **PASS — exit 0** |
| Errors / warnings | **0 / 0** |
| `sorry` / `admit` / declared axioms | **0 / 0 / 0** |
| `Classical.choice` dependencies | **0** |
| Kernel axiom audit | **16/16 passed** |
| `pytest -W error` | **1 passed — exit 0** |
| Manuscript equation and link validation | **58 displays, 25 numbered equations, zero broken links** |
| Frozen SCAP tracked-file diff | **Zero changes** |

**Verified five-file core SHA-256**

```text
1f05cde66abfd3381e3132e85f3f85433337871e24a27c244d8c14a827ed0629
```

Exact match.

## Scientific scope

The document explicitly distinguishes three implementation boundaries that affect the mathematical claims.

- The implemented Gram regularization produces a small residual projection term. Both the exact orthogonality identity and the regularized leakage identity are formally proved.
- The allocation certificate applies to the empirical convex objective before continuation comparison.
- Almost-sure recovery requires a well-defined continuation after finite-lattice proposal exhaustion. The current implementation requires four distinct fresh candidates.

Lean verifies the requested finite algebraic and geometric cores. The stochastic concentration, Gaussian conditioning and almost-sure convergence arguments are supplied as mathematical proofs.

**Git qualification.** The repository-wide `git diff --name-only HEAD` already contained `workflow/loop_active.json` and `workflow/loop_state_code.json` before this work began. Both remain untouched by me. Every other tracked file has zero changes. Only the three whitelisted files were created.

No HPC jobs were submitted, restarted or modified.

