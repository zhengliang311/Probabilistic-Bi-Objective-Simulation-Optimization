# Tier-W Milestone Dossier: Stage-2 Dev-Pilot Results (`100..104`), Plan-Fidelity Audit & Breakthrough Diagnosis (`FH-HetKG` v3.0)

## 1. Provenance, Repository & Evolution Arc (Self-Contained Fresh-Thread Anchors)

- **Repository & Active Branch**:
  - Public GitHub URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Branch: `codex/shetmoo-stage3-20261124` (synced identically to `main`)
  - Audited Code Commit (`v3.0` dev pilot): `11a95fc` (pre-pilot code `150cb39` passed independent `read-only` Codex audit `P0=0`, followed by pure bit-for-bit-preserving numerical convergence fixes `2153aee`, `6faeef5`, `11a95fc` in `joint_hetgp.py:laplace_variance` — 32/32 pytest pass, **0 protected files modified**).
- **Original Conception & Evolution Arc** (full details in attached `workflow/ORIGIN_GENESIS.md` and `workflow/ROADMAP.md`):
  - **Target Venue**: *Operations Research* (INFORMS).
  - **Core Problem**: Discrete, high-dimensional ($d = 5\text{--}50$), heteroscedastic, non-Gaussian **probabilistic bi-objective simulation optimization** under tight simulation budgets ($N \in \{300, 500, 800\}$): minimize two noisy expectations $(f_1(x), f_2(x))$ subject to a probabilistic chance constraint $\Pr_\xi(G(x, \xi) > \tau) \le \alpha$ ($\alpha = 0.05$) on a finite integer lattice $\mathcal{X} \subset \mathbb{Z}^d$, returning a certified Pareto front evaluated by strict out-of-sample feasible Hypervolume (`HV`), `GD`, `IGD`, Constraint Violation Rate (`CVR`), and Bayes Chance-Certified Hypervolume Utility $U_\beta$ ($\beta = 0.25$).
  - **Predecessor `OR-v14` (`SHetKG`, `s_hetmoo_2026/s_hetmoo_v2/`, frozen at `c682a03`)**:
    - Achieved strong 20-seed performance on legacy split `200..219`, especially on `ED-Staff-24` and `Microgrid-BESS-24`, **but suffered 4 fatal *Operations Research* weaknesses**: (1) bloated 3,807-LOC codebase with ~15 bolted-on engineering heuristics (Huber clipping, Rao screening, Quasi-eBIC, kurtosis caps, $d > 8$ linear-only variance truncation, Sobolev LRT, BMA grid of 8 tail components, James–Stein Bahadur shift); (2) trapped on Island 1 of disconnected `Het-RZDT2` (`83–85%` HV, wasting `355/800` reps mid-run, losing to `SAASBO-cMOO` `92.6%`); (3) `FixedStage` beat `Full` on `ED-Staff-24` (`0.611` vs `0.538`, $p=0.028$) and `Microgrid-BESS-24` (`0.01035` vs `0.00587`) on legacy `200..219`; and (4) linear log-variance model failed nonlinear operational variance.
  - **Lean Redesign `FH-HetKG` (`v3.0`, `s_hetmoo_2026/s_hetmoo_v3/`, ~1,100 LOC total)**:
    - Replaced `v2`'s 15 heuristics with three unified mathematical pillars:
      1. **Compressed Woodbury–Laplace Joint Heteroscedastic GP** (`s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`): exact $t \to m$ Woodbury REML + nonparametric ARD Matérn-5/2 log-variance GP fit via penalized joint REML Fisher–Laplace + unified `joint_evidence` competition between `box` and `DCT-II` spectral bases ($d \ge 8$).
      2. **Single Strictly Concave Binomial-Probit Tail GP** (`s_hetmoo_2026/s_hetmoo_v3/tail_gp.py`): exact LODO probit–Gaussian convolution over 3-component mixture `(null, global, spatial)`, testing competing hypotheses **H2a** (`pure_binomial`, default `FH-HetKG`) vs **H2b** (`residual_score`, `FH-HetKG-ScoreTail`).
      3. **Finite-Horizon Deferral & Certification-Capacity `FH-cHV-KG`** (`s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py`, `optimizer_v3.py`): scale-invariant $U_\beta$, exact closed-form $\Phi_2$ `KG_rep` and 2D `EHVI`, full-horizon multi-step exploration (`EHVI * P_feas` when remaining horizon $H > 8$, exact finite-horizon `b = min(8, H)` when $H \le 8$), and binding terminal frontier certification when $H \le N_{\mathrm{cert}}(\mathcal{A}_t) \le \lfloor 0.25 B \rfloor$.
  - **Reusable Code Inventory**:
    - Protected frozen benchmarks & simulators (0 lines modified): `s_hetmoo_2026/benchmarks/synthetic_suite.py` (10 problems), `s_hetmoo_2026/engineering_cases/ed_staffing_24.py` (`ED-Staff-24`, 24D hospital discrete-event queueing simulator, $\tau = 0.75$ hr, $\alpha = 0.05$), `s_hetmoo_2026/engineering_cases/microgrid_bess_24.py` (`Microgrid-BESS-24`, 24D battery dispatch with CAISO price spikes and 3.10 MW inverter droop clamping, $\tau = 3.65$ MW, $\alpha = 0.05$).
    - Protected frozen published external comparators (0 lines modified): `s_hetmoo_2026/baselines/sota_baselines.py`.
    - Protected frozen parent baseline (0 lines modified): `s_hetmoo_2026/s_hetmoo_v2/` (`SHetKG`).
    - Active lean v3 codebase: `s_hetmoo_2026/s_hetmoo_v3/` (`joint_hetgp.py`, `tail_gp.py`, `fh_chv_kg.py`, `optimizer_v3.py`, `runner_v3.py`, `test_fh_hetkg.py`).
    - **Unpublished Precursor Exclusion**: Tan's unpublished Word drafts are strictly excluded (0 citations, 0 comparators, 0 results).

