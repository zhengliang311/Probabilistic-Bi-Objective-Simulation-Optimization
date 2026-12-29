# Round 25 Plan-Fidelity, Integrity & Zero-Lease Coverage-DP Allocation Dossier (`5/6` Gate A + Dual Causal Breakthroughs)

- **Date**: 2026-12-30
- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Pinned Core Build**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/`, `1,099` core physical LOC, SHA `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`; **0 bytes diff** on `s_hetmoo_2026/` and all 24 protected directories throughout Round 25!)
- **Compute & Seed Integrity**: **0 Slurm lease runs** (all 530 Round-25 runs executed locally in isolated in-memory harnesses under `workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/`); **development seeds `100..104` ONLY**; blind confirmation **`seeds 300..319` 100% SEALED (0 runs)**.

---

## 1. Plan-Fidelity & Anti-Cheating Audit (Round 24 Ruling -> Round 25 Execution)

| Prescribed Direction from `SCAP_R3_2_Review.md` §7–§8 | Status | Exact Evidence |
|---|---|---|
| Hold Slurm Gate A/B/Stage-2B; zero heuristic interpolations or scale multipliers (`#47–#49` retired); retain all 3 split channels | **EXACT** | 0 Slurm jobs; `git diff --stat s_hetmoo_2026/` empty; all 3 split channels `[f1,f2,G]` enabled; exact `0.75` threshold; zero problem branching or tuned caps. |
| Run `SCAP_R3_2_Drift.py` on Windows vs Linux `default.json` (`ED s104`) | **EXACT** | Pinpointed exact first discrete divergence: identical actions through call `109`; at call `110` periodic refresh, constraint axis #4 flipped `18 -> 24` (`axes: [19,22,30,18]` vs `[19,22,30,24]`). |
| Benchmark exact DP access $A_j = V_j(p_j)-V(P)$, revelation $I_j = p_j V_j(1)+(1-p_j)V_j(0)-V_j(p_j)$, and exact correlated DP-KG (`KG_1`, `KG_4`) on all 12 fork states + `F2` commitment rate | **EXACT** | `exp_dp_allocation/exp_dp_report.md` §1: 772 actions priced across 12 exact fork states (`max DP error = 0.0` across 3,392 draws); **`F2` second-single commitment rate = `1/23 (4.35%)`** (`0/11` Nonlin 103, `0/9` RZDT2 102, `1/2` ED 102, `0/1` Microgrid 102). |
| Build & test scale-free, overlap-free DP-anchored allocation designs (`<= 1,100` core LOC, `NoCrossSiteVar`-clean, exact convex gap) | **EXACT** | `exp_dp_allocation/` (150 runs) + `exp_dp_r2_refinement/` (`exp_dp_r2_results.json` 270 runs + `dp4c_64anti_results.json` 55 runs + `dp4j_splitnom_results.json` 55 runs = 530 total Round-25 runs). Fixed-action `NoCrossSiteVar` invariance PASS (`0` off-site variance drift across all controls). |

---

## 2. Core Algorithmic Breakthrough: Scale-Free Overlap-Free Cellwise Revelation + Vectorized Direct Exact DP-KG (`<= 1,099` Core LOC)

Following `SCAP_R3_2_Review.md` §8, we replaced heuristic full-rectangle / first-order ownership weights (`1.0` vs `1.5958` scale) with two exact coverage-DP primitives:

1. **Exact Overlap-Free Cellwise Revelation Weighting (`revelation()`, ZERO arbitrary scale constant, ZERO dead zone below `0.75`)**:
   - Let $S^* \subseteq P$ be the exact strict-antichain DP report with value $V(P)$. On each 2D elementary grid cell $C$ (area $a_C$), let $v_C^* = \max_{i\in S^*: C\subset R_i}(4p_i-3)_+$ ($\sum_C a_C v_C^* = V(P)$ to `1.11e-16`) and $v_C^{(-i)} = \max_{k\in S^*\setminus\{i\}: C\subset R_k}(4p_k-3)_+$.
   - Every slate site $i$ covering cell $C$ receives cellwise revelation density $r_{iC} = \max(0, p_i + (1-p_i)v_C^{(-i)} - v_C^*) \ge 0$ (strictly positive at $p = 0.748$: $r = 0.748$; vanishing behind $p = 0.99$: $r = 0.03$).
   - Assigning each cell once to its highest-$r_{iC}$ covering site(s) (equal tie split after design deduplication; max copy error `3.33e-16`) yields frozen convex weights $w_i = \tilde{I}_i / s_i$ (`min conv_gap = -6.51e-19` across `54,497` live plans).
   - **12-State Oracle Validation**: `DP1_union` (`revelation` over all slate + union discovery) achieved **`KG_1` mean regret = `0.002364`** — **2.4x–2.8x lower** than `O1_exact` (`0.00577`), `O2_exact` (`0.00603`), and `O2` (`0.00666`)!
