# Stage A0 Plan-Fidelity, Integrity & Veto Dossier — `RPR-HetKG` (`s_hetmoo_v8`, Round 16)

**Date**: 2026-12-28  
**Loop / Batch**: `loop_e1f64c734c` / `Round 16` (`workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build`)  
**Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`  
**Active Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)  
**Charter Basis**: User-ratified **Option A** (*The Value of Replacing a Risky Pareto Recommendation*, `RPR-HetKG` / `s_hetmoo_v8`) from Round-15 verdict [`FH_HetKG_R15_Verdict.md`](../batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Verdict.md) §§4–6 and [`workflow/ROADMAP.md`](../../ROADMAP.md).  
**Origin & Prior-Work Provenance**: [`workflow/ORIGIN_GENESIS.md`](../../ORIGIN_GENESIS.md), [`DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md`](../../../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md); 5 untouched published external baselines in `s_hetmoo_2026/baselines/sota_baselines.py` (`BoTorch-qLogNEHVI` arXiv:2105.08195 / arXiv:2310.20708, `MORBO-c` arXiv:2106.12639, `SAASBO-cMOO` arXiv:2103.00349, `hetGP-cParEGO` arXiv:1611.05902, `SK-MOO-MOCBA` doi:10.1287/opre.1090.0754); frozen parent `SHetKG` in `s_hetmoo_2026/s_hetmoo_v2/`. Zero unpublished Tan precursor citations, comparators, or results.

---

## 1. Executive Summary & Stage A0 Gate Verdict

We built and independently audited the complete isolated `s_hetmoo_v8/` (`RPR-HetKG`) package and executed all four Stage A0 verification gates (`A0.1`, `A0.2`, `A0.3a/b`, `A0.4`) on real Slurm-lease hardware (`slurm_node001..005`) **before launching any Stage A1 performance runs** (`0 / 130` Stage A1 runs launched; `0` blind confirmation `300..319` runs).

**Bottom-Line Stage A0 Disposition: `STAGE A0 HARD VETO TRIGGERED` — HALTED BEFORE STAGE A1.**

| Stage A0 Gate | Prespecified Criterion (`FH_HetKG_R15_Verdict.md` §6) | Verified Result (`P0 = 0` Build) | Status |
| :--- | :--- | :--- | :--- |
| **Code & Math Audit (`tier1`)** | Independent `read-only` Codex `gpt-6.3-astra @ ultra` audit `P0 = 0`, warning-strict `pytest`, `0/20` protected dirs, pure-Python live arms, dev `100..104` only | **`PASS (P0 = 0)`** (`02_codex_audit_signoff.md`); **`111/111 pytest -W error`** (0 warnings); **`0/20`** protected dirs touched; all 5 live arms 100% pure Python/NumPy/SciPy; 6 P0s & 3 P1s caught and cleared | **PASS** |
| **`A0.1` Parent Exact Replay (`B=300`, HPC)** | Identical discrete decisions outside certified ties, `<= 1e-9` matched equation error, `0` unexplained divergence | `ED/MG/RZ` all **`identical = True`**, **`0`** rank inversions, **`0`** rebuilds, `max_opening_score_error <= 3.30e-12`, all inline-EFI & repeat checks verified | **PASS** |
| **`A0.2` Exact DP & Analytic Math** | Exact agreement vs cubic DP & brute-force enumeration (`2,187` archives), `< 1e-9` analytic switch accuracy, `-0.0375` jump limit, zero false prunes | `DP m=600 max_error = 0.0`, `cache m=300 max_error <= 3.00e-13`, positive-SD incumbent rel err `3.17e-13`, forced-deletion limit `-0.03749999999999887`, 0 false prunes | **PASS** |
| **`A0.3a` Generator Coverage (`B=800`, HPC)** | Frozen-state comparison of `v72_640`, `parent_640`, `parent_1600` across 5 fractions × 3 problems | Completed 15/15 frozen states (Table §4.1 below) | **DONE** |
| **`A0.3b` Coupled-Reference Action Regret (`512 -> 1024` Sobol × `16` scrambles, `79/79` Slurm shards)** | Veto if 95% one-sided Fieller LCB on relative lost gain `> 10.0%` of mean positive reference gain in any operational cell | **`ED-Staff-24`: `1.352%` (LCB `1.348%`, `no_veto_detected`)**; **`Het-RZDT2`: `3.984%` (LCB `3.924%`, `exceeds_10pct = False`, `unresolved`)**; **`Microgrid-BESS-24`: `10.198%` (LCB `10.142% > 10.000%`, `contrast_lcb = +1.176e-6`, `stable = True` -> `VETO`!)** | **FAIL (`VETO` on MG)** |
| **`A0.4` End-to-End `B=800` Wall Time (Pure Python)** | Pooled 3-problem `B=800` mean `< 100 s` without shrinking 1,600 proposals or fit cadence; stop at A0 if measured unavoidable work violates `100 s` | Unmodified parent idle Slurm: **`426.42 s`** (`ED 364.96, MG 222.62, RZ 691.68`). Pass-5 idle Slurm `A11`: **`105.46 s`** (`ED 171.29, MG 101.43, RZ 43.65`; Pass-6 unloaded ED `164.68 s`). Final `P0 = 0` build under Slurm contention (`1.71×/1.75×/5.73×` slowed): `306.8 / 211.7 / 302.3 s` (unloaded estimate **`~122 s`**) | **FAIL (`> 100 s` floor)** |

**Why we are escalating to `6.3 Astra Pro` (`or-hetmoo-code-gpt`) before deciding Stop vs. Redesign:**
Forensic decomposition of the **`Microgrid-BESS-24` `A0.3b` veto (`10.142%` LCB)** revealed that it is **NOT** a numerical bug or Monte Carlo artifact — it is a sharp, mathematically explicit **structural discovery**: **`89.9%`** of MG's 5-fraction loss comes from a single state (`frac = 0.25`) where **10 out of 10** top coupled-reference actions are near-duplicate clones (`corr = +0.762` to `+0.997`, separation `0.0004 × 0.0002`) of an already-paid infeasible site (`paid 211`, $p = 0.5414$) that exploit a **Comonotonic Twin-Pair Exclusivity Arbitrage** inside $U(S)$ and $L_2(S)$! We request `6.3 Astra Pro`'s rigorous mathematical and strategic adjudication across concrete stop-loss vs. targeted-resolution paths.

---

## 2. Plan-Fidelity Matrix (`EXACT` / `MODIFIED` / `DROPPED`) & Integrity Verification

### 2.1 Component-by-Component Fidelity vs. Option A Charter (`FH_HetKG_R15_Verdict.md` §§4–6)

| Charter Requirement | Status | Concrete Code / Audit Evidence |
| :--- | :--- | :--- |
| Isolated sibling `s_hetmoo_v8/` with `0/20` protected-dir edits | **EXACT** | 11 new files (`8,009` lines) in `s_hetmoo_2026/s_hetmoo_v8/` & `cluster/rpr_hetkg_v8_dev_20261228/`; `git diff --name-only HEAD -- <20 protected dirs>` is empty (`''`). |
| Frozen backbone: 1,600 proposals, 3 polish origins, 15/25 refit cadence, basis competition, passive trace, separate RNG streams, fixed physical `(1,1)` reference, charged $O(\sqrt{B})$ audits + shrinking safeguard | **EXACT** | `optimizer_v8.py` (`proposals_before_dedup = [1600]`, `distinct_origins = [3]`, `n_audits = 23` at `B=800`, `fallback = False`, `cache_rebuilds = 0`). |
| Theorem 1: 1D crossing compression $g = z_\alpha + e^{\kappa/2}(z - z_\alpha + b)$, exact normalized site LR, 1D conditional Gaussian admission, prequential $G/T$ aggregation, exact reflected Owen-$T$ moments $(\bar Q, \mathbb{E}[Q^2], \lambda, \rho_b)$ | **EXACT** | `surrogate_v8.py` (damped Newton-Raphson `CrossingTailModel.fit`: **`0 / 2,301` nonconverged fits**, max gradient `< 1.0e-9`). On `P0 = 0` `B=800` runs, **`T` strictly beats `G` on 3/3 problems**: MG `294.38 -> 252.23` (**`-42.15 nats`**), RZ `113.24 -> 108.86` (`-4.38 nats`), ED `147.42 -> 145.25` (`-2.17 nats`), with `agg <= min(G,T) + log 2` exact! |
| Theorem 2: Uncapped All-Deletions Robust Pareto DP in $O(m^2 \log m)$ | **EXACT** | `pareto_dp_v8.py` (sparse two-witness deletion-safe pruning + Monotone CHT + range-max updates; `0.0` error vs cubic oracle at `m = 200, 600` and all 2,187 small archives; `P0-1` height-tie bug fixed by comparing raw `y`). |
| Theorem 3: Analytic report-switching index $I_{jb}$ ($b \in \{1,2,4,8\}$), explicit `0.075` jump / `-0.0375` limiting forced-deletion loss, exact `bvnorm`, empty-front log-domain + probit-margin EI + full-support fallback, certified zero-false-prune cascade | **EXACT** | `analytic_switch_v8.py`: 6-tier certified zero-false-prune cascade (`97.7%–98.4%` pruning rate on `P0 = 0` runs, 0 false prunes verified across 208 random 1,600-opening menus + real pools), cancellation-free put-call & Mills-ratio bilinear incumbent decomposition (`3.17e-13` rel err on positive-SD `1e-19` incumbent!). |
| Live optimizer fairness (all 5 arms pure Python/NumPy/SciPy) | **EXACT** | Confirmed by independent `read-only` Codex sign-off (`02_codex_audit_signoff.md`). Exact `gcc -O3` C Monotone-CHT (`_batch_dp_c_v8.py`, max err `2.22e-16` over 2,649 fixtures, `685×` speedup over Python) is imported **ONLY** inside offline `stageA0_verify.py` (`_reference_draws`) and tests. |
| Stage A0.3b coupled-reference high-res integration (`512 -> 1024` × `16` scrambles) | **EXACT** | `79/79` balanced Slurm shards (`t50081–t50159`) completed with `0` failures and merged with strict disjoint-tile & finite checks; **100% bit-for-bit identical** trajectories to final `P0 = 0` build (same `n_unique`, `n_eligible`, `n_exact_evals`, and log-losses on all 3 problems). |
| Stage A0.4 pure-Python `< 100 s` pooled `B=800` gate | **COMPROMISED / VIOLATED** | After 6 passes of exact equivalence-preserving pure-Python acceleration, idle Slurm Pass-5 reached `105.46 s` (`4.04×` faster than parent `426.42 s`, `< 150 s` legacy G4), and final `P0 = 0` build is `~122 s` unloaded (`306.8 / 211.7 / 302.3 s` under Slurm contention). We deliberately refused to cheat by shrinking 1,600 proposals, skipping refits, or moving live arms to C. |
| Stage A1 (130 runs) & blind confirmation (`300..319`) | **HELD / SEALED** | `0 / 130` Stage A1 runs launched (halted honestly on Stage A0 veto); `0` runs on `300..319`; dev-only allowlist `100..104` verified across all 5 entry points. |

### 2.2 Independent `read-only` Codex Forensic Audit Summary (`tier1`)

Three sequential independent `read-only` Codex `gpt-6.3-astra @ ultra` audits (`02_codex_audit.md` -> `02_codex_audit_reaudit.md` -> `02_codex_audit_signoff.md`) caught and forced fixes for **6 genuine mathematical/numerical P0s + 3 P1s** before Stage A1:
- `P0-1` (`pareto_dp_v8.py`): `h = 1 - y` float collapse (`.10 == .30 - .20`) lost valid deletion witness (`0.270` deletion error) -> fixed by comparing raw `y`.
- `P0-2` (`surrogate_v8.py`): `|a| > 8.5` moment shortcut + premature clipping zeroed $\rho_1$ (`0` vs `0.4154`) and reversed empty-front winners -> fixed via reflected smaller-tail variance integral and separated log-score clipping.
- `P0-3` (`analytic_switch_v8.py`): `z < -8.5` zeroing in `K()` and `bvnorm_cdf_exact(-9, 0, 1)` dropped representable `1e-23` nonempty-front gains -> fixed via positive-integral tail + log-domain ordering.
- `P0-4` (`stageA0_verify.py`): per-scramble `max(., 0)` could veto an unidentified zero-mean denominator -> fixed via unbiased first-half `reference_active` indicator and signed held-out denominator.
- `P0-A` (`analytic_switch_v8.py`): paid incumbent `d_j - V + excess` catastrophic cancellation for both `sd = 0` and `sd > 0` (`-3.47e-18` vs `+1.08e-19`) -> fixed via exact put-call parity + Mills-ratio bilinear cell decomposition (`3.17e-13` rel err on `sd = 0.025`, paid repeat wins `6/6`).
- `P0-B` (`analytic_switch_v8.py`): large-batch `_ei` `z < -9` zeroing dropped `1e-25` scalar objective tails -> fixed via batch-invariant Mills-ratio `_ei`.
- `P1-1, P1-2, P1-4`: full-DP `restriction_bound`, `<= 1e-9` inclusive opening/repeat/inline-EFI replay checks, and degenerate empty-front full-support exploration fallback all verified fixed (`P1-3` deferred intentionally to preserve frozen `s_hetmoo_v2` parity).
- **Final Sign-Off (`02_codex_audit_signoff.md`)**: **`PASS (P0 = 0)`**, **`111/111 pytest -W error` (0 warnings, exit 0)**.

### 2.3 Source Inventory (`s_hetmoo_v8/` + `cluster/rpr_hetkg_v8_dev_20261228/`, 11 files, 8,009 lines)

| File | Lines | SHA-256 (prefix) |
| :--- | ---: | :--- |
| `s_hetmoo_2026/s_hetmoo_v8/__init__.py` | 16 | `776cbd790458fa09` |
| `s_hetmoo_2026/s_hetmoo_v8/_batch_dp_c_v8.py` *(offline Stage A0.3b/test only)* | 301 | `1df7f6bc078f0fbf` |
| `s_hetmoo_2026/s_hetmoo_v8/analytic_switch_v8.py` | 1,036 | `1b6ff7f99559d6fb` |
| `s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py` | 1,050 | `6fba97b8f35bad95` |
| `s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py` | 472 | `03786a5dc3389bc5` |
| `s_hetmoo_2026/s_hetmoo_v8/runner_v8.py` | 349 | `b0db8e659cc44489` |
| `s_hetmoo_2026/s_hetmoo_v8/stageA0_verify.py` | 614 | `f26439de92e364d2` |
| `s_hetmoo_2026/s_hetmoo_v8/surrogate_v8.py` | 1,493 | `90187779ba4a0f80` |
| `s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` | 2,262 | `e778acc96dc15ddb` |
| `s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/analyze_v8_dev_on_hpc.py` | 265 | `225d85ef73ceb370` |
| `s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/build_v8_stageA1_pilot.py` | 151 | `f2b2fffc7e37d60c` |

---

## 3. Complete Stage A0.3b Coupled-Reference Regret Results & Forensic Root-Cause Discovery

### 3.1 Summary Table (`512 -> 1024` Sobol Draws × `16` Scrambles, `79/79` Slurm Shards Merged)

| Problem (`B=800, s=100`) | Resolution | Mean Loss | Mean Pos. Gain | Relative Loss | Held-out Mean Loss | Held-out Pos. Gain | Fieller 95% LCB | Contrast LCB (`loss - 0.1*gain`) | Doubling Shift | Stable? | Formal Decision |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :--- |
| **`ED-Staff-24`** | 512 | `1.9338e-4` | `1.4305e-2` | `1.3518%` | `1.9364e-4` | `1.4309e-2` | `1.3453%` | `-1.2388e-3` | — | — | — |
| **`ED-Staff-24`** | **1024** | **`1.9345e-4`** | **`1.4310e-2`** | **`1.3519%`** | **`1.9340e-4`** | **`1.4311e-2`** | **`1.3483%`** | **`-1.2386e-3`** | **`-4.31e-7`** | **`True`** | **`no_veto_detected` (PASS)** |
| **`Microgrid-BESS-24`** | 512 | `8.4475e-5` | `8.2573e-4` | `10.2304%` | `8.4432e-5` | `8.2447e-4` | **`10.1237%`** | `+1.0203e-6` | — | — | — |
| **`Microgrid-BESS-24`** | **1024** | **`8.4373e-5`** | **`8.2730e-4`** | **`10.1985%`** | **`8.4303e-5`** | **`8.2668e-4`** | **`10.1423%`** | **`+1.1760e-6`** | **`-3.49e-7`** | **`True`** | **`veto` (FAIL > 10%)** |
| **`Het-RZDT2`** | 512 | `7.6216e-5` | `1.9589e-3` | `3.8907%` | `7.4724e-5` | `1.9574e-3` | `3.5993%` | `-1.2503e-4` | — | — | — |
| **`Het-RZDT2`** | **1024** | **`7.8082e-5`** | **`1.9599e-3`** | **`3.9839%`** | **`7.8841e-5`** | **`1.9602e-3`** | **`3.9244%`** | **`-1.1902e-4`** | **`+3.84e-6`** | **`False`** | **`unresolved` (`exceeds_10pct=False`)** |

*(Note on `Het-RZDT2`: `exceeds_10pct = False` at both 512 and 1024 draws with LCB `3.92%`, over 6 percentage points below the `10%` veto. `stable = False` occurred solely because the `frac = 0.75` challenger shifted from `site 308 (b=8)` at 512 draws to `site 1400 (b=1)` at 1024 draws with a tiny `3.84e-6` doubling shift.)*

### 3.2 Per-Fraction Action Ranks & Loss Breakdown (`1024` Draws × `16` Scrambles)

| Problem | Frac | Spent | Actions | Elig | Analytic Score | Best Coupled `(site, b, p)` | Chosen `(site, b, p)` | Chosen Rank | Best Coupled Gain | Chosen Coupled Gain | Abs. Loss | Share of Prob. Loss |
| :--- | :---: | ---: | ---: | ---: | ---: | :--- | :--- | :---: | ---: | ---: | ---: | ---: |
| `ED` | `0.00` | 36 | 5,536 | 6 | `6.881e-2` | `(297, 1, 0.994)` | `(297, 1, 0.994)` | **`1 / 5,536` (0.02%)** | `6.816e-2` | `6.816e-2` | `0.0` | `0.0%` |
| `ED` | `0.25` | 227 | 4,719 | 111 | `1.322e-3` | `(435, 1, 0.783)` | `(435, 1, 0.783)` | **`1 / 4,719` (0.02%)** | `1.723e-3` | `1.723e-3` | `0.0` | `0.0%` |
| `ED` | `0.50` | 418 | 7,036 | 272 | `3.189e-4` | `(1561, 1, 1.000)` | `(416, 1, 0.841)` | **`6 / 7,036` (0.09%)** | `2.110e-4` | `8.194e-5` | `1.290e-4` | `13.3%` |
| `ED` | `0.75` | 609 | 3,856 | 407 | `6.280e-4` | `(1583, 1, 0.992)` | `(563, 1, 0.991)` | **`4 / 3,856` (0.10%)** | `1.410e-3` | `6.248e-4` | `7.851e-4` | `81.2%` |
| `ED` | `0.95` | 762 | 4,082 | 467 | `7.827e-5` | `(1814, 1, 1.000)` | `(674, 2, 0.986)` | `322 / 4,082` (7.89%) | `4.171e-5` | `-1.142e-5` | `5.313e-5` | `5.5%` |
| **`MG`** | `0.00` | 36 | 6,436 | 13 | `7.191e-3` | `(1606, 1, 0.970)` | `(1606, 1, 0.970)` | **`1 / 6,436` (0.02%)** | `3.300e-3` | `3.300e-3` | `0.0` | `0.0%` |
| **`MG`** | **`0.25`** | **227** | **5,337** | **25** | **`2.791e-4`** | **`(226, 1, 0.541)`** | **`(1755, 2, 0.525)`** | **`74 / 5,337` (1.39%)** | **`7.465e-4`** | **`3.674e-4`** | **`3.791e-4`** | **`89.9%`** |
| **`MG`** | `0.50` | 418 | 7,884 | 163 | `9.065e-5` | `(1937, 1, 0.949)` | `(1963, 1, 0.986)` | **`11 / 7,884` (0.14%)** | `6.126e-5` | `2.919e-5` | `3.207e-5` | `7.6%` |
| **`MG`** | `0.75` | 609 | 4,184 | 217 | `1.737e-5` | `(709, 1, 0.951)` | `(2080, 1, 0.920)` | `2,051 / 4,184` (49.0%) | `1.146e-5` | `7.902e-7` | `1.067e-5` | `2.5%` |
| **`MG`** | `0.95` | 762 | 4,374 | 251 | `1.730e-5` | `(2127, 1, 0.865)` | `(2127, 1, 0.865)` | **`1 / 4,374` (0.02%)** | `1.715e-5` | `1.715e-5` | `0.0` | `0.0%` |
| `RZ` | `0.00` | 30 | 6,248 | 0 | `9.230e-3` | `(1557, 1, 0.895)` | `(1557, 1, 0.895)` | **`1 / 6,248` (0.02%)** | `9.229e-3` | `9.229e-3` | `0.0` | `0.0%` |
| `RZ` | `0.25` | 222 | 2,596 | 40 | `2.633e-5` | `(648, 2, 2.7e-5)` | `(65, 1, 0.947)` | `1,757 / 2,596` (67.7%) | `2.711e-4` | `3.760e-6` | `2.673e-4` | `68.5%` |
| `RZ` | `0.50` | 415 | 5,564 | 64 | `9.728e-6` | `(264, 8, 0.070)` | `(46, 1, 0.965)` | `5,004 / 5,564` (89.9%) | `2.288e-5` | `-7.920e-9` | `2.288e-5` | `5.9%` |
| `RZ` | `0.75` | 608 | 5,628 | 110 | `3.390e-5` | `(1400, 1, 0.815)` | `(161, 1, 0.812)` | `1,131 / 5,628` (20.1%) | `2.305e-5` | `1.008e-6` | `2.204e-5` | `5.6%` |
| `RZ` | `0.95` | 762 | 5,780 | 117 | `3.764e-5` | `(1429, 8, 0.524)` | `(27, 8, 0.524)` | **`46 / 5,780` (0.80%)** | `2.531e-4` | `1.750e-4` | `7.815e-5` | `20.0%` |

### 3.3 Forensic Decomposition of the `Microgrid-BESS-24` Veto — **Comonotonic Twin-Pair Exclusivity Arbitrage**

Controlled 4-mode ablation on the saved frozen snapshot (`Microgrid-BESS-24_s100_frac1.npz`, `spent=227`, `n=212`, `lower = 0.003536`, 1,024 Sobol draws, scramble 0) decomposes every term cleanly:

| State & Action | Analytic $I_{jb}$ | `single_site_fullDP` (0 spillover) | `only_obj_spill` (obj cov only) | `only_feas_spill` (feas corr only) | `full` (both spillovers) | Max `|corr|` to Paid / Front |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **`MG frac=0.25` Best `site 226 (b=1)`** | `0.00018919` | `0.00019772` | `0.00019626` | **`0.00056106`** | **`0.00074828`** | **`0.9804`** (`paid 211`) / `0.2351` |
| **`MG frac=0.25` Chosen `site 1755 (b=2)`** | **`0.00027908`** | **`0.00028618`** | `0.00028382` | `0.00038161` | `0.00036448` | `0.7026` / `0.2099` |
| `MG frac=0.50` Best `site 1937 (b=1)` | `0.00007792` | `0.00008917` | `0.00006124` | `0.00008917` | `0.00006129` | `0.9702` / `0.9702` |
| `MG frac=0.50` Chosen `site 1963 (b=1)` | `0.00009065` | `0.00009357` | `0.00002915` | `0.00009358` | `0.00002920` | `0.9869` / **`0.9869`** |
| `MG frac=0.75` Best `site 709 (b=1)` | `0.00000584` | `0.00001502` | `0.00001144` | `0.00001503` | `0.00001144` | `0.8577` / `0.8577` |
| `MG frac=0.75` Chosen `site 2080 (b=1)` | `0.00001737` | `0.00001820` | `0.00000063` | `0.00001834` | `0.00000080` | `0.9941` / **`0.9902`** |
| `RZ frac=0.25` Best `site 648 (b=2, p=2.7e-5)` | `0.00000000` | `0.00000000` | `-0.00000007` | **`0.00027151`** | **`0.00027145`** | `0.8731` / `0.6025` |

**Two exact structural mechanisms explain 100% of the coupled-vs-analytic gap:**

1. **Mechanism 1 — Comonotonic Twin-Pair Exclusivity Arbitrage (`MG frac=0.25`, `89.9%` of MG loss)**:
   - Under single-site full DP (`0` spillover), Theorem 3 is `95.5%–97.5%` exact (`0.000189` vs `0.000198`; `0.000279` vs `0.000286`) and `chosen 1755 (b=2)` genuinely beats `site 226 (b=1)` by `+44.7%`.
   - However, **ALL 10 / 10 top coupled actions** on `MG frac=0.25` (`sites 226, 230, 1771, 229, 232, 281, 1775, 222, 1769, 231`, all `b=1`) sit in a `0.005 × 0.005` cluster right on top of already-paid **`site 211`** (`f = [0.9436, 0.8502]`, area `0.00844`, `p = 0.5414`) and **`site 210`** (`f = [0.9466, 0.8515]`, area `0.00793`, `p = 0.5453`), with **`corr(site, 211) = +0.762` to `+0.997`**!
   - Why does `site 226` (`[0.9432, 0.8504]`, `corr = +0.9804` with `paid 211`) triple in value from `0.000198` to `0.000561` (`only_feas_spill`) and `0.000748` (`full`), while repeating `paid 211` itself cannot? Because `paid 211` strictly dominates `paid 210` (`0.9436 < 0.9466` and `0.8502 < 0.8515`, so `{211, 210}` is NOT an antichain), whereas **`{226, 211}` forms a strict antichain separated by `0.0004 × 0.0002`**!
   - Under BOTH the exact paper utility $U(S) = |\bigcup_{F_i=1} R_i| - \frac{1-\beta}{\beta}\sum_{F_i=0}|R_i \setminus \bigcup_{j\neq i} R_j|$ and its sharp two-cover lower bound $L_2(S)$, ANY region covered by **two** designs incurs **ZERO exclusive-area penalty** — even when their feasibility indicators are **100% comonotonic (`corr -> 1`)**! Thus when `Z_2` jointly pushes `226` and `211` across $p' = 0.75$ (occurring on `227/1024` draws; `{226, 211}` jointly enter the optimal front on **`105/227` (`46.3%`)** draws, plus `{226, 210}` on additional draws!), the density on 99% of the `0.00844` rectangle jumps from $(p'-0.75)/0.25 \approx 0.12$ to $\max(p'_{226}, p'_{211}) \ge 0.75$ (**`6×–19×`** higher!), supplying **`67.1%`** (`0.0003766 / 0.0005611`) of `only_feas_spill` gain from `{226, 211}` twin pairs alone!
   - Single-site Theorem 3 freezes `paid 211` at $p = 0.5414 < 0.75$ (ineligible) and therefore cannot price this twin-pair arbitrage.
2. **Mechanism 2 — Common-Mode Objective Correlation Cancellation & Spatial-Sensor Spillover (`MG frac=0.50/0.75`, `RZ frac=0.25/0.50`)**:
   - On `MG frac=0.50` and `0.75`, `chosen 1963` (`corr = 0.9869` to front `373`) and `chosen 2080` (`corr = 0.9902` to front `486`) lose `68%` and `95%` of their apparent single-site switching value under coupled objective updates (`0.0000936 -> 0.0000292`, `0.0000182 -> 0.0000008`), because candidate and incumbent move in lockstep.
   - On `RZ frac=0.25`, literally infeasible `site 648` ($p = 2.66 \times 10^{-5}$, `analytic = 0`) achieves `0.0002715` coupled gain purely as a spatial feasibility sensor for the 28-point front (`corr ≈ 0.55–0.60`).
   - On `ED frac=0.75` (still `1.35%` PASS), `site 1583` (`analytic = 0.000400` vs `single_site_fullDP = 0.001423`) reflects the difference between minimal insertion into $C$ (which retains incomparable `561` with $p = 0.9872$) vs. full-subset DP over $C \cup \{1583\}$ (which drops `561` to preserve $p = 1.000$ on predecessor `501` across the two-cover strip).

---

## 4. Stage A0.3a Generator Coverage & Stage A0.4 Pure-Python Runtime Profiling

### 4.1 Stage A0.3a Frozen-State Coverage (`B=800, s=100`, common analytic switch score)

| Problem | Frac | `v72_640` Raw / Polished | `parent_640` Raw / Polished | `parent_1600` Raw / Polished | Winner (Polished) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `ED-Staff-24` | `0.00` | `0.06398` / **`0.07645`** | `0.04835` / `0.04835` | `0.06881` / `0.06881` | `v72_640` |
| `ED-Staff-24` | `0.25` | `0.00229` / `0.00268` | **`0.00346`** / **`0.00346`** | `0.00307` / `0.00307` | `parent_640` (`parent_1600` > `v72_640`) |
| `ED-Staff-24` | `0.50` | `0.00108` / `0.00157` | `0.00164` / `0.00164` | **`0.00202`** / **`0.00202`** | `parent_1600` |
| `ED-Staff-24` | `0.75` | `0.00079` / `0.00135` | `0.00091` / `0.00091` | `0.00110` / `0.00110` | `v72_640` (`parent_1600` wins raw) |
| `ED-Staff-24` | `0.95` | `0.00034` / **`0.00039`** | `0.00025` / `0.00025` | `0.00032` / `0.00032` | `v72_640` |
| `Microgrid-BESS-24` | `0.00–0.95` | **Wins 5/5** (`7.98e-3, 1.78e-4, 6.09e-5, 3.55e-5, 3.01e-5`) | `7.40e-3, 1.60e-4, 5.65e-5, 3.33e-5, 2.73e-5` | `7.19e-3, 1.61e-4, 5.62e-5, 3.30e-5, 2.77e-5` | `v72_640` (5/5, small margin) |
| `Het-RZDT2` | `0.00` | `0.21415` / **`0.23562`** | `7.29e-18` / `8.11e-16` | `0.00758` / `0.00923` | `v72_640` (25× at init!) |
| `Het-RZDT2` | `0.25–0.95` | `2.31e-5, 5.18e-6, 4.64e-4, 3.46e-4` | `2.58e-5, 4.52e-6, 3.87e-4, 3.46e-4` | `2.58e-5, 4.62e-6, 4.66e-4, 3.46e-4` | Mixed / tied late |

### 4.2 Stage A0.4 Pure-Python `B=800` Runtime Progression (Real Slurm `s=100`, 1-Thread BLAS)

| Build & Cluster Condition | `ED-800` (s) | `MG-800` (s) | `RZ-800` (s) | **Pooled Mean (s)** | `simulation` (s) *(contention probe)* |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Unmodified Parent `SHetKG` (`s_hetmoo_v2`, idle Slurm)** | `364.96` | `222.62` | `691.68` | **`426.42`** | `1.22 / 0.112 / 0.064` |
| `A11` Pass 3 (idle Slurm) | `225.57` | `132.93` | `67.23` | `141.91` | `1.25 / 0.114 / 0.067` |
| `A11` Pass 4 (idle Slurm) | `173.20` | `109.46` | `50.61` | `111.09` | `1.15 / 0.113 / 0.058` |
| **`A11` Pass 5 (cleanest idle Slurm)** | **`171.29`** | **`101.43`** | **`43.65`** | **`105.46`** | **`1.14 / 0.104 / 0.051`** |
| `A11` Pass 6 (ED unloaded / RZ contended) | `164.68` | *(contended)* | `175.25` | — | `1.11 / — / 0.206` |
| **`A11` Final `P0 = 0` (`t50193–t50195`, heavy Slurm contention)** | `306.82` | `211.74` | `302.33` | `273.63` *(~`122 s` unloaded est.)* | `1.89 (1.71×) / 0.182 (1.75×) / 0.295 (5.73×)` |

**Exclusive Breakdown of Idle Slurm Pass-5 `ED-800` (`171.29 s`) & `MG-800` (`101.43 s`):**
- `ED-800`: `kernel_opt 42.92 s (25.1%)`, `candidate_pred 40.60 s (23.7%)`, `acquisition 35.03 s (20.5%)`, `var_fit 17.71 s`, `recondition 11.09 s`, `dp_all_del 8.36 s`, `tail_fit 7.15 s`, `candidate_gen 5.22 s`, `simulation 1.14 s`.
- `MG-800`: `candidate_pred 35.54 s (35.0%)`, `acquisition 22.79 s (22.5%)`, `kernel_opt 17.48 s`, `recondition 6.17 s`, `candidate_gen 5.31 s`, `tail_fit 4.76 s`, `dp_all_del 4.07 s`, `var_fit 3.47 s`.
- Even with `97.6%–99.0%` exact certified 6-tier Poincaré/convex pruning, shared cross-kernel caching, `dsyrk`/`dpotri`, and damped Newton-Raphson (`0` nonconverged fits), the **pure-Python `P0 = 0` build cannot clear the `< 100 s` pooled Stage-A0 bar** without either reducing `kernel_opt` / `candidate_pred` work (which are frozen parent backbone calls) or moving exact linear algebra / special functions to compiled C/Cython (which violates apples-to-apples pure-Python parity against unmodified `SHetKG`). It does comfortably clear legacy `G4 (< 150 s)` and is `~3.5×–4.0×` faster than unmodified parent `SHetKG` (`426.42 s`).

---

## 5. Key Questions for `6.3 Astra Pro` (`or-hetmoo-code-gpt`)

We have honored the Stage A0 gate strictly (`0` Stage A1 runs launched, `0` blind confirmation runs, `0/20` protected dirs touched, `P0 = 0` verified). Please provide your rigorous mathematical and strategic evaluation of the following three questions, together with **at least 2 concrete next-step paths**:

1. **Mathematical & Methodological Diagnosis of the `Microgrid-BESS-24` Twin-Pair Arbitrage (`10.142%` LCB Veto)**:
   - Does the `{226, 211}` twin-pair arbitrage on `MG frac = 0.25` (`89.9%` of MG regret; `corr = +0.9804`, `Δx = 0.0004`, `Δy = 0.0002`) expose a **genuine defect in single-site Theorem 3**, OR does it expose a **deeper structural pathology in the exclusive-area penalty of $U(S)$ and $L_2(S)$** (namely, that reporting two almost-identical comonotonic designs eliminates 99% of the exclusive-area penalty even when $F_1 = F_2$ almost surely)?
   - Notice: if a real-world recommender exploits twin-pair duplication to inflate $U(S)$ and $L_2(S)$ under comonotonic feasibility, should an *Operations Research* paper (a) fix the acquisition to chase twin-pair arbitrage, (b) expose and theorize this exact arbitrage + forced-deletion jump (`-0.0375`) + common-mode correlation collapse as a **fundamental structural result**, or (c) replace the two-cover exclusive-penalty utility (which would break comparability with frozen 17-cell benchmarks)?
2. **Adjudication of the Stage A0 Runtime Floor (`~105–122 s` Pure Python vs. `< 100 s` Bar)**:
   - Given that `kernel_opt + var_fit + candidate_pred` from the frozen 1,600-proposal / 15-25-refit parent backbone already consume **`~101 s` on `ED-800`** alone in pure Python/NumPy/SciPy (even after `dsyrk`/`dpotri` and shared cross-kernel caching), is `< 100 s` pooled `B=800` mathematically/engineeringly feasible in pure Python without altering the parent backbone, or does `A0.4` confirm the `< 100 s` promise is unattainable under pure-Python backbone parity?
3. **Concrete Decision Paths Forward (Please Rank & Specify Exact Falsification Criteria)**:
   - **Path 1 (Strict Stage-A0 Stop-Loss -> High-Impact *OR* Structural/Failure-Boundary + Exact All-Deletions Paper)**: Enforce the pre-registered Stage-A0 veto (`MG 10.14% > 10%` and `A0.4 > 100 s`), freeze `s_hetmoo_v8` at `P0 = 0`, spend `0` further Stage-A1 runs, and pivot cleanly to a mathematically deep *Operations Research* paper built on our verified discoveries (frozen `SHetKG` + Theorem 1 crossing compression + Theorem 2 exact $O(m^2\log m)$ all-deletions DP + Theorem 3 forced-deletion jump `-0.0375` + Comonotonic Twin-Pair Exclusivity Arbitrage + Common-Mode Correlation Collapse + Round-15 bounded-LR / Snell-vs-replanning failure boundaries).
   - **Path 2 (Targeted Algorithmic Upgrade Before Stage A1)**: Is there a clean, theoretically principled pure-Python fix that simultaneously (i) resolves the MG `frac = 0.25` twin-pair / common-mode correlation gap in `A0.3b` (`< 10%` on all 3 cells) AND (ii) brings pure-Python `A0.4` strictly `< 100 s` without cheating on the parent backbone — or is that chasing a moving target after 16 rounds?
   - **Path 3 (Explicitly Disclosed Stage-A1 Empirical Test of Frozen `P0 = 0` `s_hetmoo_v8`)**: Given that `ED-Staff-24` passed `A0.3b` at **`1.35%`** (ranks `1, 1, 6, 4`), `Het-RZDT2` is `3.98%`, MG's `10.14%` is `0.14%` over `10%` due 89.9% to twin-pair exclusivity arbitrage at `frac = 0.25`, and `A11` achieves `3.5×–4.0×` speedup over parent (`~105–122 s` vs `426.4 s`, `< 150 s` legacy G4), is running the 130-run Stage A1 dev panel on `seeds 100..104` (only ~6 minutes on Slurm!) justified under a **written, pre-registered charter amendment**, or should we strictly reject waiving Stage A0?