- **Prior-Work & Baseline Mechanism Contrasts (Exact Published Benchmarks Implemented in `s_hetmoo_2026/baselines/sota_baselines.py`)**:
  1. **BoTorch `qLogNEHVI`** (Daulton et al. 2021, *NeurIPS* `arXiv:2105.08195`; Ament et al. 2023, *NeurIPS* `arXiv:2310.20708`, `https://github.com/pytorch/botorch`): Noisy multi-objective log-expected hypervolume improvement with Gaussian feasibility weighting. *Limitation*: assumes homoscedastic Gaussian noise and lacks unified adaptive replication vs exploration allocation or non-Gaussian tail discrepancy calibration.
  2. **`SAASBO-cMOO`** (Eriksson & Jankowiak 2021, *UAI* `arXiv:2103.00349`, `https://github.com/pytorch/botorch`): Sparse Axis-Aligned Subspace BO using NUTS/MAP half-Cauchy priors on inverse lengthscales adapted to constrained bi-objective SO. *Limitation*: extreme wall-clock cost (`~2,670 s` at $N=800$), homoscedastic Gaussian constraint surrogate, no sequential replication control, and struggles on dense spectral profiles or tight operational risk thresholds.
  3. **`MORBO-c`** (Daulton et al. 2022, *NeurIPS* `arXiv:2106.12639`, `https://github.com/facebookresearch/morbo`): Multi-trust-region high-dimensional constrained multi-objective BO using Thompson sampling inside local trust regions. *Limitation*: homoscedastic local GPs with no replication-based chance certification fail completely on high-noise 24D operational feasibility (`ED-Staff-24` CVR `92–100%`).
  4. **`hetGP-cParEGO`** (Binois, Gramacy & Ludkovski 2018, *JCGS* `arXiv:1611.05902`, `https://cran.r-project.org/package=hetGP`): Joint latent heteroscedastic GP with constrained ParEGO random Chebyshev scalarization. *Limitation*: scalarization wastes budget on non-Pareto directions, lacks direct hypervolume-based replication VoI, and assumes Gaussian conditional residuals.
  5. **`SK-MOO-MOCBA`** (Ankenman, Nelson & Staum 2010, *Operations Research* `doi:10.1287/opre.1090.0754`; Lee et al. 2010, *IIE Trans.*): Stochastic kriging with two-stage replication and Multi-Objective Optimal Computing Budget Allocation. *Limitation*: requires heavy repeated replications at every design site, starving exploration in $d \ge 20$ under $N \le 800$.

- **Strict Seed Isolation & Falsification Criteria**:
  - **Dev split (current pilot)**: seeds `100..104` (5 paired seeds across 7 benchmarks × 13–14 methods = `1,130` planned runs; `1,127 / 1,130` completed with **100% 5/5 seed completion** for `FH-HetKG`, `FH-HetKG-ScoreTail`, `SHetKG`, all 5 external comparators, and 5/6 ablations; only `ED-Staff-24 | B=800 | FH-HetKG-Unrep` has 2/5 completed while 2 run and 1 hit REML KKT `2.78e-5`).
  - **Legacy inspected split**: `200..219` (retired; never reused as untouched).
  - **Blind untouched confirmation split**: `300..319` (**0 runs executed**; frozen until all Stage-2 dev Go/No-Go Gates G1–G5 pass!).

---

## 2. Plan-Fidelity & Anti-Cheating Audit Summary (`v3.0`, Commit `11a95fc`)

