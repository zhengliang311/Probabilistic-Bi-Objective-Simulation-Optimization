05_plan_fidelity_and_integrity_audit(20261229-164612).md文档gate_a_r3_imm_summary.json代码gate_a_r3_hor_summary.json代码

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: f56d77c2bc6631bf03a4029fb82ae50e85035937 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/f56d77c2bc6631bf03a4029fb82ae50e85035937]

Reusing our bound thread `or-hetmoo-code-gpt` for the **SCAP-HetKG Stage-2A-R3 Gate A Dual-Planner Certified Slurm-Lease Falsification Review** (100/100 certified dev runs on seeds 100..104; confirmation seeds 300..319 100% sealed).

**Repository & Pushed Commit**:
- Repo: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
- Pushed HEAD: `f56d77c` (build commit `042b1ef`: `SCAP_R3.patch` verbatim `1,099` LOC `c5efcf8c48ef...` + isolated `SCAP_R3_Horizon.patch` `1,100` LOC `ea6bdfb99f22...`; `127/127` `pytest -W error`, `16/16` Lean 4.37.1, independent read-only Codex audit `P0_COUNT = 0, PASS`).

**Attached**:
1. `05_plan_fidelity_and_integrity_audit.md` — Complete Gate A scorecard for BOTH Immediate (`50/50`, `10/10` shards, `0` errors) and Horizon (`50/50`, `10/10` shards, `0` errors) + exact forensic autopsies & OOS counterfactuals.
2. `gate_a_r3_imm_summary.json` — Certified Immediate Gate A summary.
3. `gate_a_r3_hor_summary.json` — Certified Horizon Gate A summary.

**Headline Results (We obeyed Gate A early-stop & held Gate B)**:
- **Major breakthroughs locked in**:
  - `HD-Spectral-30 B=500`: Horizon `SCAP-C` **PASSED** (`U=+0.5165, Arch .9596, Rep .953, CVR .006, 7 splits, 0 singletons, b=0`, tying `SHetKG +.5168`, beating `NoCross` by **`+0.0419`**); Immediate `U=+0.5137, Arch .9546, CVR .021`, beating `NoCross` by **`+0.0661`**.
  - `Homo-Null-20 B=800`: **BOTH PASSED** — Horizon **`U=+0.5328, Rep .964, Arch .9794, CVR .000, 0 splits, b=0`** (`+0.072` over R2-A!); Immediate `U=+0.5113, CVR .013, 0 splits`.
  - `ED-Staff-24 B=300`: Horizon **PASSED** (`U=+0.1823, HV .561, 5/5 pos`, beating all 6 frozen baselines).
  - **Hostile-Referee `Full - NoCrossSiteVar` Causal Gain ALREADY CRUSHES Gate C (`>= +0.010`)**: Immediate **`+0.02986` (3 het cells, `min LOSO = +0.01927`, 5/5 folds > 0)**; Horizon **`+0.02072` (`min LOSO = +0.00633`, 5/5 folds > 0)**.
  - **Zero infeasible singletons** across all 30 Horizon runs (`0.00/run`), mean wall `39.4s` (Hor) / `51.1s` (Imm), max slate `<= 63`.
