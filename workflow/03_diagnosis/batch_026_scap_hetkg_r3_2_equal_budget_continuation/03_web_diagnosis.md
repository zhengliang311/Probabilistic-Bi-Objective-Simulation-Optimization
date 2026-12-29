05_plan_fidelity_and_integrity_audit(20261229-214600).md文档part1_fixed_history_report.md文档part2_contq_report.md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 51f29c17c7338f53e5195f217f884769c864f23b | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/51f29c17c7338f53e5195f217f884769c864f23b]

Please review our Round 26 zero-lease falsification of your Round 25 §6 Equal-Budget Common-Continuation recommendation (`https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`, branch `codex/shetmoo-stage3-20261124`, commit `51f29c1`, folder `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/`). Zero Slurm jobs were run, `s_hetmoo_2026/` remains untouched at `042b1ef` (0 bytes diff), and confirmation seeds `300..319` remain 100% sealed.

Summary of what we strictly obeyed and observed (details in the 3 attached reports):
1. **Part 1 Fixed-History Shadow Diagnostic (0 new trajectories, 10 frozen `c64` histories on `ED` & `RZDT2`, `0.0` replay diff, `0.0` max degenerate `|Delta|` across 950 ties)**:
   - Literal 1-pair continuation `Cont1_Exact` (`[b] + greedy(H-2)`) showed ZERO discrimination (`ED` win `28.45%` / `42.55%` on `s102 empty` vs `RZDT2` `27.68%`; `RZDT2` 3-late-zero eligibility gain only `+0.34 pp`, `+0.000 pp` on `s104`) because probability-weighted `Plan.greedy` abandons low-`p` challenger `b` after 1 pair.
   - Full commitment `ContH_FullCommit` (`k = H//2`) displaced `4.66–6.78` fresh openings and crushed `RZDT2` win rate to `6.78%` (`Mean Delta = -18.5e-3`).
   - Half-horizon split `ContQ_HalfHorizon` (`k = max(1, H//4)` pairs + greedy completion for `H - 2k`) gave a `5.89x` separation (`RZDT2` `29.72%`, `32.63%` on 3-late-zero with `+7.87 pp` certification gain vs `ED` `5.05%`, `0.00% >2SE`, `Mean Delta = -5.08e-3`).
2. **Timestamped Single-Candidate Predeclaration (`01_part2_predeclaration.md`) & Part 2 Stop-Screen (`10` runs, `run_part2_contq.py`, `1,100/1,100` core LOC, `7/7` fixed-action `NoCross` PASS, isolated `self.cont = rng.spawn(1)[0]` stream)**:
   - **`ED-Staff-24 B=300`: PASS — `U = +0.191022, 5/5 pos, CVR = 0.040`** (beating `c64` `+0.172490`, `upside64` `+0.142874`, and all 6 frozen baselines `<= +0.1646`; `s102` recovered to `+0.2302`, 7 reported sites, `0` CVR, `136` unique sites).
   - **`Het-RZDT2 B=300`: FAIL (strict unrounded) — `HVr = 0.958538, U = +0.517206, 5/5 dual, Arch = 0.986785, CVR = 0.0318, s104 = 0.991132`** (`+0.1052` jump over `c64`, crushing all 6 frozen baselines `<= +0.4837`, falling `-0.001462` short of `0.960`). We strictly enforced the stop-screen, withheld Part 3 (`45` runs), and refused to retune `k` on dev seeds `100..104`.
3. **Forensic Trace of the `0.00146` Gap**:
   - On `RZDT2 s100–s102`, origin `(0,0,0,0,0)` already received `n = 34 / 44 / 30` replications (remaining at `p = 0.295 / 0.460 / 0.351` under unlucky finite-sample SD `0.119–0.126` vs true `0.1108`), while base `Plan.compare` poured **`124–141` calls into 3 already-eligible/dominated left-island incumbents** (e.g., `s100`: `site 23 n=68 p=0.881`, `site 40 n=43 p=0.863`, `site 36 n=30 p=0.980`; total `197.6` repeat calls vs `79.6` for `R2 SCAP-C` which scored `0.964`!), leaving only `54–60` unique sites and missing right-island `(78..82, 0,0,0,0)`.