- **Protected-File Integrity**: **0 lines modified** across `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2/`.
- **Plan-vs-Implementation Fidelity**:
  - `EXACT`: Compressed Woodbury REML + exact penalized REML Fisher–Laplace (`joint_hetgp.py`), single strictly concave LODO Probit Tail GP (`tail_gp.py`), exact $\Phi_2$ `KG_rep`, 2D `EHVI`, finite-horizon deferral & binding certification (`fh_chv_kg.py`, `optimizer_v3.py`).
  - `MODIFIED_OR_COMPROMISED` (2 documented Good-Drift guards in `ROADMAP.md` §2): anti-starvation ceiling $N_{\mathrm{cert}} \le \lfloor 0.25 B \rfloor$ with scale-invariant `eps_cert = 1e-3 * hv_scale`; symmetric safest-design fallback when `n_admitted == 0` paired with strict `u_beta_certified = 0.0` telemetry.
  - `DROPPED_OR_DEFERRED`: None in `v3.0` core; blind confirmation (`300..319`) is strictly blocked until dev gates G1–G5 pass.
- **Mechanism Activation Verification**: All 3 pillars executed non-trivially across 1,127 runs (`tau_eta3 = 1.4–2.0` on heteroscedastic synthetics & Microgrid; `tau_eta3 = 0.00` on 10/10 `Homo-Null-20` runs; `basis_rate = 0.96–1.00` on `HD-Spectral-30`; `n_seq_rep = 40.6` on `Het-RZDT2 B=800`). However, empirical telemetry exposed severe failure modes on **ED-Staff-24** (`tau_eta3 = 0.00` on 10/10 runs at $B=500, 800$ and `srep = 6.0`), **Microgrid-BESS-24**, and **TailGP** (`delta < 0` negative bias on `HD-Skewed-20`!).

---

## 3. Complete Stage-2 Dev-Pilot Results (`seeds 100..104`, `1,127 / 1,130` Completed)

### 3.1 Gate-by-Gate Honest Verdict (Stage-2 Dev Hard Go/No-Go Gates)

| Gate | Requirement (`ROADMAP.md` §3) | Observed Outcome (`FH-HetKG` v3.0) | Verdict |
| :--- | :--- | :--- | :--- |
| **G1 (Operational)** | Beat parent `SHetKG` & `FixedStage` on `ED-Staff-24` & `Microgrid-BESS-24` (all $B$), and beat all 5 externals at $B=800$ | **Severe loss to parent `SHetKG`** on BOTH operational cases: `ED-Staff-24 B=800` HV `0.4787` vs `SHetKG 0.6155` (`-0.137`), `BoTorch 0.6176`, `SAASBO 0.5514`; `Microgrid-BESS-24 B=800` HV `0.00558` (CVR `0.422`) vs **`SHetKG 0.01714` (CVR `0.040`, 3.1× higher HV & 10× lower CVR!)** and `BoTorch 0.00985`. | **FAIL** |
| **G2 (`Het-RZDT2`)** | Exceed `92%` HV at $B \in \{300, 500, 800\}$ and beat `SAASBO`, `SHetKG`, `Hom` | **HUGE BREAKTHROUGH AT $B=800$**: **`0.9961` HV (`GD=0.001, IGD=0.004, CVR=0.014, U=0.5392`, 5/5 seeds both islands!)** vs `SHetKG 0.9125`, `SAASBO 0.9245`, `Myopic 0.7511` (`+24.5 pp`!). At $B=300/500$: `0.9150 / 0.9139` (4/5 seeds hit `0.993–0.999`, 1/5 seed missed Island 2; `Hom` hit `0.9925 / 0.9907` on 5/5 seeds!). | **PARTIAL FAIL** ($B=800$ **PASS**, $B=300/500$ 1-seed miss) |
| **G3 (Ablations & Null)** | Zero ablation inversion; `Homo-Null-20` gap `< 1%` vs `Hom` and `CVR <= 1%` | **FAIL (multiple severe inversions!)**: (1) `Gauss` (no TailGP!) beat `FH-HetKG` on BOTH HV and CVR on `HD-Skewed-20` (`0.9732 / 0.073` vs `0.9408 / 0.211`), `Homo-Null-20` (`0.9616 / 0.044` vs `0.9342 / 0.062`), `HD-Spectral-30` (`0.9267 / 0.026` vs `0.9055 / 0.044`), and `HD-Nonlin-20 B500`; (2) `Unrep` beat `FH-HetKG` on `ED-Staff-24` (`0.540/0.663` vs `0.384/0.479`); (3) `NoBasis` beat `FH-HetKG` on `HD-Spectral-30` (`0.9375` vs `0.9055`) while collapsing on `ED-Staff-24` (`0.1855`); (4) `Homo-Null-20` collapsed `tau3 = 0.00` identically (`0.00%` gap vs `Hom`!) **but CVR was `6.2–8.2%` (`> 1%`)**. | **FAIL** |
| **G4 (Speed & Lean)** | `B=800` mean wall time `< 300 s` and `>= 4×` faster than `SHetKG` | `FH-HetKG` `B=800` mean wall time = **`423.7 s`** (`ED 238 s`, `Het-RZDT2 397 s`, `Microgrid 636 s`) vs `SHetKG 714.0 s` (`1.69×` speedup, missing `< 300 s` / `4×` because `recondition` runs full $O(m^3)$ `laplace_variance` on **every** step!). | **FAIL** |