- **Two exact surgical defects blocked Gate A (backed by exact terminal autopsies)**:
  1. **Empirical Stress `q` Blow-Up & 82-Nat Laplace-Floor Weight Artifact (`Microgrid-BESS-24 B=800`)**: Because `70%–88%` of calls are `r=2` pairs, discarding pairs leaves `Event.resid` with only `n_resid = 120` noisy singletons (76 unvisited `open` extrapolation jumps `q95 = 3.324`!), driving `q = 3.036 / 2.929` on `s100/s103`. Simultaneously, `tt = (tg + count)/(1+m)` gets an artificial `1/121` smoothing floor vs `tg`'s `1e-12` clip (`-4.8` vs `-27.6` nats on surprise openings), creating an 82-nat artificial loss win (`w_T = 1.0`) that wipes out all 32 `pG >= 0.75` feasible sites (`max pG = 1.000 -> max pQ = 0.073`, `n_rep = 0`). **Verified OOS counterfactual on the exact frozen `s100/s103` archives**: at `q = 2.0–2.2`, `s100` jumps `0.000 -> +0.01450 (HV 0.02168, CVR 0.000)` and `s103` jumps `0.000 -> +0.00549 (HV 0.00821, CVR 0.000)` — giving **5/5 positive HV and 0.000 CVR across ALL 5 seeds**!
  2. **Massive `r = 2` Pair Over-Expenditure (`pairs = 125–224`!) Starving Exploration & Blocking Island 1 (`Het-RZDT2 B=300` & `HD-Nonlin-20 B=500`)**: Standardized linear `SCAP-C` induces large `var.log_cov` (`L`), causing `Plan.greedy` to spend `250–266 / 300` calls as pairs on `Het-RZDT2 B=300` (`n_unique = 79`, `Island 1` with 27 visited feasible sites stalled at `max_p = 0.7480`, `0.002` below `0.75`, dropping `Report HVr` to `0.839 / 0.767` despite `Archive HVr = 0.960 / 0.965`!), `350 / 500` calls as pairs on `HD-Nonlin-500` (`Arch 0.9766` Imm / `0.9627` Hor vs `NoCross Imm` ALREADY hitting **`Arch 0.9859 >= 0.980`** with `59.8` repeat calls!), and `369–422 / 800` repeat calls on `Microgrid-800`.

Please reply in **English** with an AE-level analysis & surgical **R3.1** design (strictly `<= 1,100` core physical LOC, zero cheating/benchmark branching, preserving Theorems 1–4 + 16/16 Lean):
1. Diagnose BOTH defects against the actual code at `042b1ef` (`variance_event.py`, `acquisition_report.py`, `mean_proposals.py`, `runner.py`).
2. Recommend ONE unified planner (`Immediate` vs `Horizon` — or a clean unification) and >=2 concrete surgical options to fix (a) `Event` tail estimation & floor-symmetric prequential scoring without losing `NoCrossSiteVar` isolation, and (b) pair/repeat over-allocation & `Het-RZDT2` / `HD-Nonlin-500` recovery without losing the `+0.0299` causal gain or `HD-Spectral-30` (`+0.5165, CVR 0.006`) breakthrough.
3. Attach the recommended unified diff (`SCAP_R3_1.patch` against `042b1ef`, `<= 1,100` core LOC) + deterministic checks + updated proof obligations so we can verify locally and re-run Gate A -> Gate B -> Stage-2B cleanly!

# SCAP-HetKG R3.1 — Independent AE ruling

**Decision: HOLD Gate B and Stage-2B. Retain Immediate SCAP-C as the single research baseline.**

R3 represents substantial progress, particularly on Spectral and Homo-Null. However, my independent code inspection and local numerical experiments overturn two important parts of the forensic diagnosis.

I implemented and tested **two R3.1 architectures** against the pinned 042b1ef build. Neither currently warrants a full Slurm lease.

## Deliverables

| File | Contents |
| --- | --- |
| SCAP_R3_1_Review.md | Complete AE review, forensic analysis, architecture comparison and restart criteria |
| SCAP_R3_1.patch | Recommended experimental unified diff, **1,099 core LOC** |
| SCAP_R3_1_Checks.py | Deterministic mathematical and implementation checks |
| SCAP_R3_1_Proof_Obligations.md | Theorems 1–4 amendments, derivations and Lean verification obligations |
| SCAP_R3_1_Evidence.zip | Complete package, both patches, test migration, Gate A/B readers, reproduction commands and **95 local development records** |

## 1. Forensic ruling

### Defect A — The 82-nat explanation needs correction

The empirical stress mechanism is genuinely problematic. The proposed numerical-floor explanation does not survive replay.

In variance_event.py, the empirical forecast is

$$
p_T=\frac{p_G+c}{1+m}.
$$

When $c=0$, its value is $p_G/(1+m)$. Both experts receive the same numerical clipping bounds.

I reproduced the original Immediate trajectories and decomposed the exact cumulative log-loss differences.

| Microgrid seed | Total advantage of stress | New sites | Previously paid sites | Gaussian forecast at numerical clip |
| --- | --- | --- | --- | --- |
| 100 | 81.962 | 21.274 | 60.688 | **0.000** |
| 103 | 27.191 | 7.089 | 20.102 | **0.000** |

