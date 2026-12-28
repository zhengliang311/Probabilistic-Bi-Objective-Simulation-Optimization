# Round 16 — Independent forensic audit of RPR-HetKG

## Executive verdict

**BLOCKED (P0 = 4)**

I inspected all 11 files in the two requested directories against `ROADMAP.md` and the Round-15 verdict §§4–6. I independently reproduced four mathematical defects, including two that reverse acquisition decisions.

**Pytest passed all 82 tests with zero warnings.** The existing suite does not detect these four defects.

The audit was read-only. No source changes, protected-tree modifications, server submissions or new performance panels were made.

## P0 findings

### P0-1. Sparse DP discards a valid deletion witness

**Location** — `pareto_dp_v8.py:68–95,144,299`

The non-chain sparse graph tests strict objective ordering using `h_i < h_j`, where `h = 1-y`. Floating-point subtraction can collapse two strictly ordered coordinates into identical heights.

**Reproduced counterexample**

```python
f = np.array([[.10, .10],
              [.50, .30 - .20],
              [.08, .09]])
p = np.array([.80, .80, .98])
```

Here `.10 > .30-.20` is true, while their computed heights are identical.

| Quantity | Sparse DP | Cubic oracle |
|---|---:|---:|
| Optimal report | `[2]` | `[2]` |
| \(V\) | 0.770224 | 0.770224 |
| \(d_2\) | **0.162** | **0.432** |
| Deletion witness | `[0]` | `[0,1]` |

The deletion error is **0.270**, directly contaminating the signed switch valuation.

**Minimal fix** — Compare the original `y` coordinates when constructing the strict edge mask at line 95. Retain the height representation for area calculations.

The new Pass-6 `_active_sites` elimination bound itself is mathematically sound. Its feasible deletion floor and the two-witness edge-elimination argument are valid.

### P0-2. Far-tail second-moment shortcuts corrupt \(\rho_b\)

**Location** — `surrogate_v8.py:488–495,535–544,611–616,938–958`

The implementation replaces the second moment with the squared first moment outside \(|a|\le8.5\). The resulting absolute error can be tiny while the normalized signal correlation is materially wrong.

This occurs in the project's existing test fixture at `test_rpr_hetkg_v8.py:1017–1049`, zero-based row 6331.

| Quantity | Value |
|---|---:|
| \(m\) | −39.3540847021 |
| \(v\) | 19.9174163525 |
| \(E[Q]\) | \(3.82579008\times10^{-18}\) |
| Correct \(E[Q^2]\) | \(6.60133307\times10^{-19}\) |
| Implemented \(\rho_1\) | **0** |
| Correct \(\rho_1\) | **0.41538925** |

I also reproduced an empty-front winner reversal using two equal-area openings with \(a=(8.6,9.2)\) and \(v=(9,16)\).

| Signal calculation | Opening 1 log score | Opening 2 log score | Winner |
|---|---:|---:|---|
| Current SECTP | −∞ | −∞ | 1 |
| Current crossing, Gaussian endpoint | −49.8484 | −52.6163 | 1 |
| Correct reflected moments | −1165.3884 | −535.9653 | **2** |

The crossing implementation additionally clips the first moment without consistently correcting the second moment, producing \(\rho_1=1\) in this example.

**Minimal fix** — Evaluate the smaller probability tail and its second moment using reflection when necessary. Preserve that information through expert mixing and variance normalization. Separate predictive log-score clipping from moment calculation.

### P0-3. Nonempty-front acquisition discards representable positive gains

**Location** — `analytic_switch_v8.py:31–43,145–151,410–411,650–656,879–882`

`K()` explicitly returns zero for standardized hinge tails below −8.5. The empty-front branch restores logarithmic ordering, but the nonempty-front switch and scalar branches lose those positive values.

**Reproduced counterexample**

- One paid incumbent at \((.8,.8)\), \(p=.9\), with zero innovation.
- Two openings at \((.2,.2)\), both with \(p=.5\).
- Correlations \(.07,.075\), zero objective SDs and \(b=1\).

| Acquisition | Correct opening 1 | Correct opening 2 | Implemented winner |
|---|---:|---:|---|
| Switch | \(2.8610\times10^{-26}\) | \(2.3879\times10^{-23}\) | Paid repeat |
| Scalar | \(1.9321\times10^{-24}\) | \(9.3897\times10^{-22}\) | Paid repeat |

Both correct winners are opening 2. Both implementations return three zero scores, including with `prune=False`.

Separately, `bvnorm_cdf_exact(-9,0,1)` returns zero, whereas the exact answer is \(1.1285884\times10^{-19}\).

**Minimal fix** — Retain representable tail hinge prices using the existing positive-integral calculation. Preserve logarithmic ordering when ordinary scores underflow. Extend the regression tests to nonempty-front decisions.