### 3.2 Full Quantitative Table (5-Seed Dev Means, `seeds 100..104`)

#### A. Real 24D Operational Simulators (Strict OOS `HV`, `CVR`, `U_beta`, `GD`, `IGD`, wall time `s`, `tau3`, `bas`, `srep`)

| Problem / Budget | Method | HV (OOS) | HV Ratio | CVR | $U_\beta$ | GD | IGD | Time (s) | $\tau_{\eta,3}$ | `bas` | `srep` | `adm` |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ED-Staff-24 B=300** | `FH-HetKG` (H2a) | 0.3801 | 0.528 | 0.200 | 0.1034 | 0.053 | 0.133 | 54.2 | 0.20 | 0.57 | 6.2 | 3.0 |
| | `FH-HetKG-ScoreTail` (H2b) | 0.3486 | 0.485 | **0.076** | 0.1500 | 0.048 | 0.181 | 38.6 | 0.20 | 0.58 | 7.2 | 6.2 |
| | `FH-HetKG-Unrep` | 0.4261 | 0.592 | 0.582 | 0.1774 | 0.036 | 0.087 | 52.8 | 0.10 | 0.83 | 0.0 | 7.4 |
| | `FH-HetKG-FixedStage` | 0.2824 | 0.393 | 0.450 | 0.0088 | 0.056 | 0.118 | 50.7 | 0.00 | 0.65 | 30.0 | 6.4 |
| | `FH-HetKG-NoBasis` | 0.1721 | 0.239 | 0.500 | -0.0747 | 0.090 | 0.216 | 30.3 | 0.00 | 0.00 | 3.8 | 1.2 |
| | **`SHetKG` (Parent v2)** | **0.5279** | **0.734** | 0.378 | **0.2089** | 0.036 | 0.096 | 156.9 | — | — | 15.8 | — |
| | `SAASBO-cMOO` | 0.4159 | 0.578 | 0.080 | 0.1646 | 0.053 | 0.140 | 1279.9 | — | — | — | — |
| | `BoTorch-qLogNEHVI` | 0.1454 | 0.202 | 0.600 | 0.0394 | 0.059 | 0.169 | 165.6 | — | — | — | — |
| **ED-Staff-24 B=500** | `FH-HetKG` (H2a) | 0.3838 | 0.533 | 0.380 | 0.1526 | 0.059 | 0.124 | 308.0 | **0.00** | 0.46 | 7.4 | 5.4 |
| | `FH-HetKG-ScoreTail` (H2b) | 0.4710 | 0.655 | **0.095** | 0.1927 | 0.049 | 0.111 | 322.5 | **0.00** | 0.42 | 5.6 | 7.4 |
| | `FH-HetKG-Unrep` | 0.5402 | 0.751 | 0.100 | 0.2309 | 0.031 | 0.090 | 159.3 | 0.00 | 0.79 | 0.0 | 6.6 |
| | `FH-HetKG-NoBasis` | 0.1468 | 0.204 | 0.680 | -0.0183 | 0.078 | 0.177 | 201.2 | 0.20 | 0.00 | 4.6 | 3.6 |
| | **`SHetKG` (Parent v2)** | **0.5758** | **0.800** | 0.172 | **0.2313** | 0.035 | 0.071 | 177.6 | — | — | 24.4 | — |
| | `SAASBO-cMOO` | 0.5679 | 0.789 | 0.173 | 0.2287 | 0.043 | 0.072 | 1810.9 | — | — | — | — |
| **ED-Staff-24 B=800** | `FH-HetKG` (H2a) | 0.4787 | 0.665 | 0.196 | 0.1992 | 0.053 | 0.127 | 238.3 | **0.00** | **0.36** | **6.0** | 12.4 |
| | `FH-HetKG-ScoreTail` (H2b) | 0.5050 | 0.702 | **0.063** | 0.2171 | 0.052 | 0.100 | 498.5 | **0.00** | 0.28 | 5.0 | 12.4 |
| | `FH-HetKG-Hom` | 0.4184 | 0.581 | 0.524 | 0.1531 | 0.053 | 0.094 | 619.1 | 0.00 | 0.33 | 5.2 | 9.2 |
| | `FH-HetKG-Gauss` | 0.4387 | 0.610 | 0.329 | 0.1764 | 0.053 | 0.086 | 459.3 | 0.00 | 0.41 | 7.0 | 13.0 |
| | `FH-HetKG-FixedStage` | 0.5600 | 0.778 | 0.302 | 0.2305 | 0.038 | 0.080 | 528.7 | 0.10 | 0.28 | 80.0 | 8.0 |
| | `FH-HetKG-Unrep` (n=2) | 0.6627 | 0.921 | 0.303 | 0.2688 | 0.012 | 0.034 | 384.1 | 0.00 | 0.78 | 0.0 | 15.5 |
| | `FH-HetKG-NoBasis` | 0.1855 | 0.258 | 0.667 | 0.0726 | 0.066 | 0.122 | 244.4 | 0.20 | 0.00 | 3.2 | 6.6 |
| | **`SHetKG` (Parent v2)** | **0.6155** | **0.855** | 0.151 | 0.2557 | 0.030 | 0.055 | 801.2 | — | — | 34.2 | — |
| | `BoTorch-qLogNEHVI` | 0.6176 | 0.858 | 0.544 | 0.2583 | 0.033 | 0.071 | 1149.0 | — | — | — | — |
| | `SAASBO-cMOO` | 0.5514 | 0.766 | 0.557 | 0.2307 | 0.039 | 0.081 | 2812.2 | — | — | — | — |
| **Microgrid-BESS-24 B=300** | `FH-HetKG` (H2a) | 0.00165 | 0.063 | 0.600 | 0.00079 | 0.112 | 0.112 | 73.7 | 1.50 | 0.28 | 9.4 | 3.0 |
| | `FH-HetKG-ScoreTail` (H2b) | 0.00000 | 0.000 | 1.000 | -0.00273 | — | — | 68.4 | 1.20 | 0.23 | 14.4 | 2.4 |
| | **`SHetKG` (Parent v2)** | **0.00568** | **0.216** | **0.440** | -0.00080 | 0.071 | 0.073 | 167.8 | — | — | 20.6 | — |
| | `MORBO-c` / `SAASBO` / `BoTorch` | 0.00461 / 0.00439 / 0.00351 | — | 0.54 / 0.71 / 0.67 | +0.0021 / -0.0003 / -0.0024 | — | — | — | — | — | — | — |
| **Microgrid-BESS-24 B=500** | `FH-HetKG` (H2a) | 0.00443 | 0.169 | 0.414 | 0.00191 | 0.081 | 0.081 | 303.6 | 1.60 | 0.28 | 14.0 | 5.6 |
| | `FH-HetKG-ScoreTail` (H2b) | 0.00000 | 0.000 | 1.000 | -0.00693 | — | — | 204.8 | 1.20 | 0.23 | 30.6 | 2.0 |
| | `FH-HetKG-Hom` | 0.00779 | 0.297 | 0.400 | 0.00521 | 0.051 | 0.058 | 197.1 | 0.00 | 0.18 | 1.6 | 1.0 |
| | **`SHetKG` (Parent v2)** | **0.01310** | **0.498** | **0.153** | **0.00808** | 0.054 | 0.058 | 226.9 | — | — | 31.4 | — |
| **Microgrid-BESS-24 B=800** | `FH-HetKG` (H2a) | 0.00558 | 0.212 | 0.422 | 0.00373 | 0.066 | 0.069 | 636.0 | 1.70 | 0.37 | 15.2 | 6.8 |
| | `FH-HetKG-ScoreTail` (H2b) | 0.00421 | 0.160 | 0.718 | 0.00219 | 0.055 | 0.059 | 282.2 | 1.40 | 0.35 | 55.8 | 3.2 |
| | `FH-HetKG-Hom` | 0.00735 | 0.280 | 0.222 | 0.00134 | 0.053 | 0.056 | 212.3 | 0.00 | 0.26 | 2.4 | 2.8 |
| | `FH-HetKG-Gauss` | 0.00427 | 0.162 | 0.824 | 0.00147 | 0.061 | 0.062 | 370.1 | 2.00 | 0.38 | 13.2 | 9.4 |
| | `FH-HetKG-FixedStage` | 0.00407 | 0.155 | 0.553 | -0.00023 | 0.067 | 0.069 | 595.3 | 1.80 | 0.47 | 80.0 | 4.0 |
| | **`SHetKG` (Parent v2)** | **0.01714** | **0.653** | **0.040** | **0.01141** | **0.038** | **0.039** | 683.4 | — | — | **55.2** | — |
| | `BoTorch-qLogNEHVI` | 0.00985 | 0.375 | 0.410 | 0.00502 | 0.051 | 0.054 | 1347.1 | — | — | — | — |
| | `SK-MOO-MOCBA` / `hetGP` / `MORBO` / `SAASBO` | 0.00635 / 0.00510 / 0.00506 / 0.00267 | — | 0.44 / 0.67 / 0.67 / 0.74 | — | — | — | — | — | — | — | — |