The deeper statistical defect is **transporting predictive innovation calibration into latent physical feasibility estimation**. A predictive expert can deliver genuinely superior log loss while producing excessively conservative feasibility probabilities.

I also repeated the frozen-archive intervention across **all five** original Immediate Microgrid histories.

| Terminal intervention | Positive HV | Mean $U_{\rm cov}$ | Mean CVR |
| --- | --- | --- | --- |
| Original R3 | 3/5 | .004771 | .4000 |
| Gaussian only | 4/5 | .005343 | .4567 |
| $q=2.0$ | 4/5 | .005714 | .2667 |
| $q=2.2$ | 4/5 | .005788 | .2667 |

Your recoveries on seeds 100 and 103 reproduce exactly. However, both proposed fixed quantiles damage seed 101 and admit an infeasible recommendation on 104.

**The universal quantile intervention fails the existing Microgrid CVR gate.** The favorable 5/5 calculation depends on retaining the original decisions on the other three histories.

### Defect B — Pair expenditure is real, but its causal interpretation is incomplete

The operative comparison in Plan.greedy already accounts for the pair's two-call cost. Plan.gradient supplies the subsequent relaxation-gap calculation.

Moreover, the Immediate Nonlin configuration spends materially less on pairs than the headline diagnosis suggests.

| Cell | Immediate calls spent in pairs | Horizon calls spent in pairs |
| --- | --- | --- |
| Nonlin-500 | **25.04%** | 70.88% |
| Spectral-500 | 52.80% | 87.52% |
| RZDT2-300 | 86.40% | 81.73% |

There are two additional structural problems.

- The Immediate KG comparison cannot replace a funded pair with two singleton purchases under the original implementation.
- The discovery term charges overlapping coverage once, while uncertainty reduction can reward the entire rectangle repeatedly across near-duplicate frontier designs.

On RZDT2 seed 104, I independently reproduced the 79 distinct sites, 27 feasible left-island sites and maximum probability **0.74801975**. Its individual archive HVr is .89130 and reported HVr .49073.

Even perfect terminal selection on the original five Immediate archives would yield only .95948 on average, below the .960 hurdle. Discovery and certification both require attention.

## 2. Two implemented R3.1 architectures

### Option A — Adaptive odds stress and equal-cost KG

**Recommended experimental branch, 1,099 LOC.**

Let $g$ denote the clipped, frozen Gaussian exceedance forecast, $Y$ the event indicator, and $D$ indicate that the site was paid before the block.

Define

$$
I=D\,\mathbf 1\{g\leq\alpha\},
\qquad
\kappa=
\max\left\{1,
\frac{1+\sum IY}{1+\sum Ig}\right\}.
$$

The stress forecast and corresponding critical value are

$$
T_\kappa(g)=\frac{\kappa g}{1+(\kappa-1)g},
$$

$$
q=-\Phi^{-1}
\left(\frac{\alpha}{1+(\kappa-1)(1-\alpha)}\right).
$$

This gives a regularized predictive-loss derivation, identical opening forecasts, bounded individual surprise gains and clean use of eligible pair event bits.

For allocation, a funded pair competes against two singleton purchases at equal total cost under common Gaussian scenarios. The paid slate additionally prioritizes $p_i\Delta HV_i$, supported by the perfect-information lemma in the proof supplement.

### Option B — Fixed odds stress and log-contrast information

**Alternative implementation, 1,093 LOC, included in the evidence archive.**

Use doubled predictive odds on paid sites and the Gaussian log-contrast identity

$$
\operatorname{Var}(\log\chi_1^2)=\frac{\pi^2}{2}
$$

to replace the Fisher planning observation variance of 2 throughout the variance-information updates.

This supplies a mathematically interpretable sensitivity experiment without introducing a pair quota.

Both patches retain the original mean model, variance fitting machinery, split test, direct guard and terminal decision rule.

## 3. Independent numerical falsification

I ran eight original Immediate controls, 50 fixed-alternative cases and 37 adaptive-alternative cases locally. All eight original controls reproduced their published utility, displayed HV and CVR within $10^{-8}$.

These are development experiments, separate from certified Slurm results.

