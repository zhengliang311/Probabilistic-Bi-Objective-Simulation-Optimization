# Round 17 Tier-W Plan-Fidelity, Forensic Integrity & `code_stage_complete` Dossier — Option 1 Structural & Constructive *Operations Research* Package (`s_hetmoo_cov`)

**Date**: 2026-12-28  
**Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`  
**Active Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)  
**Audited Code Commit**: `0332810615c1dd4586634b850cac94d632e0a750` (7-file `s_hetmoo_cov` SHA-256 digest `34e68a790a004d00b410a378e4b764267b4d003ec24b18b2f53b10d61eaa3ae2`, built cleanly atop frozen Round-16 commit `9595314`)  
**Charter**: User-ratified **Option 1 Structural & Constructive *Operations Research* Charter** (*"The Value of Replacing a Risky Pareto Recommendation: Redundancy Arbitrage, Discontinuous Information Value, and Exact Optimization"*) in `workflow/ROADMAP.md`.  
**Independent Read-Only Audit Status**: **`PASS (P0 = 0)`** (`workflow/03_diagnosis/batch_017_option1_structural_or_charter_and_audit/02_codex_audit_signoff.md`; `36/36 pytest -W error` on default PATH AND native Lean Clang `CC`, `Lean 4.37.1` exit `0` with `[propext, Quot.sound]` only, `128/128` HPC shards & `15/15` snapshots & `2,899` saved reports independently verified, `0/22` protected directories modified).

### Audited 7-File Source Manifest (`0332810615c1dd4586634b850cac94d632e0a750`)
- `c9f6d2a41be6`  `s_hetmoo_2026/s_hetmoo_cov/__init__.py`
- `f81a3810378a`  `s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py`
- `15c02e695612`  `s_hetmoo_2026/s_hetmoo_cov/_coverage_dp_c.py`
- `fe97eef370f6`  `s_hetmoo_2026/s_hetmoo_cov/structural_theorems.py`
- `57e8b9d74e91`  `s_hetmoo_2026/s_hetmoo_cov/offline_studies.py`
- `4bb3321bb4c5`  `s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py`
- `e72825553450`  `s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean`
- **Combined Digest**: `34e68a790a004d00b410a378e4b764267b4d003ec24b18b2f53b10d61eaa3ae2`

---

## 1. Provenance, Evolution Arc & Reusable Inventory

1. **Origin & Evolution Arc (`workflow/ORIGIN_GENESIS.md`)**:
   - Started from heteroscedastic chance-constrained bi-objective simulation optimization (`SHetKG`, commit `c682a03`, 6,560-run production suite `seeds 200..219`).
   - Through Rounds 2–15 (`fh_hetkg_v3..v7.2`, commits `8ff2332`, `6323cae`), empirical testing falsified count-grid/Snell-stopping recourse under tight budgets (`direction_refuted`).
   - In Round 16 (`s_hetmoo_v8` / `RPR-HetKG`, commits `921a373`, `9595314`), exact $O(m^2\log m)$ all-deletions DP and analytic report-replacement integration passed independent `read-only` audit (`PASS P0=0`, `111/111 pytest -W error`), but triggered the pre-registered Stage-A0 `A0.3b` formal **`veto`** on `Microgrid-BESS-24` (`10.198%` relative loss, 95% Fieller LCB `10.142% > 10.0%`, `stable=True`; later-4-state regret `28.57% ED / 50.44% MG / 68.48% RZ`).
   - Neon and ChatGPT Web `6.3 Astra Pro` (`RPR_HetKG_R16_Verdict.md`) unanimously enforced the Stage-A0 freeze (`0/130` Stage A1 runs, `0` blind confirmation `300..319` runs). The user formally ratified **Option 1** on 2026-12-28: deliver a foundational structural & constructive *Operations Research* paper built strictly atop frozen artifacts with **zero new optimization simulations**.
2. **Unpublished Precursor Exclusion (100% Clean)**:
   - Unpublished Tan Word manuscripts are excluded completely: **0** citations, **0** unpublished comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), and **0** imported precursor datasets appear anywhere in `s_hetmoo_cov/`, our verification ledgers, or our target bibliography.
3. **Protected Boundaries (100% Untouched)**:
   - **0 edits** across all **22 physical protected directories** (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`..`s_hetmoo_v8/`, `cluster/fh_hetkg*dev*`, `cluster/rpr_hetkg*dev*`).
   - **0 runs** on sealed blind confirmation `seeds 300..319`.