#### B. Synthetic Suite Highlights (`Het-RZDT2`, `HD-Nonlin-20`, `HD-Skewed-20`, `HD-Spectral-30`, `Homo-Null-20`)

| Problem / Budget | `FH-HetKG` (H2a) | `ScoreTail` (H2b) | `Gauss` (No Tail) | `Hom` | `Myopic` | `FixedStage` | `NoBasis` | `SHetKG` (v2) | Best External |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Het-RZDT2 B=300** | 0.9150 (CVR 0.022) | 0.9156 (0.022) | 0.9122 (0.051) | **0.9925** (0.169) | 0.8292 (0.006) | 0.8282 (0.000) | — | 0.8313 (0.007) | SAASBO 0.9306 (0.147) |
| **Het-RZDT2 B=500** | 0.9139 (CVR 0.008) | 0.8310 (0.000) | 0.9127 (0.094) | **0.9907** (0.058) | 0.8329 (0.000) | 0.9151 (0.031) | — | 0.9122 (0.009) | SAASBO 0.9254 (0.091) |
| **Het-RZDT2 B=800** | **0.9961 (CVR 0.014, U=0.5392)** | 0.9739 (0.014) | 0.9938 (0.043) | 0.9924 (0.072) | 0.7511 (0.000) | 0.9936 (0.104) | — | 0.9125 (0.008) | SAASBO 0.9245 (0.107) |
| **HD-Nonlin-20 B=300** | **0.9805** (CVR 0.085) | 0.9805 (0.085) | 0.9757 (0.060) | 0.9830 (0.049) | 0.9685 (0.036) | 0.9578 (0.045) | — | 0.9774 (0.011) | hetGP 0.9542 (0.015) |
| **HD-Nonlin-20 B=500** | 0.9865 (CVR 0.024) | 0.9846 (0.012) | **0.9919** (0.030) | 0.9854 (0.073) | 0.9828 (0.023) | **0.9920** (0.011) | — | 0.9862 (0.008) | BoTorch 0.9601 (0.035) |
| **HD-Skewed-20 B=300** | 0.9319 (CVR **0.198**) | 0.9322 (0.147) | **0.9607 (0.113)** | 0.9002 (0.099) | 0.9500 (0.092) | 0.9429 (0.079) | — | 0.9472 (0.053) | BoTorch 0.8985 (0.098) |
| **HD-Skewed-20 B=500** | 0.9408 (CVR **0.211**) | 0.9512 (0.192) | **0.9732 (0.073)** | 0.9120 (0.144) | 0.9722 (0.063) | 0.9815 (0.036) | — | 0.9602 (0.060) | BoTorch 0.9295 (0.059) |
| **HD-Spectral-30 B=300** | 0.8881 (CVR 0.053) | 0.8498 (0.042) | 0.9161 (0.030) | 0.8457 (0.014) | 0.9292 (0.031) | 0.8817 (0.015) | 0.9243 (0.049) | **0.9447 (0.006)** | BoTorch 0.9004 (0.048) |
| **HD-Spectral-30 B=500** | 0.9055 (CVR 0.044) | 0.8960 (0.053) | 0.9267 (0.026) | 0.8653 (0.005) | 0.9447 (0.016) | 0.9483 (0.005) | 0.9375 (0.029) | **0.9579 (0.009)** | BoTorch 0.9196 (0.029) |
| **Homo-Null-20 B=300** | 0.9326 (CVR **0.082**, $\tau_3$=0) | 0.9358 (0.028) | **0.9483 (0.012)** | 0.9326 (0.082) | 0.9309 (0.030) | 0.8954 (0.024) | — | 0.9434 (0.066) | BoTorch 0.9346 (0.084) |
| **Homo-Null-20 B=500** | 0.9342 (CVR **0.062**, $\tau_3$=0) | 0.9513 (0.102) | **0.9616 (0.044)** | 0.9342 (0.062) | 0.9349 (0.022) | 0.9481 (0.056) | — | 0.9504 (0.030) | BoTorch 0.9486 (0.036) |