| Metric | R3 Immediate | R3 Horizon | R3.1 Adaptive | R3.1 Fixed |
| --- | --- | --- | --- | --- |
| Microgrid positive HV | 3/5 | 2/5 | 3/5 | 2/5 |
| Microgrid CVR | .400 | .850 | .517 | .700 |
| RZDT2 reported HVr | .8392 | .7668 | .9436 | **.9616** |
| RZDT2 dual islands | 4/5 | 3/5 | **5/5** | **5/5** |
| Nonlin archive HVr | .97665 | .96270 | .97334 | .97125 |
| Spectral archive HVr | .95463 | **.95963** | .95499529 | .94813 |
| Spectral utility | .51369 | **.51654** | .51324 | .48392 |
| Three-cell Full − NoCross | **+.02986** | +.02072 | +.01462 | −.00278 |
| Minimum LOSO | **+.01927** | +.00633 | +.00530 | −.00675 |

Three findings matter particularly.

1. **The RZDT2 recovery is achievable.** The fixed architecture reaches .96161 HVr, zero CVR and 5/5 dual-island coverage while still purchasing 127.8 pairs per run.
2. **Aggressive variance-information discounting sacrifices the scientific contribution.** The fixed alternative reverses the Full–NoCross contrast.
3. **Adaptive odds retain a positive aggregate effect**, but Nonlin's individual Full–NoCross effect becomes negative at −.00795. Spectral misses its archive threshold by approximately $4.71\times10^{-6}$, which remains a literal failure under the frozen rule.

The adaptive experiment covers all 15 heterogeneous matched pairs, all five RZDT2 runs and one probe each on ED and Homo-Null. The latter two cells remain unevaluated at the five-seed level.

## 4. Hostile-referee ruling

The strongest remaining objection is now particularly clear.

> How much of the observed improvement comes from adaptive heteroscedastic partitioning, as opposed to common-scale estimation, smooth variance regression, candidate selection and changed replication decisions?

The original Immediate and Horizon Full–NoCross gains on **Homo-Null** are +.03183 and +.07051, respectively. Both exceed their associated three-cell heterogeneous averages.

Furthermore, Spectral supplies approximately 74% and 67% of the respective net heterogeneous gains.

The present results support continued investigation of cross-site variance information. They do not establish the incremental benefit of adaptive partitioning or complete Gate C.

I would retain the slope-preserving unsplit diagnostic alongside the six planned controls and require a separate partition-specific contrast.

## 5. Verification and next decision

| Check | Status |
| --- | --- |
| Exact pinned build and core comparison | PASS |
| Both patches apply and reverse cleanly | PASS |
| Physical LOC ceiling | PASS |
| Deterministic checks under warnings-as-errors | PASS |
| Selected migrated test executions | 16 passed |
| Lean source unchanged, 16 axiom-report targets | PASS |
| Full pytest suite and Lean 4.37.1 kernel rerun | Pending |
| Gate A numerical promotion | **FAIL** |
| Gate B and Stage-2B | **HOLD** |

The local runtime lacks pytest and Lean. I therefore cannot certify the new build's complete regression suite or kernel checks. The previous build's proof status remains historical evidence.

### My recommendation

Keep  as the primary diagnostic branch. Before another lease, perform two isolated experiments on identical closed histories.

- **Tail transport.** Calculate leave-one-site-out stress multipliers and measure whether a few repeatedly visited sites poison feasibility predictions elsewhere.
- **Coverage allocation.** Replace duplicated rectangular risk weights with elementary-cell ownership weights, frozen before planning, and test invariance under duplicated frontier rectangles.

The review specifies these experiments and the unchanged Gate A/B admission criteria.

**Do not spend the 200-run Gate B budget on either current patch.** The R3 breakthroughs remain scientifically valuable, and the negative R3.1 results identify which seemingly attractive corrections would compromise them.

Confirmation seeds 300–319 remained untouched. No repository push or Slurm launch was performed.

5 个文件

SCAP_R3_1_Review.mdSCAP_R3_1.patchSCAP_R3_1_Checks.pySCAP_R3_1_Proof_Obligations.mdSCAP_R3_1_Evidence.zip

ChatGPT 可能会出错。请核查重要信息。
