## Verdict: **FAIL**

**P0 Count: 7.** The Stage-2 dev pilot should remain unlaunched pending correction.

Audited commit `b476b95` against `workflow/ROADMAP.md`. All **18 supplied tests passed locally**, but independent numerical and integration checks exposed defects outside their coverage. No solver leakage or protected-file modifications were found.

## P0 Findings

### P0-1 — Variance fitting does not optimize the exact joint REML objective

**Location:** `joint_hetgp.py:83–92,115–145,251–262,387`

The compressed REML calculation is correct. However, variance fitting freezes the LOO residuals and predictive variances before updating the entire log-variance field.

The frozen likelihood reproduces the REML score at the initial parameter vector. Subsequent simultaneous updates change the conditional distributions. The exact REML Fisher information also contains off-diagonal terms

\[
I_{ij}=\tfrac12\lambda_i\lambda_jP_{ij}^2,\qquad
\lambda_i=e^{\eta_i}/n_i,
\]

which the diagonal approximation omits.

**Numerical proof.** For eight sites \(x_i=i/7\), \(n_i=3\), \(\bar y_i=\sin(5x_i)\), and \(\mathrm{SSE}_i=2e^{6x_i-5}\), the returned fit has a maximum absolute exact penalized REML gradient of **0.153853**. Decreasing \(\eta_3\) by 0.01 improves the objective by 0.000424.

**Minimal fix:** Recompute the exact REML objective and score during variance updates. Evaluate Laplace curvature at the resulting mode.

### P0-2 — Basis selection omits the variance-field marginal evidence

**Location:** `joint_hetgp.py:172–185,364–365`; `optimizer_v3.py:217–225`

`_refit()` selects the spectral basis using

```python
delta = sum(s.ell_reml - b.ell_reml ...)
return warm["spectral" if delta > 2 else "box"], delta
```

This comparison excludes the latent-field prior penalty and Laplace determinant. It also bypasses spectral competition entirely below dimension eight.

This violates the unified marginal-likelihood selection specified at `ROADMAP.md:42`.

**Minimal fix:** Compare the same joint Laplace marginal evidence across candidate amplitudes and bases.

### P0-3 — Certification demand is artificially truncated

**Location:** `fh_chv_kg.py:171–176`; `test_fh_hetkg.py:199–201`

The implementation returns

```python
min(demand, budget // 4)
```

The roadmap defines \(N_{\rm cert}=\sum_i b_i^*\).

An independently constructed active frontier with eleven designs requiring eight steps each produces demand **88**, truncated to **75** at \(B=300\). Consequently, \(H=76\) is incorrectly classified as slack.

**Minimal fix:** Remove the aggregate budget-quarter cap and correct the corresponding test expectation.

### P0-4 — Exploration ignores the actual remaining horizon

**Location:** `optimizer_v3.py:154–165,198–208,288–296`

The optimizer passes a Boolean `capped` into exploration. It consequently uses either one-step resolution or the full-information limit.

At \(H=1\) with zero certification demand, it still uses the full-information limit.

For two candidates with \((\mathrm{EHVI},q)=(0.04,0),(0.01,0.8)\) and \(\rho_1=0.1\), independent evaluation gives:

| Candidate | Implemented unlimited KG | Required one-step KG |
|---|---:|---:|
| A | 0.020000 | \(6.99\times10^{-15}\) |
| B | 0.007881 | 0.001587 |

**The selected action reverses.**

**Minimal fix:** Pass the actual remaining horizon into exploration and evaluate `projected_rho` with the prescribed finite \(b=\min(b_{\max},H)\).

### P0-5 — Binding certification permits exploration to override replication

**Location:** `optimizer_v3.py:202–208,288–296`

Even when `remaining <= demand`, the final decision still compares replication against exploration.

An independent example with \(H=2\), demand 8, and an admitted boundary point produces:

- Best replication KG of **0.009366**
- Candidate exploration KG of **0.036360**

Line 296 selects exploration, violating the binding allocation rule at `ROADMAP.md:53`.