Please reply in **English** with a rigorous Simulation-Area AE audit covering:
1. Independent verification / Linux replication of `run_part2_contq.py` (including whether the `1,100`-LOC implementation, isolated `cont` stream, and Part 1/2 diagnostics are completely sound).
2. Root-cause diagnosis of why `c64 + ContQ` concentrates `~198` repeat calls on already-eligible incumbents (`site 23 n=68, site 40 n=43, site 49 n=51`) while starving right-island discovery (`unique = 54–60`).
3. **Two concrete, non-overfitting paths forward** (explicitly avoiding dev-seed retuning of `H//4`):
   - **Path A**: Is there a single clean, **parameter-free** allocation/continuation repair (`<= 1,100` LOC, preserving `ED >= 0.17`, `Microgrid`, `Nonlin`, `Spectral`, `Null`, `D_X > 0`, `D_P > 0`) that fixes BOTH the `k=1` greedy-abandonment bug AND the `198`-repeat over-exploitation on `RZDT2` without tuning a horizon fraction on `seeds 100..104`?
   - **Path B**: Does strictly predeclared `ContQ_HalfHorizon` (zero code edits, zero retuning) merit running the withheld Part 3 (`Microgrid, Nonlin, Spectral, Null, NoCross, NoSplit`) on Linux to assess its full 6-cell + causal-contrast profile against `c64` (and how an *Operations Research* AE should treat `0.9585` vs `0.960` without relaxing integrity)?
4. Explicit Dual-Model Convergence Declaration (`P0/P1/P2`, `new_direction_proposed`, `disagreement_status`, `goal_achieved`, `verdict`).

# Round 26 — Independent Simulation Area AE ruling

**Decision: Preserve the failed stop-screen. Retain ContQ as a scientific comparator. Pursue Path B under a separately registered diagnostic protocol, followed by one parameter-free Path A falsification experiment. Hold Slurm Gate A.**

I independently reproduced all ten ContQ development runs on Linux, reconstructed the Part 1 fixed-history diagnostics, and implemented a **1,100-LOC parameter-free allocation prototype** for retrospective evaluation on all 1,631 recorded ContQ decisions.

The strongest new finding materially changes the diagnosis. The principal RZDT2 deficiency is **allocation of feasibility information among already discovered alternatives**.

## Deliverables

- SCAP_Round26_AE_Review.md — Full mathematical audit, forensic decomposition, architectural specification and convergence declaration.
- SCAP_Round26_Evidence.zip — Reproduction scripts, ten fresh Linux results, complete decision traces, fixed-history diagnostics, Path A prototype, numerical property tests and checksums.
- SCAP_R26_Diagnostics.png — Independent coverage-loss and allocation visualization.

All work used dev seeds 100–104. No Part 3 trajectories, Slurm jobs, confirmation access or repository modifications occurred.

---

## 1. Independent Linux replication

| Verification | Result |
| --- | --- |
| Python / NumPy / SciPy | 3.12.16 / 2.3.5 / 1.17.0 |
| ContQ physical LOC | **1,100/1,100** |
| Manifest SHA-256 | 5bfaf2059928... matched |
| Fixed-action NoCross | **7/7 PASS** |
| Smoke budget conservation | **18/18 PASS** |
| Continuation RNG isolation | PASS |
| Fresh Part 2 trajectories | **10/10 complete** |
| Maximum utility/HVr difference | $1.12\times10^{-16}$ or less |

### Replicated stop-screen

| Metric | ED-Staff-24 | Het-RZDT2 |
| --- | --- | --- |
| Mean utility | +.191022 | +.517206 |
| Reported HV / HVr | .464848 | .958538 |
| Archive HVr | — | .986785 |
| CVR | .040000 | .031765 |
| Positive / dual | 5/5 | 5/5 |
| Verdict | **PASS** | **FAIL** |

The exact RZDT2 result is **0.9585384312230064**. Your decision to withhold Part 3 was correct.

I also verified the six historical external baseline means. ContQ beats all six on both cells. Historical R2 SCAP-C remains slightly ahead of ContQ on both utility means.

### Two qualifications concerning integrity