---

## 4. Forensic Root-Cause Diagnostics (Exact Code & Telemetry Findings)

Local per-seed and internal diagnostic runs (`s_hetmoo_v3` vs `s_hetmoo_v2`) identified **five concrete, interacting structural causes** of `v3.0`'s failures while confirming that **Component 3's finite-horizon deferral is a genuine breakthrough on `Het-RZDT2`**:

1. **Root Cause 1 — Operational 24D Search & Basis Instability (`optimizer_v3.py` vs `optimizer_v2.py`)**:
   - On `Microgrid-BESS-24 B=800`, **ALL SEVEN** `v3` variants (`FH-HetKG`, `Hom`, `Gauss`, `Myopic`, `FixedStage`, `Unrep`, `ScoreTail`) scored `HV = 0.004–0.007`, while `SHetKG` (`v2`) scored **`0.01714` (CVR `0.040`, 5/5 seeds positive!)**.
   - On `ED-Staff-24 B=800`, per-seed `FH-HetKG` results show the exact correlation: seed `102` kept spectral basis (`bas = 0.81`) and hit **`HV = 0.7064`** (beating every seed of `SHetKG` and `BoTorch`!), whereas seeds `100` and `103` flipped back to `box` (`bas = 0.26`) and collapsed to **`0.281 / 0.290`**, and `FH-HetKG-NoBasis` collapsed to `0.186`!
   - Exact structural omissions in `v3`:
     - **No smooth low-frequency Sobol initialization** for $d \ge 16$ (`Microgrid-BESS-24` had `n_adm = 0` at $B=180$!).
     - **No dynamic reference padding (`allow_dynamic_ref`)** when feasible points exist outside `hv_ref = (1.30, 1.15)` -> `compute_ehvi_2d` returns `0.0` everywhere, forcing `v3` into blind EFI ignoring objectives.
     - **Weak candidate search**: `n_candidates = 1000`, single-scale mutation, **zero 1-step coordinate/spectral local polish**, zero ARD-active slice jumps, zero collective shift moves, AND `JointHetGP.fit` uses only `maxiter=12` for 27–33 ARD parameters without isotropic warm-start!
     - **Continuous basis flip-flopping (`_refit` competes `box` vs `spectral` up to $B=800$)** instead of locking the basis cleanly early, resetting `tail = None` and destabilizing candidate moves (`bas_rate = 0.15–0.56` on ED & Microgrid).

