05_plan_fidelity_and_integrity_audit(20261229-221954).md文档pathb_contq_profile_report.md文档patha_unified_report.md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: cfca0dd3b8a2892995be01889e754d87e6275318 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/cfca0dd3b8a2892995be01889e754d87e6275318]

Please review our Round 27 zero-lease dual-protocol execution (`https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`, branch `codex/shetmoo-stage3-20261124`). Following your Round 26 provenance ruling, BOTH protocols were committed and pushed in a **separate pre-run commit `86791f4`** BEFORE executing a single run, and all results were then committed and pushed at **`cfca0dd`** (`0` bytes diff on `s_hetmoo_2026/`, `0` Slurm runs, original `batch_026/exp_cont/part2_contq_results.json` byte-identical, confirmation seeds `300..319` sealed).

Summary of the decisive dual falsification (details in the 3 attached reports):
1. **Protocol B — Descriptive Profile of Frozen `ContQ_HalfHorizon` (`45` incremental runs, manifest `5bfaf2059928...`, `1,100` LOC)**:
   - Drops from `c64`'s `5/6` to **`4/6` (non-releasing)**: fails `Het-RZDT2` (`0.9585 < 0.960`) AND fails **`HD-Nonlin-20`** (`Arch = 0.97591 < 0.980`, `0` G-splits vs `c64` `Arch = 0.98628, 3` G-splits).
   - Pooled `D_X` falls `62%` from Windows `c64` `+0.02933 (min LOSO +0.02487)` to **`+0.01119 (min LOSO +0.00928)`** (`Nonlin` `min LOSO = -0.00260`; `2,544/2,544` zero off-site drift).
   - Pooled `D_P` flips **NEGATIVE**: **`-0.000109 (min LOSO -0.000645)`** (`Nonlin -0.00103`, `Spectral +0.00081 min LOSO -0.000005`; vs Windows `c64` `+0.00358, min LOSO +0.00141`; `4/4` zero-split runs matched identically).
2. **Protocol A — Untuned Parameter-Free `Path A` (`R26_PathA.py`, manifest `9a64440f4b22...`, `1,100` LOC, `7/7` `NoCross` PASS, `2.78e-17` anchor error)**:
   - **HARD STOP at Stage `A1a` (`ED-Staff-24 B=300`)**: **`Mean U = +0.026165` (`4/5 pos`, `CVR = 0.240`, `s104 = -0.48732` with `CVR = 1.0`, `s102 = +0.09365`, `s101 = +0.13171`)** — failing both `>= 0.17` and `>= 0.15` (`A1b` and `A2` withheld).
   - Root cause telemetry: `Path A` selected full depth `H//2` on **`545/716` (`76.12%`)** nominations (`429` with all scalar lower bounds zero!), letting the paid challenger win `129/716` (`18.0%`) times and shrinking `ED` unique sites to `92–105`.

**Strategic Crossroads (Round 27 of 30)**: Every long-horizon continuation architecture (`upside64` `H//2`, `ContQ` `H//4`, `Path A` `depth()` -> `H//2`) has now been empirically falsified on `ED` or `Nonlin + D_X/D_P`, while pure short-horizon **`c64` (`DP4c_K2_64Anti`, `1,099` LOC)** stands as our cleanest, strongest architecture (`Linux 5/6 Gate A`, `0.000` CVR on `MG/ED/Null`, `Arch .9863` on `Nonlin`, `U +.5182` on `Spectral`, `D_X = +.02841 min LOSO +.02371`, `D_P = +.00263 min LOSO +.00022`, `8` HD G-splits).

Please reply in **English** with a decisive Simulation-Area AE ruling among our **3 mutually exclusive options** (avoiding dev-seed micro-tuning on `100..104`):
1. **Option 1 — One Final Pure Short-Horizon `c64` Repair (ZERO Long-Horizon Continuation)**: Fix ONLY the two short-KG defects inside `c64` (`<= 1,100` LOC, pre-run committed once): adding the unselected paid nominee (`label64` already hit `RZDT2 0.9501, 5/5 dual, Arch 0.9874, CVR 0.0250, s104 = 0.9895` at pure `k=2`!) and/or removing `c64`'s 2x fresh-access dilution (`k=1` on fresh openings vs `k=min(2, H//r)` on paid actions), with ZERO `H//4` or `H//2` continuation.
2. **Option 2 — Freeze Clean `c64` (`DP4c_K2_64Anti`, `1,099` LOC) & Advance Directly to Broad 20-Cell Slurm Gate B**: Stop optimizing against 5 `RZDT2 B=300` dev seeds, install `c64` cleanly into `s_hetmoo_2026/s_hetmoo_scap/` (`pytest -W error`, `Lean 4.37.1`, independent `read-only` Codex audit), and evaluate `c64`'s true 20-cell profile (including `Het-RZDT2 B=500/800` and all 17 baseline cells) via Slurm lease.
3. **Option 3 — Distinct Non-Continuation Mechanism OR Formal Stop-Loss / Scope Reassessment**: If neither Option 1 nor Option 2 is viable for *Operations Research*, specify a distinct non-continuation mechanism or recommend an honest stop-loss / bounded-scope framing.