1. The [pushed commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/51f29c17c7338f53e5195f217f884769c864f23b) introduces the predeclaration and results together. The implementation matches the written declaration, but Git alone cannot establish the claimed execution chronology. Preserve a separate pre-run commit or immutable receipt next round.
2. Part 1 counts positive completion differences even where the challenger and leader share the same first action. Part 2 correctly skips those comparisons. After correcting the switchable denominator, the Linux Q separation remains substantial at **5.64×**.

The Linux Part 1 replay produced 9,288 exact-cost completions and 947 equal-count ties with zero discrepancy. The small difference from your 9,294/950 arises from the previously identified platform-dependent c64 history.

**My Round 25 one-pair recommendation is empirically falsified for the targeted low-probability challengers.** I directly checked all 334 relevant late decisions. After the forced pair, greedy allocated zero additional pairs and zero singles to that design in every case.

---

## 2. The root cause is sharper than the dossier suggests

### 2.1 The supposedly missing right-island designs were already visited

On RZDT2 seed 100, these exact designs were present in the paid archive.

| Design | Calls | Terminal $p$ | Paid slate appearances | Short-KG nominations |
| --- | --- | --- | --- | --- |
| $(79,0,0,0,0)$ | 1 | .1858 | 90 | 1 |
| $(81,0,0,0,0)$ | 5 | .5790 | 124 | 4 |
| $(82,0,0,0,0)$ | 1 | .7159 | 24 | 0 |
| Origin | 34 | .2952 | 155 | 3 |

The origin received 143 upside nominations. The three listed right-axis alternatives received **zero**.

Setting only the retrospective score of the already visited 79-design to one raises seed 100's reported HVr from .939988 to .966532. This is an oracle diagnostic performed after optimization.

### 2.2 Exact coverage-loss decomposition

Let $D,E,S$ denote the paid archive, eligible archive and final report. Evaluate each against true feasibility after optimization.

$$
1-H_S=(1-H_D)+(H_D-H_E)+(H_E-H_S).
$$

| Loss component | Mean HVr loss |
| --- | --- |
| Undiscovered feasible coverage | .013215 |
| Paid coverage excluded by eligibility | **.028076** |
| Eligible coverage lost during final selection | .000171 |
| Total | .041462 |

**Eligibility accounts for 99.40% of the archive-to-report gap.**

Consequently, additional discovery alone is insufficient. The algorithm must recognize which paid alternatives deserve further information.

### 2.3 Where the 197.6 repeat calls originate

I reconstructed every first-action decision on the actual ContQ histories.

| Selector | RZDT2 paid choices | ED paid choices |
| --- | --- | --- |
| Initial greedy leader | 119/763 | 41/868 |
| Short c64 KG leader | **573/763** | 373/868 |
| Executed ContQ action | 594/763 | 402/868 |

The primary allocation inversion occurs inside Plan.compare().

Of 988 RZDT2 repeat calls, **846 were spent without reversing the short-KG leader**. ContQ directly changed repeat expenditure by only 58 calls across the five histories after accounting for displaced actions.

Furthermore, only 407 of those 988 repeat calls began with the selected design already eligible. Just 16 satisfied the contemporaneous fitted-slate dominance test.

The concentration is genuine. Terminal replication counts substantially overstate how often the policy knowingly polished an already eligible, dominated incumbent.

### Mathematical explanation

The current architecture has three interacting deficiencies.

- **Fresh access dilution.** The short price divides the one-time opening benefit by the cost of multiple identical blocks.
- **Asymmetric continuation.** The long-horizon challenger must be paid. Once short KG eliminates a fresh nominee, continuation cannot restore it.
- **Challenger monopolization.** One maximum-upside alternative can occupy the nomination repeatedly while other valuable paid alternatives receive almost no feasibility learning.

Changing $H//4$ cannot resolve all three mechanisms.

---

## 3. Path A — Parameter-free unified allocation

I implemented a research prototype in R26_PathA.py, supplied inside the evidence bundle.

**Generated core:** 1,100 LOC
**Manifest:** 9a64440f4b22...
**Fixed-action NoCross:** 7/7 PASS

### Architecture

Replace the nested short-winner/ContQ competition with a single equal-budget comparison over all existing fresh and paid nominees, including an endogenous-depth upside challenger.

For an unselected paid design define

$$
B_i=V(P,p^{i=1})-V(P,p),
$$

with $A_i$ its coverage rectangle area. Holding other marginals fixed gives the rigorous bound