2. **Root Cause 2 — Anti-Sparsity Log-Normal Prior Bug in `joint_hetgp.py:249` Killed `tau_eta3` on `ED-Staff-24`**:
   - `joint_hetgp.py:249` computes `spread = np.log(psi[psi > 0] / np.sqrt(6/d)); screen = 0.5 * sum((spread/2)**2)`.
   - When 24D `ED-Staff-24` has sparse variance relevance (`psi_j << sqrt(6/24)` on inactive dimensions), `log(psi_j / 0.5)` is large negative, imposing a massive penalty (`screen` up to `5–40 nats`) **for being sparse** — forcing `tau_eta3 = 0.00` on **10/10 runs** of `ED-Staff-24` at $B=500$ and $B=800$!

3. **Root Cause 3 — `tail_gp.py` Negative Optimistic Bias & Prior-Variance Pollution (`HD-Skewed-20`, `Homo-Null-20`, `HD-Spectral-30`)**:
   - Direct local probe (`B=180, s100`) revealed:
     - On **`HD-Skewed-20`**: `tail weights = [0.866, 0.082, 0.052]`, **`delta = [-0.021, -0.013, -0.006]` (NEGATIVE!)**, `v_delta = 0.005–0.020`!
     - On **`Homo-Null-20`**: `tail weights = [0.877, 0.077, 0.046]`, `delta = [-0.017, -0.010, +0.013]`, `v_delta = 0.005–0.028`!
   - Why? Under sparse binary observations (`E_i = 0` at 95%+ of feasible exploration points) with a wide unconstrained symmetric prior $\sigma_0^2 = 1, \tau_\delta^2 = 1$: (a) the unconstrained probit pulls $\delta < 0$ (optimistically claiming lighter-than-Gaussian tails!) causing `CVR = 0.211` on `HD-Skewed-20` vs `0.073` for `Gauss` and `CVR = 0.082` on `Homo-Null-20` vs `0.012` for `Gauss`; (b) the huge prior scale (`1.0` and `2.0` probit variance) creates a steep Laplace Occam penalty that keeps `p_null ≈ 0.87` even on strongly skewed `HD-Skewed-20` and `ED-Staff-24`, while still leaking non-zero `v_delta` that distorts `q_feas`!
   - Meanwhile **H2b (`ScoreTail`)** fixed `ED-Staff-24` CVR (`0.196 -> 0.063`) **but collapsed `Microgrid-BESS-24` (`HV = 0.000` at $B=300, 500$)** because Microgrid's inverter droop clamping makes a global positive one-sided residual excess shift over-penalize clamped feasible designs!