### P0-4. Stage A0 regret calculation can veto an unidentified denominator

**Location** — `stageA0_verify.py:279–281,329–350`

The reference calculation applies the positive part to each noisy held-out scramble before averaging. Consequently, zero-mean numerical noise can produce a statistically positive denominator.

I reproduced this through `_reference_report()` and `regret_summary()` using five states and 16 scrambles. The reference gains alternate between \(+10^{-4}\) and \(-10^{-4}\) at coarse resolution and reverse sign at half amplitude at fine resolution. The selected action is consistently \(2\times10^{-5}\) lower.

The fine-resolution output was:

| Returned field | Value |
|---|---:|
| `mean_positive_gain` | 0 |
| `relative_loss` | `None` |
| `heldout_positive_gain` | \(2.5\times10^{-5}\) |
| `positive_gain_lcb` | \(7.0979\times10^{-6}\) |
| `relative_lcb` | 0.466178 |
| `identified` | `True` |
| `decision` | **`veto`** |

This contradicts the explicit nonidentification rule in Round-15 §6, line 340.

**Minimal fix** — Establish identification from signed held-out gain estimates. Apply the positive part at the state-mean level and propagate its uncertainty consistently. Return `unidentified` when the reference denominator cannot be distinguished from zero.

## P1 findings

### P1-1. The logged restriction bound is invalid for full report reoptimization

`optimizer_v8.py:824–833` and `analytic_switch_v8.py:659–685,853–883`.

The logged `restriction_bound` uses upper bounds for the restricted insertion menu. Those bounds can exclude profitable alternative paid reports.

With paid sites \((.25,.25,.95)\), \((.2,.2,.90)\), and three deterministic openings \((.15,.30,1)\), \((.202,.202,1)\), \((.9,.9,1)\), I reproduced:

- Selected restricted gain of **0.186804**.
- Logged restriction width of approximately **\(10^{-12}\)**.
- Full-DP optimal gain of **0.193000**.
- Actual omitted-report loss of **0.006196**.

Maintain a separate full-reoptimization bound using the deletion-plus-expected-area inequality from Round-15 §4, lines 273–280. The existing tighter bounds remain useful for restricted-menu screening.

### P1-2. Parent replay can report identity despite excessive numerical discrepancy

`optimizer_v8.py:137–145,201,225–231`.

The replay records maximum opening-score error but declares divergence only for sufficiently large rank reversals. Repeat acquisition values are timed without corresponding numerical comparisons.

I supplied opening scores `[.10,.20]` and `[.11,.21]`. The replay recorded maximum error 0.01 and no divergence.

Report discrete identity and numerical equivalence separately, including matched repeat scores.

### P1-3. The variance-fit gradient ignores active clipping

`surrogate_v8.py:1287–1302`.

The objective clips `H @ beta`, while its gradient includes contributions from already saturated observations.

I reproduced this on the existing 72-site box-basis regression fixture. Two observations were clipped at the final fit.

| Gradient | Intercept | Slope |
|---|---:|---:|
| Supplied analytical gradient | 0.298972 | 0.320902 |
| Central finite difference | 0.828198 | −0.721687 |

The frozen parent has the same discrepancy at `s_hetmoo_v2/woodbury_reml.py:613–619`. Backbone conservation therefore holds here. Any mathematical correction should be explicitly separated from parent-equivalence verification and confined to the new implementation.

### P1-4. Degenerate empty-front ties lack the specified exploration fallback

`analytic_switch_v8.py:782–802` and `optimizer_v8.py:577–579`.

With one paid site and three openings, identical admission probabilities of .4 and zero correlations, every score and secondary EI equals zero. The implementation deterministically selects paid site 0.

Round-15 §4, line 272 specifies full-support exploration when all margins are degenerate. Implement that final tie rule after exhausting the primary and secondary comparisons.

## P2 notes

- **Precursor exclusion.** No direct unpublished citation, Tan algorithm invocation or precursor experimental data use appears in the audited files. A transitive dependency remains through `optimizer_v8.py:18` → `runner_v2.py:36` → `sota_baselines.py:32`, which imports helpers from `phase0_tan_errata.tan_gpr_kg`. The frozen manifest also includes that module. No live arm executes the Tan comparator.
- **Utility units.** The frozen evaluator correctly retains dimensionless realized \(U_\beta\) for historical comparisons. `optimizer_v8.py:948–956` rescales posterior report bounds to physical units. A separate physical realized-utility field is absent.
- **Island subgroup.** The analyzer checks both seeds 101–104 and the actual historical parent-success subset. The latter is 102–104 at B=300 and 101–104 at B=800.

## Verified checklist summary