**Minimal fix:** When certification binds, select the highest active-frontier replication KG directly.

### P0-6 — Uncertified recommendations enter reported utility

**Location:** `optimizer_v3.py:279–287,300–303`; `runner_v3.py:173–177`

When no design is admitted, the optimizer substitutes `q.argmax()` as its recommendation. The runner scores that fallback through the ordinary HV, CVR and utility calculations.

An in-memory runner fixture with `n_admitted=0`, feasibility probability 0.70 and feasible normalized objectives \((0.5,0.5)\) produced **HV = 0.25 and \(U_\beta=0.25\)**. The empty certified set has utility zero.

`test_fh_hetkg.py:305–313` explicitly permits this fallback path.

**Minimal fix:** Preserve the fallback as diagnostic output and score the certified recommendation set, including an empty set.

### P0-7 — The analyzer can certify interrupted shards

**Location:** `runner_v3.py:251–261`; `analyze_dev_on_hpc.py:40–41,82–91,273–277`

The runner publishes its final JSONL result before writing the terminal `.done.json` receipt. The analyzer never checks those receipts.

**Reproduced in memory:** 93 correctly partitioned mock shards containing all 1,130 records and **zero completion receipts** yielded `complete=True` and permitted gate generation.

A shard interrupted after its last result write can therefore pass silently.

**Minimal fix:** Require the expected shard receipts, matching shard boundaries and `completed == total == end-start`, before generating gate results.

## P1 / Minor Notes

- **H2a attribution.** `tail_gp.py:134–150` correctly isolates the H2b residual shift. H2a still depends on continuous observations through draw-specific LODO offsets. It is conditionally binary, rather than strictly determined by aggregate exceedance counts.
- **Utility interpretation.** `fh_chv_kg.py:103–125` implements the fixed-area KG identity correctly. For two overlapping uncertain rectangles, independent enumeration yielded expected realized replication gain 0.0672 versus fixed-area KG 0.0720. Exact joint set-utility optimality remains unestablished.
- **Scale invariance.** `optimizer_v3.py:185` and `fh_chv_kg.py:170` include an absolute \(10^{-6}\) floor. Rescaling below that floor breaks unrestricted scale invariance.
- **Candidate duplication.** `optimizer_v3.py:116–118` can repeat proposals within the refill batch. Only the selected evaluation is charged, so no budget double-counting was identified.
- **Runtime discrepancy.** `build_dev_pilot.py:18` specifies `shetmoo_venv/bin/python`, whereas `ROADMAP.md:29` identifies `paper_b_runtime_20261016/bin/python`. Remote runtime availability was not verified.
- **G3 shrinkage reporting.** `analyze_dev_on_hpc.py:225–232` can report G3 PASS with zero-amplitude selection in 0/5 null-control runs. The shrinkage count is informational only.

## Evidence Summary

| Checklist section | Result | Verification |
|---|---|---|
| 1. Leakage and isolation | **PASS** | No forbidden solver accesses. Zero protected-file changes in `03cf07d..HEAD`. Exactly 1,130 unique dev items, 226 per seed. All 93 panel tasks restricted to the six approved Slurm nodes. Separate canary restricted to `slurm_node001`. |
| 2. Mathematics and numerics | **FAIL** | Compressed REML, ARD gradient, Dubrule LOO, deterministic conditioning, probit convolution, concavity, BMA variance, bivariate CDF, EHVI, reflected KG and projected correlation verified. Exact budget accounting, underflow fallback and six single-configuration ablations verified. P0-1 through P0-6 remain. |
| 3. Runner and analyzer | **FAIL** | All methods share 1,000 OOS scenarios, CRN offsets `880000`/`920000`, normalized utility and exact budget checks. Operational pooling covers 210 ED and 195 microgrid records. Injected missing, duplicate, NaN and explicit failure records correctly blocked completion. P0-6 and P0-7 remain. |

**Audit boundary:** Read-only throughout. No source changes, server dispatch, pilot execution or confirmation-seed evaluation. The supplied test suite completed successfully with exit code 0.