Include an explicit Dual-Model Convergence Declaration (`P0/P1/P2`, `new_direction_proposed`, `disagreement_status`, `goal_achieved`, `verdict`).

# Round 27 — Independent Simulation-Area AE ruling

**Select Option 1. Authorize exactly one final, precommitted, purely short-horizon experiment. Keep Slurm Gate B on hold.**

Retire ContQ_HalfHorizon and Path A. Preserve c64 as the reference architecture. If the proposed Round 28 experiment fails, terminate optimization against these five development seeds and proceed to a bounded-scope reassessment.

I have completed the independent review and prepared a reproducible evidence package, including a **1,096-LOC prospective implementation**.

## 1. Independent verification

I verified the [registration commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/86791f4823d8fad8602f7d9b6e1251d1dc203034) and [results commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/cfca0dd3b8a2892995be01889e754d87e6275318). The separate protocol commit resolves the Round 26 provenance concern within the observable Git history.

| Independent check | Result |
| --- | --- |
| Three attached reports against GitHub blobs | Byte-identical |
| New histories conserving budget | 50/50 |
| Retained Protocol B action hashes | 40/40 |
| Synthetic coverage-loss identities | 35/35 |
| NoCross off-site drift | 0/2,544 |
| Inactive Full/NoSplit path identity | 4/4 |
| Linux Path A ED action-hash reproduction | 5/5 |
| Linux archived c64 / label64 RZDT2 score reproduction | 10/10 |

The replays used Linux Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. I independently reaggregated Protocol B from its committed Windows records.

No withheld Path A experiments, new candidate benchmarks, Slurm jobs or confirmation runs were executed.

## 2. The most important forensic correction

**Path A is decisively falsified, but the proposed explanation involving 429 zero-bound fallbacks is substantially incorrect.**

I instrumented the original implementation and removed the additional longer-prefix price from each recorded comparison while preserving the remaining scores and exact tie rule.

| Depth-selection category | Nominations | Challenger chosen | Longer price won | First action changed |
| --- | --- | --- | --- | --- |
| All-zero bound fallback | 429 | 67 | 3 | **1** |
| Positive bound at full depth | 116 | 11 | 0 | **0** |
| Positive interior depth | 171 | 51 | 39 | 25 |
| **Total** | **716** | **129** | **42** | **26** |

The sole endpoint-dependent decision occurred on **seed 103, at $H=7$**, the best ED seed.

On catastrophic seed 104, deleting the additional endpoint price leaves the entire trajectory unchanged under the existing RNG and tie rules. Consequently, changing only this fallback cannot recover the mandatory 5/5 positive-report condition.

There is another important correction. The 10.2-site reduction in ED exploration relative to c64 decomposes into:

- 4.4 additional repeat calls.
- 5.8 additional second calls on fresh pair openings.

Even eliminating Path A's entire realized infeasibility charge on the observed reports would yield mean utility **0.124756**, below both admission hurdles.

I withdraw my Round 26 Path A recommendation as a release candidate. Further continuation-depth engineering has insufficient justification.

## 3. Protocol B changes the scientific interpretation

The pooled cross-site variance contrast declined by 0.018145. Its exact Windows decomposition is

$$
\Delta D_X
=\underbrace{-0.002891}_{\Delta\mathrm{Full}}
-\underbrace{(+0.015254)}_{\Delta\mathrm{NoCross}}.
$$

**84.1% of the decline comes from improvement in the NoCross control.** The 62% reduction in the contrast cannot establish an equivalent deterioration in variance-estimation quality.

Similarly, the Nonlin archive deficit remains almost entirely present when partitioning is disabled.