| Component | Audit result |
|---|---|
| Protected directories | **PASS.** All 20 exist. `git diff --stat HEAD` is empty, exit 0. Five pre-existing untracked historical source bundles are present. The suite's before/after integrity fixture passed. |
| Seed isolation | **PASS.** All five requested entry-point files enforce development seeds. Independently confirmed rejection of all 40 prohibited seeds. |
| Live optimizer fairness | **PASS.** All five arms use the Python/NumPy/SciPy implementation. The native DP module is referenced only by offline verification and its test. |
| Fixed reference and initialization | **PASS.** Physical reference, six paid anchor pairs and normalized geometry verified. |
| Candidate generation | **PASS.** Direct source comparison and regression tests confirm identical v2 geometry, candidate arrays and RNG states, with 1,600 proposals before deduplication. |
| Search and execution | **PASS.** Three distinct origins, 15/25 cadence, basis competition, passive trace, separate RNG streams and exact calendar accounting. |
| Theorem 1 | Normalized likelihood ratio, posterior correction, Jacobian, prequential ordering and aggregation identity verified. **P0-2 remains.** |
| Theorem 2 | Strip charge, upper DP, safer dominated alternatives and deletion recurrence verified. **P0-1 remains.** |
| Theorem 3 | Signed deletion loss, threshold jump, limiting loss, scalar formulas and Commit execution verified. **P0-3 and P1-1 remain.** |
| Theorem 4 | **PASS.** Charged square-index audits and the inherited shrinking empirical safeguard enforce the stated conditional recovery argument. |
| Stage A0 regret | **BLOCKED by P0-4.** |
| Stage A1 runner | Frozen OOS, synthetic and island evaluators verified. Rational CVR, full and fallback-zeroed utility, post-trajectory rescoring and all nine v8 source files verified. |
| Stage A1 manifest | **PASS.** 120 factorial runs plus 10 Commit runs, 16 shards, correct four Slurm nodes and ED-300/s100/A11 canary. |
| Stage A1 analyzer | **PASS for the specified screen.** A11 alone is eligible. Required unrounded comparisons and missing-receipt rejection are implemented. |

### Screening cascade

I found **no independent false-pruning counterexample within the restricted acquisition menu**, conditional on correct input values.

The prefix variance subtraction, crossing-probability bounds, Markov/binary bounds, Poincaré construction, Gaussian hinge monotonicity and staged convex chords are justified. The separate incumbent, nonincumbent, raw-opening and polish cutoffs are correctly organized.

The current implementation cannot receive an unconditional zero-false-pruning certificate while the identified valuation and deletion defects remain.

### Stage A1 thresholds

I independently recalculated the reference values from the local historical run-level CSV.

| Cell | HV threshold | Utility threshold | Exact CVR threshold |
|---|---:|---:|---:|
| ED-300 | ≥ 0.5278647428288538 | > 0.2089034946524980 | < 17/45 |
| ED-800 | > 0.6176025580623618 | > 0.2583284258436930 | < 19/126 |
| MG-300 | ≥ 0.0056785312643879 | > 0.0021119003580329 | < 11/25 |
| MG-800 | > 0.0171444102190568 | > 0.0114129980844143 | < 1/25 |
| RZ-300 | ≥ 0.98 | > 0.5005242222222224 | = 0 |
| RZ-800 | ≥ 0.99 | > 0.4980438152485033 | = 0 |

The analyzer also correctly enforces the five leave-one-out contrasts against both parent and Commit, operational fallback exclusion, island recovery, A10 mechanism contrasts, pooled 15-run runtime and receipt completeness.

**FixedStage is absent from the 130-run Stage A1 panel.** This matches the enumerated factorial design. The same-build FixedStage comparisons required by Stage A2 G1/G3 remain outstanding.

## Independent verification suite

```text
python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py
```

| Result | Observed |
|---|---:|
| Collected | 82 |
| Passed | **82** |
| Failed | 0 |
| Warnings | 0 |
| Exit code | 0 |
| Elapsed | 146.77 s |

The exhaustive DP regression covered 2,187 archives, 13,122 deletion queries and 75,087 paths. GCC was unavailable locally, so the offline native verifier used its Python fallback.

## Evidence limitations

The existing local Pass-6 B=800 profile logs contain completed ED and RZ seed-100 timings of 164.6833 s and 175.2522 s. The MG profile contains setup only. These two completed timings alone imply a three-cell profile mean exceeding 113.31 s even with hypothetical zero MG runtime.

That evidence does not establish the full 15-run Stage A1 runtime or demonstrate that every measured cost is unavoidable. No complete Stage A1 performance verdict was independently established.

**Final disposition — BLOCKED. Correct the four P0 defects and add their regression fixtures before Stage A1 authorization.**