4. **Root Cause 4 — Horizon-Allocation Mismatch & Under-Certification on Noisy Operational Fronts**:
   - **What Worked Spectacularly**: On `Het-RZDT2 B=800`, finite-horizon deferral cut replications from `355` (`SHetKG`) and `298` (`Myopic`) down to `40.6` and achieved **`HV = 0.9961` (`5/5` seeds, `CVR = 0.014`, `U = 0.5392`)**.
   - **What Failed**:
     - On `ED-Staff-24 B=800`, `FH-HetKG` allocated only **`6.0` replications** (and `15.2` on `Microgrid-BESS-24`, where `CVR = 0.422` vs `SHetKG`'s `55.2` reps & `CVR = 0.040`)!
     - Why? (a) During $H > N_{\mathrm{cert}}$, comparing 1-step `KG_rep(b=1)` against infinite-horizon `EHVI * P_feas` (`b = \infty`) suppresses replications to near-zero; (b) `compute_certification_demand` cuts off each site's demand when single-step `marginal KG_rep(b) < 1e-3 * hv_scale` — which fires prematurely when $\Delta \mathrm{HV}_i$ is partitioned across 10–15 frontier points, or when `tau_eta3 = 0` underestimates noise uncertainty, or when `Microgrid` has `n_admitted = 0` (`active` set too small!).
     - Even on `Homo-Null-20`, `srep = 5.8–7.8` left `CVR = 6.2–8.2%` (`SHetKG` used `29–64` reps and got `CVR = 3.0%`).

5. **Root Cause 5 — Wall-Clock Overhead (`423.7 s` at $B=800$ vs `< 300 s` Target)**:
   - `optimizer_v3.py:275` runs full $O(m^3)$ `laplace_variance` Newton-REML inside `recondition` on **every single step** (`3 × 800 = 2,400` cubic solves/run!), AND on unreplicated `ED-Staff-24` (`FH-HetKG-Unrep`) $n_i = 1, m \approx 440\text{--}800$ triggered repeated damped-LM refinement. Reconditioning the smooth variance GP only at refit cadence / replication events while keeping exact $O(m^2)$ rank-1 Cholesky updates for the mean GP will cut $B=800$ wall time by ~5×!

---

## 5. Questions for ChatGPT Web `6.3 Astra Pro` (Constructive Architectural Synthesis)

We have NOT touched blind confirmation split `300..319` and will NOT micro-patch blindly. Please review our commit `11a95fc` (`https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`), our `ROADMAP.md`, and the 1,127-run dev matrix above, and provide:

1. **Root-Cause Verification & Compromise Critique**: Do our 5 root causes completely explain why `FH-HetKG` (`v3.0`) simultaneously shattered `Het-RZDT2` (`0.9961` at $B=800$) yet lost heavily to parent `SHetKG` on `ED-Staff-24`, `Microgrid-BESS-24`, `HD-Spectral-30`, `HD-Skewed-20`, and `Homo-Null-20`? Are there any hidden mathematical flaws we missed in `joint_hetgp.py`, `tail_gp.py`, `fh_chv_kg.py`, or `optimizer_v3.py`?
2. **Propose ≥ 2 Concrete, Lean, *Operations Research*-Grade Solution Paths** (NO reverting to `v2`'s 3,807-LOC / 15-heuristic kitchen sink! We want a **single clean, unified, mathematically provable framework** with sharp Theorems 1–4 that decisively passes ALL 5 gates G1–G5 on `100..104` BEFORE touching `300..319`):
   - **Specifically address all 4 coupled design choices**:
     1. *Variance GP Prior & Occam Shrinkage* (`joint_hetgp.py`): How to replace the broken isotropic log-normal `screen` penalty so 24D sparse heteroscedasticity (`ED-Staff-24`) activates reliably while `Homo-Null-20` still collapses cleanly to $\tau_\eta = 0$, AND how to avoid per-step $O(m^3)$ `laplace_variance` blowup (`< 150 s` at $B=800$)?
     2. *Principled Non-Gaussian Tail Calibration* (`tail_gp.py`): Why did BOTH H2a (`pure_binomial`, optimistic negative shift on `HD-Skewed-20`) AND H2b (`ScoreTail`, collapsed `Microgrid-BESS-24`) fail? What is the mathematically cleanest, single-model tail formulation (e.g., nonnegative/skew-aware or continuous+binary quantile-calibrated probit GP, or smaller multi-scale prior without polluting `v_delta` on Gaussian nulls) that strictly beats `Gauss` on BOTH right-skewed (`HD-Skewed-20`, `ED-Staff-24`) AND clamped (`Microgrid-BESS-24`) constraints while achieving `CVR <= 1%` on `Homo-Null-20`?
     3. *Finite-Horizon Deferral & Certification Allocation* (`fh_chv_kg.py`): How to preserve `Het-RZDT2`'s `99.6%` multi-island breakthrough (and eliminate the 1/5 seed miss at $B=300, 500$!) while properly certifying noisy operational fronts (`ED-Staff-24`, `Microgrid-BESS-24`) and keeping `Homo-Null-20` `CVR <= 1%` — without falling back to arbitrary fixed stages or mid-run over-replication?
     4. *High-Dimensional Discrete Search, Basis Stability & Mean-GP Optimization* (`optimizer_v3.py`): What is the minimal, mathematically clean discrete candidate/polish & basis-locking design so `FH-HetKG` beats `SHetKG`, `BoTorch`, and `SAASBO` on BOTH 24D operational cases AND `HD-Spectral-30` (without `NoBasis` or `Unrep` inversion)?
3. **Dual-Model Convergence Declaration**: Tag concrete issues (`P0`/`P1`/`P2`), state `new_direction_proposed`, `disagreement_status`, `goal_achieved: no`, and `verdict: needs_targeted_fix` or `strategic_fork`.