$$
[B_i-4A_i(1-u)]_+
\le V(P,p^{i=u})-V(P,p)
\le B_i[4u-3]_+.
$$

Use this lower envelope to determine the challenger depth over all affordable integer pair counts.

$$
k_i^\star\in
\arg\max_{1\le k\le\lfloor H/2\rfloor}
\frac{\mathbb E[B_i-4A_i(1-p_{i,k})]_+}{2k}.
$$

The prototype evaluates this expression with deterministic lower quadrature using the existing numerical resolution. It introduces no fitted horizon fraction.

Every nominee then receives a common greedy completion to total cost $H$.

I additionally introduced a supporting-plane control variate for the exact DP. With $\lambda_i$ equal to four times incumbent-owned coverage area, compare

$$
R(P',p')=V(P',p')-\lambda^\top(p'-.75)\ge0.
$$

This removes artificial gains from unchanged affine decision regions under the coherent frozen Gaussian experiment.

### Independent fixed-history results

| Paid first actions | RZDT2 | ED |
| --- | --- | --- |
| Original ContQ | 594/763 | 402/868 |
| Centered short KG alone | 558/763 | 365/868 |
| **Unified Path A** | **337/763** | **435/868** |

The prototype substantially reduces RZDT2 repeat preference while retaining almost exactly the original number of origin-pair choices, 69 versus 68.

However, ED moves in the opposite direction. This is a genuine transfer risk.

The numerical checks covered 400 menus, 1,470 funded completions, 3,840 supporting-plane evaluations and 6,464 endpoint-bound evaluations.

**Path A is a viable falsification candidate. Its achieved utility and matched contrasts remain unknown.** I deliberately conducted no new live policy trajectories and made no claim of six-cell preservation.

---

## 4. Path B — Should the 45 withheld runs be authorized?

**Yes, under a separately registered descriptive study. The original Part 3 remains closed.**

An *Operations Research* AE should distinguish the formal release criterion from scientific information value.

The .001462 shortfall represents only 5.17% of the feasible coverage already omitted from the archive. The five leave-one-seed-out HVr means range from .950390 to .963556. Three exceed .960.

This supports further scientific investigation. It supplies no basis for retroactive passage or statistical equivalence.

### Recommended execution order

1. Permanently record Round 26 as 1/2 FAIL.
2. Register a distinct, zero-lease descriptive profile using the unchanged ContQ manifest.
3. Execute the 45 additional development runs.

| Component | Runs |
| --- | --- |
| Remaining four Full cells | 20 |
| NoCrossSiteVar | 15 |
| Slope-preserving NoSplit | 10 |
| **Total** | **45** |

4. Compare against the same-platform Linux c64 records. Preserve every seed, including zero-split histories.
5. Publish the complete profile regardless of outcome. Its maximum original Gate A score remains 5/6.
6. Subsequently test the single frozen Path A prototype, with ED first and the proposed stricter utility requirement of .17.

This sequence answers whether ContQ preserves the actual scientific contribution before introducing a more substantial allocation change.

No Slurm lease, Gate B advancement, confirmation opening or solver merge is justified yet. The Lean source was verified unchanged, although this review did not rerun the Lean kernel or full pytest suite.

---

## 5. Explicit Dual-Model Convergence Declaration

| Field | Ruling |
| --- | --- |
| **P0** | **0** established blocking implementation, leakage or ledger defects |
| **P1** | **3** — incorrect discovery attribution, asymmetric allocation, prospective protocol separation |
| **P2** | **2** — switchable comparison denominators, telemetry and provenance completeness |
| new_direction_proposed | **yes** |
| disagreement_status | **minor** |
| goal_achieved | **no** |
| verdict | **strategic_fork** |

**Final AE recommendation:** Authorize the separately predeclared Path B descriptive profile first. Preserve the failed Gate A result without exception. Then evaluate the supplied Path A architecture as one independent, untuned falsification candidate.

The research program remains viable. Round 26 has identified the more consequential mathematical problem of allocating feasibility information across competing paid alternatives while preserving the opportunity value of future discovery.

SCAP_Round26_AE_Review.mdSCAP_Round26_Evidence.zipSCAP_R26_Diagnostics.png

ChatGPT 可能会出错。请核查重要信息。