4. **New Auditable Package (`s_hetmoo_2026/s_hetmoo_cov/`)**:
   - `s_hetmoo_cov/__init__.py` — Public package exports.
   - `s_hetmoo_cov/coverage_dp.py` — Exact `realized_utilities` decomposition ($H, H_+, B_{\mathrm{excl}}, B_{\ge 2}, U_{\mathrm{cov}}, \lambda B_{\ge 2}, U_{\mathrm{excl}}$), `evaluate_sharp_w`, exact $O(m^3)$ vectorized Inside-Outside Interval DP `solve_coverage_all_deletions` + scalar integer-preserving oracle `solve_coverage_cubic_ref`, exact `forbid_pair_value`, `evaluate_neutral_l2`, and exact $O(m^3)$ `solve_neutral_l2`.
   - `s_hetmoo_cov/_coverage_dp_c.py` — Strictly offline value-only C99 accelerator (`-O3 -ffp-contract=off`, compiled atomically into `tempfile.gettempdir()/s_hetmoo_cov`, supporting `CC`, `gcc`, `clang`, plus pure-Python fallback) for high-resolution frozen-snapshot counterfactuals.
   - `s_hetmoo_cov/structural_theorems.py` — Deterministic verification harness for Propositions 1–4, vanishing-correlation corollary, 1,000 martingale trials, 2,187 exhaustive archives (73,629 reports, 13,122 deletions), 871 pair-forbidding queries, and exact scaling benchmarks.
   - `s_hetmoo_cov/offline_studies.py` — Zero-simulation empirical audit CLIs: `attribution-mg`, `full-menu-shard` / `full-menu-merge`, `dual-utility-audit`, and `terminal-selector-audit`.
   - `s_hetmoo_cov/lean/StructuralOR.lean` — 634-line standalone Lean 4.37.1 proof (`import Init` only, zero `mathlib`, zero `sorry`, zero custom axioms).
   - `s_hetmoo_cov/test_s_hetmoo_cov.py` — 36 warning-strict `pytest -W error` tests covering Python fallback AND native C parity (including `np.float32` risk normalization) + live Lean 4.37.1 kernel check.