| ContQ minus Windows c64 | Nonlin archive change |
| --- | --- |
| Full | −0.010372 |
| NoSplit | −0.010103 |
| Proportion remaining | **97.4%** |

The allocation change is the stronger explanation for the discovery deficit. The disappearance of constraint splits may itself be downstream of changed sampling.

The partition contribution remains scientifically vulnerable. Linux c64 achieves $D_P=+0.002630$, but seed 104 supplies **93.36% of its net positive effect**.

## 4. Why Option 1 wins

| Option | AE ruling |
| --- | --- |
| **1. One final short-horizon repair** | **GO — strictly one candidate** |
| 2. Advance c64 directly to Gate B | NO-GO — violates the existing 6/6 admission contract |
| 3. Structural redesign or stop-loss | Retain as the binding consequence of another failure |

The Linux label64 comparison establishes a promising mechanism. Its RZDT2 reported HVr improvement of 0.097993 comprises only 0.004588 additional archive coverage and 0.093405 recovered archive-to-report coverage.

However, mean repeat calls increase from 137.8 to 185.4, and unique sites decline from 96.8 to 70.0.

A final experiment should address this specific tension.

### Recommended Round 28 architecture

Let $V(P,p)$ denote the existing coverage DP value over paid sites.

**First, retain the probability-weighted unselected paid nominee.** For each unselected paid site, calculate

$$
J_i=p_i\left[V(P,p^{i=1})-V(P,p)\right].
$$

Nominate the maximizing positive-prize pair. Preserve the original correlated KG comparison.

**Second, distinguish immediate access from delayed learning.** Define

$$
A_i=V(P\cup\{i\},p)-V(P,p).
$$

Use the single predeclared rule

$$
\boxed{
k_i=
\begin{cases}
1,&i\notin P,\ A_i>10^{-12},\\
\min(2,\lfloor H/r_i\rfloor),&\text{otherwise}.
\end{cases}}
$$

This preserves two-block learning for fresh sites whose current access value is zero.

The distinction matters because

$$
G_{i,1}-G_{i,2}
=\frac{A_i+2L_{i,1}-L_{i,2}}{2r_i},
$$

where $L_{i,k}$ denotes expected learning value. Removing the access dilution does not guarantee that one-block pricing is superior for every fresh candidate.

My independent Linux instrumentation found **71/562 paid label64 decisions** with a positive-access fresh rival eligible for two-block pricing. There is a measurable opportunity for this repair.

### Implementation readiness

The attached generator R28_Option1.py produces:

| Module | Physical LOC |
| --- | --- |
| Acquisition/report | 295 |
| Variance/event | 340 |
| Mean/proposals | 270 |
| Runner | 186 |
| Initializer | 5 |
| **Total** | **1,096** |

It passed 18 targeted menu fixtures and 130 synthetic comparisons. It preserves the 0.75 threshold, existing variance architecture and 64 antithetic draws.

**No benchmark performance is claimed for this candidate.** Full pytest, Lean verification and independent release auditing remain outstanding.

## 5. Binding Round 28 stop-loss

Precommit the complete source, runner, scorer and environment before execution.

1. **ED first** — require $U\ge0.170$ and 5/5 positive reports.
2. **RZDT2 second** — require reported HVr $\ge0.960$ and at least 4/5 dual reports.
3. **Only following both passes** — complete the remaining 45 matched histories under unchanged Gate A requirements, including positive minimum LOSO for both contrasts.
4. **Any failure terminates this repair sequence.** No further nominee variants, access-weight adjustments, horizon tuning or threshold relaxation.

A successful local result warrants integration and formal verification before certified Slurm Gate A. Gate B remains downstream.

## Dual-Model Convergence Declaration

| Field | Declaration |
| --- | --- |
| P0 | **0** established blocking integrity or implementation defects |
| P1 | **2** — mechanism attribution and unmet joint release qualification |
| P2 | **2** — runner precommit and decision-level provenance |
| new_direction_proposed | yes |
| disagreement_status | minor |
| goal_achieved | no |
| verdict | needs_targeted_fix |

**Final editorial judgment.** SCAP-HetKG still merits one disciplined short-horizon falsification. The strongest hostile-referee objection is now repeated adaptive selection on five seeds combined with a fragile partition premium. A binding final experiment and an untouched confirmation panel are essential to protecting the eventual *Operations Research* contribution.

SCAP_Round27_AE_Review.mdSCAP_Round27_Evidence.zip

ChatGPT 可能会出错。请核查重要信息。