2. **Vectorized Exact Value-Only Strict-Antichain DP (`inside(f, draws)`) + Every-Step 5-Action Direct Per-Call DP-KG**:
   - Evaluating `inside(f[opened], p[:, opened])` vectorized over all `32`–`64` common antithetic draws (`±Z`) matches `solve_coverage_all_deletions` to **`0.0` exact error** across 3,392 draws while running full trajectories in **`32–34s` mean wall time** (faster than Base `42s`!).
   - At every optional step (`interval = 1`), `Plan.greedy(H)` nominates `<= 5` distinct actions (`plan[0]` + best unpaid singleton, unpaid pair, paid singleton, paid pair), and `compare()` selects the action maximizing **exact per-call `k`-block correlated DP-KG** $\frac{1}{k\cdot r(h)}(\mathbb{E}[W^*(P\cup\{h\}, p'([h]^k))] - V(P))$ (falling back to `plan[0]` only when `max < 1e-12`).
   - **Key S-Curve Barrier Discovery**: Under `k = 1` (`DP4` / `DP4b`), `ED-Staff-24` hit `92–126 / ~880` all-zero fallbacks (`p < 0.75` cannot cross in 1 call). Using uniform **2-block lookahead (`k = min(2, max(1, H // r))`)** dropped `ED` fallbacks from `92 -> 7` (0.75%!) and immediately vaulted Gate A from **`4/6` -> `5/6`** across THREE clean variants!

---

## 3. Complete Round-25 Gate A & Dual Causal Scorecard (`seeds 100..104`, Zero Rounding)

| Candidate (`Core LOC`) | `Microgrid-800` (`U>0, >=4/5, CVR<=.25`) | `RZDT2-300` (`HVr>=.960, dual>=4`) | `Nonlin-500` (`Arch>=.980, CVR<=.10`) | `Spectral-500` (`Arch>=.955, CVR<=.10`) | `Null-800` (`CVR<=.10, 0 spl`) | `ED-300` (`U>=.15, 5/5`) | Gate A | 3-Cell `Full-NoCross` (`min LOSO`) | 2-Cell `Full-NoSplit` (`min LOSO`) | HD `G`-Splits |
|---|---|---|---|---|---|---|---|---|---|---|
| **CombinedAdaptive** (R24 ref) | F `4/5` (`+.0057, .30`) | **P** `.9727` (`5/5`) | F `.9764` (`.019`) | **P** `.9683` (`+.520`) | **P** (`.008, 0`) | **P** `5/5` (`+.198`) | `4/6` | `+.0189` (`+.0109`) | `-.0047` (`-.0092`) | `5` |
| **DP4** (`1099`, Paid nom, `k=1`, `32` raw) | **P** **`5/5` (`+.0101, .20`)** | **P** `.9614` (`5/5`) | F `.97910` (`.022`) | **P** `.9668` (`+.520, .002`) | **P** (`.000, 0`) | F `4/5` (`+.048`) | `4/6` | **`+.0302`** (`+.0249`) | `+.0006` (`+.0002`) | `4` |
| **DP4c_Union_K2** (`1099`, All nom, `k=2`, `32` anti) | **P** `4/5` (`+.0079, .20`) | **P** **`.9692` (`5/5, .000`)** | F **`.97958`** (`.089`) | **P** `.9672` (`+.520, .020`) | **P** (`+.529, .000, 0`) | **P** **`5/5` (`+.188, .033`)** | **`5/6`** | `+.0119` (`+.0091`) | `+.0012` (`-.0002`) | `3` |
| **DP4c_K2_64Anti** (`1099`, All nom, `k=min(2,H//r)`, `64` anti) | **P** **`5/5` (`+.0111, .000`!!)** | F `.8533` (`4/5`, `Arch .983`) | **P** **`.98628` (`+.595, .046`)** | **P** `.9677` (`+.519, .003`) | **P** (**`+.532, .000, 0`**) | **P** **`5/5` (`+.172, .000`!!)** | **`5/6`** | **`+.0293`** (`+.0249`) | **`+.0036`** (`+.0014`) | **`8`** (`7/10` runs!) |
| **DP4j_SplitNom_64Anti** (`1102*`, Split nom, `64` anti) | **P** `4/5` (`+.0085, .20`) | F `.8497` (`4/5`, `Arch .985`) | **P** **`.98285` (`+.609, .025`)** | **P** `.9694` (`+.521, .044`) | **P** (`+.527, .011, 0`) | **P** **`5/5` (`+.204, .000`!!)** | **`5/6`** | **`+.0247`** (`+.0128`) | **`+.0132`** (`+.0022`) | **`6`** |
| **DP4g_Hull124_Union** (`1099`, `max k in {1,2,4}`) | F `3/5` (`-.0009, .50`) | F `.8774` (`5/5`) | **P** `.98238` (`.019`) | **P** `.9675` (`+.520`) | **P** (`.000, 0`) | **P** `5/5` (`+.206`) | `4/6` | `+.0091` (`+.0039`) | `-.0001` (`-.0003`) | `4` |

*(Stage-1 only arms also in `exp_dp_r2_results.json`: `DP4a_Anti` [2/4: MG 5/5 CVR=0, NL .9822], `DP4b_UnionNom` [1/4: NL **.99003**, U +.6098], `DP4d_Paid_K2` [1/4: NL .9836], `DP4e_Union_K4` [1/4: RZ .9673 5/5 CVR=0, NL .97988], `DP1_Union_Only` [1/4: MG 5/5 CVR=0], `DP4f_Hull12_Union` [2/4: MG 4/5 .20, NL .9832], `DP4h_Hull12_Paid` [2/4: MG 4/5 .24, NL .9808, ED 5/5 +.124], `DP4i_Union_K2_Top2` [1/4: RZ .9610 5/5]. `*` `DP4j` trims trivially to `<= 1,098` LOC.)*

### Headline Scientific Milestone Locked In by `DP4c_K2_64Anti` & `DP4j_SplitNom_64Anti`
For the **FIRST TIME IN THIS PROJECT**, a single zero-cheating, scale-free policy (`DP4c_K2_64Anti`, `1,099` LOC, `33s` mean wall time) simultaneously achieves:
- **0.0000 CVR across ALL 15 seeds of `Microgrid-800` (`5/5`), `ED-300` (`5/5`), AND `Homo-Null-800` (`5/5`, `0` false splits)**!
- **Exceeds the `0.985` Nonlin stretch target (`Arch = 0.98628`)** AND beats `SHetKG` (`+0.5168`) & `Horizon` (`+0.5165`) on `Spectral` (`+0.5190, CVR = 0.0029`)!
- **Simultaneously clears BOTH Gate C hostile-referee causal hurdles**:
  - 3-cell `Full - NoCross = +0.02933` (`min LOSO = +0.02487`, positive `min LOSO` on ALL 3 cells: `MG +.0146, NL +.0213, SP +.0521`)!
  - 2-cell `Full - NoSplit = +0.00358` (`min LOSO = +0.00141`, **`8` constraint splits across `7/10` HD histories**, rising to **`+0.01321` (`min LOSO = +0.00223`)** on `DP4j_SplitNom_64Anti`!)!

---

## 4. Exact Root Cause of the ONE Remaining Gap (`Het-RZDT2` 1-Seed Certification Cliff)

Look at why `DP4c_K2_64Anti` and `DP4j_SplitNom_64Anti` BOTH achieved **`Arch HVr = 0.9828–0.9846`** on `Het-RZDT2 B=300` yet dropped **1/5 seeds** (`s104` on `DP4c_K2_64Anti`: `Rep = 0.5873`; `s101` on `DP4j_SplitNom_64Anti`: `Rep = 0.5759`), whereas `DP4c_Union_K2` (`32` draws) passed `5/5` (`Rep = 0.9692, CVR = 0.000`):

- **Direct Terminal Autopsy on `DP4c_K2_64Anti` `RZDT2 s104` (`Arch = 0.9926 -> Rep = 0.5873`)**:
  - `splits = [0, 0, 0]`, `n_uniq = 144`.
  - On Island 1 (low-variance left island, `x_1 < 0.5`), 15 truly feasible sites are ALREADY in the archive — including `id = 35` with **`n = 19, E = 0`** (0 violations in 19 calls!) yet **`p = 0.24025`**!
  - Why is `p = 0.24` after `0/19` violations? Because without a constraint split, the global linear variance model extrapolates the right island's `16x` higher variance onto Island 1, and `16/(19+16) = 46%` shrinkage keeps `v_hat` huge!
  - At `p = 0.24..0.33`, even **`k = 2` blocks** on Island 1 yields **`KG_2(left) = 0.000`** (cannot cross `0.75` in 2 blocks while variance is unsplit!), whereas polishing the already-feasible right island gives `KG_2(right) = 0.002 > 0`! Thus **every-step (`interval = 1`) myopic `KG_2`** chooses right-island polishing over and over, starving Island 1 of the fresh pairs needed to trigger the constraint split (`s100/s102` also hit `splits = [0,0,0]` with `id = 47` at `n = 11, p = 0.824` left uncertified behind `id = 44` at `n = 59, p = 0.976`!).
  - Notably, on `DP4j_SplitNom_64Anti`, `s104` DID trigger `G = 1` and jumped to `Rep = 0.9610`, proving that once the constraint split fires, `RZDT2` immediately certifies to `0.96+`!

---

## 5. Focused Questions for `6.3 Astra Pro` (Max) — Finalizing `SCAP_R3_2.patch`

1. **Unifying the Last `5/6 -> 6/6` Step Cleanly (No Cheating, `<= 1,100` Core LOC)**:
   - Compare **`DP4c_Union_K2`** (`5/6`: `RZDT2 0.9692 5/5 CVR=0`, misses `Nonlin` by `0.00042`) vs **`DP4c_K2_64Anti`** (`5/6`: `MG 5/5 CVR=0`, `ED 5/5 CVR=0`, `Null 5/5 CVR=0`, `Nonlin .9863`, `Spectral +.519`, `D_X +.0293`, `D_P +.0036`) vs **`DP4j_SplitNom_64Anti`** (`5/6`: `ED +.204 5/5 CVR=0`, `Nonlin +.609`, `D_X +.0247`, `D_P +.0132`).
   - What is the cleanest, mathematically principled mechanism to prevent every-step `KG_2` from starving an unsplit low-`p` island (`RZDT2` `s104`/`s101`) while preserving ALL FIVE breakthroughs of `DP4c_K2_64Anti`? Specifically evaluate:
     - **(Option 1) Interleaved Multi-Step Convex `Plan.greedy(H)` + Direct DP-KG (`kg_compare_interval = 2`)**: On even optional steps, `DP4` adjudicates the 5-action shortlist via exact 64-draw antithetic `KG_2`; on odd steps, convex multi-step `Plan.greedy(H)` (which has ZERO `.75` barrier via $\tilde{I}_i / s_i$ and sees full horizon `H` variance reduction!) executes its funded leader — naturally driving variance-reduction pairs on unsplit islands!
     - **(Option 2) Horizon-Adaptive Lookahead / Decoupled RNG Streams (`proposals`, `discovery`, `kg`)**: Decouple `rng` streams cleanly (`SCAP_R3_2_Review.md` §7.4) and test whether `k = min(2, H//r)` vs horizon-scaled lookahead (or including `Plan.greedy(H)`'s top variance-reduction pair in the `KG` menu / fallback) cleanly clears `6/6` on **Linux (`Python 3.12 / NumPy 2.3.5 / SciPy 1.17.0` — exact Slurm environment!)**.
     - **(Option 3) Your Recommended Unified `SCAP_R3_2.patch`**: If a clean `<= 1,100`-LOC unification passes **ALL 6/6 Gate A cells + `D_X > 0 (min LOSO > 0)` + `D_P > 0 (min LOSO > 0)` + `>= 1` HD G-split + `0` Null splits** on Linux, please attach **`SCAP_R3_2.patch`** against `042b1ef` + `SCAP_R3_2_Checks.py` + `SCAP_R3_2_Proof_Obligations.md` (covering Theorems 1–4 + `inside()` + `revelation()` + 16/16 Lean) so we can run full local `pytest -W error` + Lean 4.37.1 + independent `read-only` Codex audit and immediately launch certified **Linux Slurm Gate A**!