5. **Verified Prior-Art Differentiation (`01_prior_art_and_or_blueprint.md`)**:
   - **2D Hypervolume Subset Selection (HSSP)** — Bringmann, Friedrich & Klitzke (2014, *GECCO*, pp. 589–596, `doi:10.1145/2576768.2598276`) and Kuhn, Fonseca, Paquete, Ruzika & Figueira (2016, *Evolutionary Computation* 24(3):411–425, `doi:10.1162/EVCO_a_00157`): maximize unweighted hypervolume $|\bigcup_{i\in S} R_i|$ subject to $|S| \le k$ over an already-nondominated chain. By contrast, our Proposition 4 solves reliability-weighted max-over-covers coverage $W(S) = \int \max_{i\in S: t\in R_i} q_i\, dt$ over arbitrary archives (retaining dominated-but-safer designs) AND computes all $m$ single-site deletion values $d_1,\dots,d_m$ in one $O(m^3)$ inside-outside pass (paired with $O(m^2\log m)$ Monotone-CHT all-deletions for $L_2$).
   - **Constrained / Lookahead Multi-Objective BO** — Daulton, Balandat & Bakshy (`qNEHVI`, 2021 *NeurIPS*, `arXiv:2105.08195`; `HVKG`, 2023 *ICML* PMLR 202:7167–7204); Ament et al. (2023 *NeurIPS*, `arXiv:2310.20708`); Daulton et al. (`MORBO`, 2022 *NeurIPS*, `arXiv:2106.12639`); Eriksson & Jankowiak (`SAASBO`, 2021 *UAI*, `arXiv:2103.00349`); Binois, Gramacy & Ludkovski (`hetGP`, 2018 *JCGS*, `arXiv:1611.05902`): none identify the pathwise redundancy-reimbursement identity $U_{\mathrm{excl}} = U_{\mathrm{cov}} + \lambda B_{\ge 2}$, the resulting twin-pair arbitrage & discontinuous negative weak-signal VoI, or the vanishing-correlation coupled-regret impossibility (Proposition 2).
   - **Simulation Optimization & VoI (*OR*/*IJOC*)** — Ankenman, Nelson & Staum (2010 *OR*, `doi:10.1287/opre.1090.0754`); Salemi, Song, Nelson & Staum (2019 *OR*); Hunter & Pasupathy (2013 *IJOC* 25(3):527–542, `doi:10.1287/ijoc.1120.0519`); Herzel, Ruzika & Thielen (2021 *IJOC*, `doi:10.1287/ijoc.2020.1028`); Baucells & Zorc (2024 *OR*, `doi:10.1287/opre.2023.0150`); Ryzhov, Powell & Frazier (2012 *OR* 60(1):180–195).

---

## 2. Plan-vs-Implementation Fidelity Matrix (`workflow/ROADMAP.md` Round 17)

| Charter Deliverable | Status | Exact Evidence & Scope Disclosure |
| :--- | :--- | :--- |
| Lean 4.37.1 Formal Proofs (`StructuralOR.lean`) | **EXACT (Scope Refined)** | `lean.exe` exit `0`, zero warnings, zero `sorry`, axioms `[propext, Quot.sound]` only. Formally certifies: (1) `proposition1_pathwise_identity` (arbitrary integer scales), (2) `corollary1_redundancy_premium_and_jump`, (3) `proposition3_lipschitz_and_martingale_voi` (finite-grid positive-part max-density at $\beta=1/4$), and (4) `proposition4_pair_forbidding_and_pivot_decomp` (with abstention/optional-max semantics + `Highest` pivot equality). Continuous-domain Gaussian limit & outer inside-outside DP induction are proved analytically in the paper/EC and verified exhaustively across `2,187` archives / `73,629` reports / `13,122` deletions (`ROADMAP.md:69` refined to state exact formal scope). |
| Propositions 1–4 Numerical & Scaling Suite (`structural_theorems.json`) | **EXACT** | 729 utility assignments (`max_err = 1.11e-16`), Prop 2 fixed-corr (`98.74%` at $r=10^{-6}$) & vanishing-corr (`87.40%` at $r=10^{-4}$, paid loading $10^{-8}$), Prop 3 1,000 martingale trials (`max_clone_err = 8.88e-16`, `max_lip_excess = 1.11e-16`, `min_gain = -3.33e-16`), Prop 4 `2,187` archives / `73,629` reports / `13,122` deletions / `871` pair queries (`0` errors), scaling up to $m=600$ ($L_2$) and $m=400$ ($W$). |
| Study 1A — Full-Res MG Pairwise Causal Attribution (`attribution_mg.json`) | **EXACT** | 16 fresh independent scrambles (`seed_tag=99`) × nested `512` & `1,024` Sobol draws (`16,384` QMC draws); ALL 10 raw 16-scramble vectors saved verbatim at both resolutions (`320` raw estimates). Neutral $L_2$ removes `117.07%` (95% Fieller LCB `117.00%`); Sharp $W$ removes `117.09%` (LCB `117.01%`); rank flips cleanly (`226` vs `1755`). Pair-forbidding (`226 & 211`) == cluster-forbidding (`226 & {210,211}`): `53.61%` of `226`'s gain (`105.77%` of `Delta_old`). |
| Study 1B — Full-Menu Counterfactual (`full_menu_MG_frac1_{sharp_w,neutral_l2,ranks}.json`) | **MODIFIED (Targeted Decisive State)** | Executed at **100% full resolution (`5,337` actions × `16` scrambles × `1,024` draws)** via 128 Slurm shards (0 failed) for BOTH `sharp_w` and `neutral_l2` on the decisive Round-16 veto state (`Microgrid-BESS-24 frac=0.25`, which accounted for `89.87%` of MG loss). Full-menu counterfactual was NOT run on the other 14 snapshots (`n_eligible` up to `467`, where $O(m^3)$ across `87.4M` solves/snapshot is prohibitively expensive and unnecessary for MG attribution); all 15 snapshots ARE audited via identical-archive terminal selectors in Study 3. |
| Study 2 — Dual-Utility (`U_excl` vs `U_cov`) Audit (`fh_dev`, `shetkg_prod`, `v72_mech`) | **EXACT (With Missing-Report Disclosure)** | Re-scored all `2,899` saved reports with `recommended_x` (`1,129` `fh_dev` + `1,440` `shetkg_prod` + `330` `v72_mech`) with **0 operational resimulation**. All `1,459/1,459` stored `u_beta` values reproduced with **`max_error = 0.0` (bit-exact!)**. Explicitly discloses: `5,120` synthetic production records in `shetkg_prod` did not save `recommended_x`, and `1` `fh_dev` ablation record (`ED B=800 FH-HetKG-Unrep s=100`) is absent. |
| Study 3 — Identical-Archive Terminal Selector & Scaling (`terminal_selectors.json`) | **EXACT** | Compared `mean_pareto` vs exact $L_2$ vs exact $W$ across all 15 frozen `B=800 s=100` paid archives (`ED`, `MG`, `RZ` × 5 budget fractions), distinguishing `dominated_eligible` from strictly safer `dominated_safer` (`p[i] > p[dom].max()`). |
| Pre-Audit Defect Closure (`P0-01`, `P1-01..05`, `P2-01..02`) | **EXACT (`PASS P0=0`)** | Initial `read-only` Codex audit (`02_codex_audit.md`) caught `P0-01` (`np.float32` `beta_risk` threshold rounding between Python & C) + 5 `P1`s. Cycle-1 Codex repair closed all 7 items; independent re-audit (`02_codex_audit_signoff.md`) signed off **`PASS (P0 = 0)`** (`36/36 pytest -W error` on default PATH AND native Lean Clang, `128/128` HPC shards verified). One nonblocking numerical P1 note remains disclosed: at extreme $\beta = 10^{-5}$, `realized_utilities` assigns a `-7.276e-12` floating-point reconciliation residual to `redundancy_bonus` on a zero-shared-failure singleton; at frozen $\beta = 0.25$, all `2,024 / 2,024` zero-shared-failure reports return exact `0.0` bonus. |

---

## 3. Core Empirical Results (Zero New Optimization Simulations)

### 3.1 Study 1 — Full-Resolution `Microgrid-BESS-24` (`frac = 0.25`, `spent = 227`) Causal Attribution & 5,337-Action Full-Menu Counterfactual

**A. Pairwise Action Attribution (`site 226, b=1` vs `site 1755, b=2`, 16 fresh scrambles × 1,024 draws, `attribution_mg.json`):**

| Valuation Model | `gain(226, b=1)` | `gain(1755, b=2)` | Contrast $\Delta = g_{226} - g_{1755}$ | Fraction of Legacy Gap Removed (95% Fieller LCB) | Rank Reversal |
| :--- | ---: | ---: | ---: | ---: | :---: |
| Legacy $L_2$ (`U_excl` overlap) | `+0.00074641` | `+0.00036814` | **`+0.00037828`** (`LCB +0.00037720`) | Baseline (`0%`) | — |
| Locked Legacy Reports Repriced Neutrally | `+0.00024872` | `+0.00030856` | **`-0.00005984`** (`UCB -0.00005794`) | **`115.82%`** (`LCB 115.32%`) | **Yes** |
| Reoptimized Neutral $L_2$ | `+0.00036162` | `+0.00042620` | **`-0.00006459`** (`UCB -0.00006440`) | **`117.07%`** (`LCB 117.00%`) | **Yes** |
| **Sharp All-Cover $W$ ($U_{\mathrm{cov}}$)** | **`+0.00036165`** | **`+0.00042630`** | **`-0.00006465`** (`UCB -0.00006446`) | **`117.09%`** (**`LCB 117.01%`**) | **Yes** |
| Exact Pair-Forbidding $V - \max(d_{226}, d_{211})$ | `+0.00040012` | — | — | **`53.61%`** of `226` gain (`LCB 53.53%`), **`105.77%`** of $\Delta_{\mathrm{old}}$ (`LCB 105.51%`) | — |
| Exact Cluster-Forbidding $V - \max(d_{226}, V(\mathcal{A}\setminus\{210,211\}))$ | `+0.00040012` | — | — | Identical to pair-forbidding (`53.61%` / `105.77%`) | — |

**B. Full-Menu Counterfactual Across ALL 5,337 Actions (`16 scrambles × 1,024 draws = 87.4M` coupled DP solves per objective, `full_menu_MG_frac1_{sharp_w,neutral_l2,ranks}.json`):**

| Objective | Global `#1 / 5,337` Action | Rank of `s.chosen` (`act 5266`, `site 1755, b=2`) | Rank of Legacy `#1` (`act 678`, `site 226, b=1`) | Held-Out Rel. Loss vs `s.chosen` (95% Fieller LCB) | Held-Out `single_site` Action & Coupled Rel. Loss (95% Fieller LCB) | Stability (`512→1024`) |
| :--- | :--- | :---: | :---: | ---: | :--- | :---: |
| Legacy $L_2$ (Round 16 `A0.3b`) | `act 678` (`site 226, b=1`) | Suboptimal (`50.68%` single-state loss) | **`#1 / 5,337`** | `50.68%` (single state) / `10.20%` (5-state veto) | — | `True` |
| **Sharp All-Cover $W$** | **`act 5266` (`site 1755, b=2`)** | **`#1 / 5,337`** (`+0.0004263`, HO `+0.0004262`) | **`#97 / 5,337`** (`+0.0003617`; `b=2` is `#61`) | **`0.00%`** (**`LCB 0.00%`**, **zero cluster displacement**) | `act 5265` (`site 1755, b=1`, `#14/5,337`): **`2.45%`** (`LCB 2.38%`) | **`True`** |
| **Neutral $L_2$** | **`act 5266` (`site 1755, b=2`)** | **`#1 / 5,337`** (`+0.0004262`, HO `+0.0004261`) | **`#97 / 5,337`** (`+0.0003616`; `b=2` is `#61`) | **`0.00%`** (**`LCB 0.00%`**, **zero cluster displacement**) | `act 5265` (`site 1755, b=1`, `#14/5,337`): **`2.44%`** (`LCB 2.37%`) | **`True`** |

*Key Scientific Conclusion*: Directly answering Round 16 §3 (*"remaximize over the full menu; record displacement to other clusters; publish the full-menu residual either way"*), removing redundancy arbitrage causes **zero displacement to any competing cluster**: `RPR-HetKG`'s chosen action `5266` (`site 1755, b=2`) becomes the exact `#1/5,337` global optimum (`0.00%` full-menu residual), `site 226 (b=1)` collapses from `#1` to `#97/5,337`, and the clean non-arbitrage coupled-learning effect isolates sharply as a `2.45%` (`LCB 2.38%`) replication-size preference (`b=2` over single-site's `b=1` on `site 1755`).

### 3.2 Study 2 — Dual-Utility (`U_excl` vs `U_cov`) & Empirical Redundancy Arbitrage Across 2,899 Frozen Saved Reports

- **Integrity**: `1,459 / 1,459` stored `u_beta` values across `fh_dev` (`1,129`) and `v72_mech` (`330`) match `realized_utilities().u_excl` with **`max_error = 0.0`**. Zero operational runs resimulated.
- **Headline Operational Evidence (`shetkg_prod`, `ED-Staff-24`, `n = 20` production seeds `200..219`)**:

| Method (`ED-Staff-24`, `n=20`) | Budget | `CVR` | Legacy $U_{\mathrm{excl}}$ | Coverage $U_{\mathrm{cov}}$ | Mean Arbitrage $\lambda B_{\ge 2}$ | Max Arbitrage | Runs with $B_{\ge 2} > 0$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `BoTorch-qLogNEHVI` | 300 | 0.662 | `+0.00746` | **`-0.19167`** | `+0.19914` | `+0.7448` | `50%` |
| `BoTorch-qLogNEHVI` | 500 | 0.542 | `+0.13480` | **`-0.00368`** | `+0.13848` | `+0.8658` | `50%` |
| `BoTorch-qLogNEHVI` | 800 | 0.567 | `+0.13982` | **`-0.02254`** | `+0.16236` | `+0.7909` | `60%` |
| `SAASBO-cMOO` | 300 | 0.384 | `+0.14085` | **`+0.00100`** | `+0.13986` (`99.3%`) | `+0.8894` | `45%` |
| `hetGP-cParEGO` | 300 | 0.856 | `-0.09767` | **`-0.37983`** | `+0.28217` | `+0.6044` | `60%` |
| `hetGP-cParEGO` | 800 | 0.426 | `+0.18497` | **`+0.08579`** | `+0.09918` (`53.6%`) | `+0.3996` | `65%` |
| `SHetKG` | 800 | 0.201 | `+0.22196` | **`+0.18539`** | `+0.03656` (`16.5%`) | `+0.1341` | `45%` |
| `SHetKG` (`MG-BESS-24`, honest adverse cell) | 800 | 0.433 | `+0.00129` | **`-0.00335`** | `+0.00464` | `+0.0356` | `20%` |

- **Cross-Comparator Impact**: Across all `115` planned `SHetKG vs comparator` contrasts (`30` `shetkg_prod` + `85` `fh_dev`), **14 contrasts flip sign** (`4` in `shetkg_prod`, `10` in `fh_dev`), with `0` Holm-adjusted significance flips at $\alpha = 0.05$. Notably, `BoTorch-qLogNEHVI` flips from positive under $U_{\mathrm{excl}}$ to **negative under $U_{\mathrm{cov}}$ at all three `ED-Staff-24` production budgets**, and `SHetKG` itself shows arbitrage inflation on `Microgrid-BESS-24` (`B=500, 800`), confirming an objective-level pathology rather than a partisan artifact.

### 3.3 Study 3 — Identical-Archive Terminal Selector Comparison & Exact Solver Scaling

- **Identical Frozen Paid Archives (`terminal_selectors.json`, 15 `B=800 s=100` states)**:
  - On `Microgrid-BESS-24 frac=0.75` (`m=217`), exact $W$ (`66.9 ms` HPC / `36.7 ms` local) yields `W = 0.003727` vs `mean_pareto` `0.000996` (**`3.74×` higher**, retaining `2` strictly safer dominated sites).
  - On `Microgrid-BESS-24 frac=0.95` (`m=251`), exact $W$ (`107.4 ms` HPC / `48.5 ms` local) yields `W = 0.004875` vs `mean_pareto` `0.002252` (**`2.16×` higher**, retaining `7` strictly safer dominated sites out of `9` geometrically dominated sites).
  - On `Microgrid-BESS-24 frac=0.25` (`m=25`), legacy $L_2$ picks a portfolio whose true sharp coverage `W = 0.001484` is **strictly worse than `mean_pareto` (`0.001509`)**, whereas exact $W$ attains `0.001531` (`2.6 ms`).
  - On `Het-RZDT2 frac=0.95` (`m=117`), exact $W$ (`19.2 ms`) retains `8` strictly safer dominated sites; on `ED-Staff-24 frac=0.95` (`m=467`), exact $L_2$ runs in `31.6 ms` and exact $W$ in `634 ms`.
- **Exact Scaling (`structural_theorems.json`, single-threaded NumPy on workstation)**:
  - `m = 200`: `L_2` fast `4.33 ms` (chain) / `3.06 ms` (cloud) vs cubic `25.07 ms` / `14.63 ms`; exact `W` all-deletions `29.65 ms` (chain) / `41.75 ms` (cloud).
  - `m = 400`: `L_2` fast `17.24 ms` / `7.76 ms`; exact `W` all-deletions `146.87 ms` / `209.13 ms`.
  - `m = 600`: `L_2` fast `15.29 ms` (chain) / `29.33 ms` (cloud) vs cubic `500.12 ms` / `91.84 ms` (**`32.7×` speedup on dense chain, `0.0` deletion error!**).

---

## 4. Adjudication Request for `6.3 Astra Pro` (`or-hetmoo-code-gpt`)

We ask `6.3 Astra Pro` to audit the pushed commit, the Lean 4.37.1 proofs, the independent `read-only` Codex sign-off (`02_codex_audit_signoff.md`), and the three offline empirical studies, and adjudicate:
1. **Scientific & Verification Sign-Off (`code_stage_complete`)**: Do Propositions 1–4, the Lean 4.37.1 proof suite, the 100% full-menu MG counterfactual (`0.00%` residual, `site 226` dropping `#1 -> #97/5,337`), the `2,899`-run dual-utility audit, and the identical-archive terminal selector study meet the mathematical and empirical bar to freeze the Code Stage (`code_stage_complete`) and transition cleanly to writing the *Operations Research* manuscript + Electronic Companion (`paper-writing-relay`)?
2. **Any Remaining Proof/Scope/Presentation Caveats**: Are there any subtle mathematical qualifications (e.g., exact Lean formal-coverage wording, Proposition 3 random-geometry boundary, missing synthetic production reports disclosure, or positioning vs. Kuhn et al. 2016 / Bringmann et al. 2014 / Daulton et al. 2023) that must be enforced verbatim in the manuscript?
3. **Recommended Manuscript Emphasis**: Between (a) foregrounding the dual-utility empirical audit (`BoTorch-qLogNEHVI` flipping negative at all 3 `ED` budgets) right after Propositions 1–3, vs. (b) leading empirical validation with the `Microgrid-BESS-24` full-menu causal counterfactual (`50.68% -> 0.00%`), which ordering gives the strongest *Operations Research* (Simulation area) referee impact?
