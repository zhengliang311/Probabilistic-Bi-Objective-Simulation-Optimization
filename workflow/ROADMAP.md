# Research Roadmap: Lean Finite-Horizon Heteroscedastic Multi-Objective Knowledge Gradient (`FH-HetKG` v4 — Route A) for *Operations Research*

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Precursor Snapshots: `c682a03` (`OR-v14` `SHetKG`, 6,560-run results on `200..219`), `cb47fc5` (full local archive snapshot), `aeff15a` (`FH-HetKG` v3.0 dev pilot archive).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [workflow/03_diagnosis/batch_002_dev_pilot_100_104/05_plan_fidelity_and_integrity_audit.md](03_diagnosis/batch_002_dev_pilot_100_104/05_plan_fidelity_and_integrity_audit.md)
  - [workflow/03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md)
  - **Unpublished Precursor Exclusion Rule**: Tan's unpublished Word drafts (`Section1and2/3and4/5and6(20221021)-Tan.docx`) are strictly internal writing/style reference only; ZERO citations, comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), or experimental results from them may enter the final manuscript or Electronic Companion.
- **Frozen Benchmarks, Operational Simulators & External Comparators (100% Untouched — ZERO Edits Permitted)**:
  - Synthetic 10-problem suite (`s_hetmoo_2026/benchmarks/synthetic_suite.py`): `Het-RZDT1` ($d=5$), `Het-RZDT2` ($d=5$, disconnected two-island feasible PF), `Het-RZDT5-Smooth` ($d=5$), `HD-Sparse-20`, `HD-Sparse-50`, `HD-Nonlin-20`, `HD-Spectral-30` (DCT-ordered), `HD-Spectral-30-Permuted` (anti-overfit permutation control), `HD-Skewed-20` (non-Gaussian right-skewed constraint), `Homo-Null-20` (homoscedastic null control).
  - Real 24D operational simulators:
    - `ED-Staff-24` (`s_hetmoo_2026/engineering_cases/ed_staffing_24.py`): 24-hour Emergency Department nurse/physician shift staffing discrete-event queueing simulator ($\tau=0.75$ hr p90 wait, $\alpha=0.05$, nonlinear congestion heteroscedasticity & right-skewed wait times).
    - `Microgrid-BESS-24` (`s_hetmoo_2026/engineering_cases/microgrid_bess_24.py`): 24-hour commercial microgrid battery dispatch simulator ($\tau=3.65$ MW feeder peak, $\alpha=0.05$, CAISO 2024 price spikes + 3.10 MW inverter droop clamping).
  - Five faithful published external comparators (`s_hetmoo_2026/baselines/sota_baselines.py` — NEVER simplify or modify!):
    1. `BoTorch-qLogNEHVI` (Daulton et al. 2021, *NeurIPS* `arXiv:2105.08195`; Ament et al. 2023, *NeurIPS* `arXiv:2310.20708`).
    2. `MORBO-c` (Daulton et al. 2022, *NeurIPS* `arXiv:2106.12639`).
    3. `SAASBO-cMOO` (Eriksson & Jankowiak 2021, *UAI* `arXiv:2103.00349`).
    4. `hetGP-cParEGO` (Binois, Gramacy & Ludkovski 2018, *JCGS* `arXiv:1611.05902`).
    5. `SK-MOO-MOCBA` (Ankenman, Nelson & Staum 2010, *Operations Research* `doi:10.1287/opre.1090.0754`; Lee et al. 2010, *IIE Trans.*).
  - Prior-version parent baseline (`s_hetmoo_2026/s_hetmoo_v2/`): frozen `SHetKG` (`OR-v14`, commit `c682a03`).
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes: `slurm_node001` through `slurm_node006` (routing via `scheduleurm-311linux`, shared `/home/zhengliang01/scheduleurm_work/.slurm_leases` broker, task venv `/home/zhengliang01/shetmoo_venv/bin/python`).
  - **Hard Rule**: Dispatch ALL HPC compute tasks strictly to `slurm_node001..slurm_node006` via `scheduleurm` Slurm leases; NEVER use direct sudo/non-slurm `node001..007`; aggregate remotely and pull compact summaries only.

---

## 2. Scientific Problem & Upgraded Lean Architecture (`FH-HetKG` v4 — Route A Flagship + Route B-Obs Challenger)

### Core *Operations Research* Thesis
Build a lean, unified, mathematically airtight finite-horizon probabilistic bi-objective simulation optimization framework whose flagship contribution links **overlapping two-dimensional frontier utility**, **unified threshold-consistent heteroscedastic inference**, and **finite-budget whole-block certification capacity** (quantifying exact order advantage $D - I$ between exploring first vs replicating first):

1. **Pillar 1 — Sparse Spike-and-Slab Heteroscedastic GP with Prequential Selection & Rank-$r$ Online Conditioning (`joint_hetgp.py`)**:
   - Exact $t \to m$ sufficient-statistic Woodbury REML ($n_i, \bar{y}_{i,k}, \mathrm{SSE}_{i,k}$) with structured Additive+ARD Matérn-5/2 mean GP and spike-and-slab log-variance field $\eta_k(x) = a_k + I_k \tau_k u_k(x)$ retaining **common-scale uncertainty in $a_k$ even when $I_k = 0$** (resolving `Homo-Null-20` under-calibrated CVR).
   - Sparse additive-plus-interaction Matérn variance covariance $K_\eta(z, z') = \frac12 \sum_j w_j k_{5/2}(|z_j - z_j'|/\ell) + \frac12 k_{5/2}(\sqrt{\sum_j w_j (z_j - z_j')^2}/\ell)$ with normalized sparse relevance weights $w_j$ (**ZERO divergent log-normal penalty against small $\psi_j$**!).
   - Paired **prequential one-step predictive log-score** $D_t = \sum_{s > t_0}^t \log[\hat{p}_{1, s-1}(Y_s\mid x_s)/\hat{p}_{0, s-1}(Y_s\mid x_s)]$ discriminating heteroscedastic field vs common scale (`Homo-Null-20` automatically turns off the field while `ED-Staff-24` and `Microgrid-BESS-24` activate reliably!).
   - Fast nested pivoted-Cholesky inducing features ($r = \min(m, 96)$ mean with FITC site residual $d_i = K_{ii} - b_i^\top b_i$; $r_v = \min(m, 32)$ variance/tail) with **$O(r^2)$ rank-1 online conditioning** and geometric epoch global rebuilds -> targets **`< 120 s` mean wall time at `B=800`** (beating G4's `< 178.5 s` / `4×` requirement!).

2. **Pillar 2 — Unified Single-Likelihood Non-Gaussian Tail Calibration (`tail_likelihood.py`) — Clean 1-Switch Competing Hypotheses**:
   - **Route A2 (Flagship — Normalized Signed Threshold-Tilt Likelihood)**:
     $$f(y \mid x) = \phi_\sigma(y - \mu)\frac{\Phi(s g)}{\Phi(s z)}, \qquad z = \frac{\mu - \tau}{\sigma},\quad s = 2\mathbf{1}\{y > \tau\} - 1,\quad g = z + I_\delta\bigl[a + (e^\kappa - 1)(z - z_\alpha) + u_\delta(x)\bigr]$$
     - Exact density integral `1`, exact exceedance probability $p(x) = \Phi(g(x))$, exact sufficient statistics $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$, exact Gaussian null when $I_\delta = 0$, sign-reversing boundary calibration via $(e^\kappa - 1)(z - z_\alpha)$ (handles BOTH right-skewed `HD-Skewed-20` / `ED-Staff-24` AND clamped `Microgrid-BESS-24`!), single coherent Fisher information $J$ (zero double-counting!), and exact component-wise probability averaging over $I_\delta \in \{0, 1\}$.
   - **Route B1 (1-Switch Competing Challenger — Ordered Interval Probit Likelihood, `FH-HetKG-Ord`)**:
     - Identical variance GP, basis lock, candidate generator, block-DP allocator, and terminal Two-Cover DP — swapping ONLY the constraint observation likelihood to ordered interval probabilities $P_j = \Phi(H_j) - \Phi(H_{j-1})$ across fixed prefix-frozen quantiles including $\tau$ (testing whether coarsened within-side flexibility beats continuous magnitude retention on clamped `Microgrid-BESS-24`!).

3. **Pillar 3 — Exact Two-Cover Terminal Utility DP & Whole-Block Certification-Capacity Allocator (`block_allocation.py`)**:
   - **Exact Two-Cover Terminal Set Optimizer (Replaces False Global $1-\beta$ Filter)**:
     - Optimizes the provable two-cover lower bound of exact expected $U_\beta(S)$ via $O(K^3)$ pair-state dynamic programming over shortlisted designs (retaining high-confidence backups like `(0.20, 0.20)` with $\pi=1.0$ over fragile dominators `(0.10, 0.10)` with $\pi=0.76$!) and computes the exact companion upper bound certifying the optimality gap $B_2(S^*)$.
     - Tests both pure Two-Cover $E[U_\beta(S)]$ maximization (`FH-HetKG`) AND internal reporting-risk cap $\frac{1}{|S|}\sum_{i\in S}(1-\pi_i) \le 0.01$ (`FH-HetKG-Risk01`, keeping safest fallback when empty and logging abstention rate).
   - **Whole-Block Certification-Capacity Knapsack DP (Replaces Broken Prefix Demand & `H <= 8` Switch)**:
     - Evaluates matched finite-horizon $b$-draw curves $K_i(b)$ (existing sites) and $E_x(b)$ (new openings, with matched $b$-draw objective displacement $\tilde{\sigma}_k(b) = V_k/\sqrt{V_k + \nu_k/b}$ and coherent Fisher resolution $\rho_b$!) over dyadic block grid $\mathcal{B} = \{0, 1, 2, 4, \dots, 2^{\lfloor \log_2 H \rfloor}, H\}$.
     - Computes exact frozen certification value curve $F_j(h) = \max_{b \in \mathcal{B},\, b \le h}\{F_{j-1}(h - b) + K_j(b)\}$ in $O((kH + M)\log H)$ time.
     - Opens a new design $x$ **iff** $\max_{x, b \le H} [E_x(b) - (F_k(H) - F_k(H - b))] > 0$; otherwise replicates the site with largest block exclusion loss. Automatically captures S-curve 4–8 draw operational certification blocks (`ED-Staff-24`, `Microgrid-BESS-24`) while preserving `Het-RZDT2`'s multi-island discovery!

4. **Pillar 4 — Minimal Principled 24D/30D Search, Basis Lock & Temporary Reference (`optimizer_v3.py`)**:
   - Interleaved box + smooth low-frequency DCT-II Sobol initialization (preserving a pure box stream in every dimension).
   - Single **predictive-log-score basis lock** after $2 m_0$ prefix evaluations (tied-range -> regularized ARD warm-start; zero flip-flopping).
   - Projected two-frame coordinate-line moves ($e_j$ and $Q^\top e_j$) with guaranteed nonzero lattice step $|a| > 1/(2\|Wv\|_\infty)$ + 1 local polish pass (eliminates spectral rounding collisions).
   - Temporary search reference $r^a_j = \max(1, \hat{f}_j(x_a) + s_j)$ ONLY when no eligible in-box design exists; terminal utility and evaluation always use frozen $(1, 1)$.

### 2.5 Negative-Result Memory (Falsified in Round 2 `v3.0`, Never Repeat)
- **Archived Failure #1 (`prefix_cert_demand`)**: Prefix stopping `marginal >= eps_cert` returns `N_cert = 0` on S-curve blocks worth `0.0773` -> starved `ED-Staff-24` (`srep = 6`) and `Microgrid-BESS-24` (`srep = 15`).
- **Archived Failure #2 (`global_threshold_admission`)**: Greedy Pareto filtering of $P_{\mathrm{feas}} \ge 0.75$ loses 95% expected $U_\beta$ (`0.0324` vs `0.64`) on risky dominator vs safe backup.
- **Archived Failure #3 (`lognormal_variance_screen`)**: `0.5 * sum((log(psi / sqrt(6/d))/2)^2)` diverges as $\psi_j \to 0^+$, costing `~29 nats` at $d=24$ and collapsing `tau_eta3 = 0` on 10/10 `ED-Staff-24` runs.
- **Archived Failure #4 (`uncoupled_probit_tail_H2a_and_global_excess_H2b`)**: Sign-reversal failure on `HD-Skewed-20`, double-counted Fisher info, and `Microgrid` collapse under global positive excess shift.

---

## 3. Strict Dev / Confirmation Isolation & Hard Go/No-Go Acceptance Gates (Unchanged!)

- **Dev Split (Design & Hypothesis Selection ONLY)**: Seeds **`100..104`** (5 seeds).
- **Inspected Legacy Split (NEVER Reused as Untouched!)**: Seeds `200..219`.
- **Frozen Blind Confirmation Split (Touched ONCE After SHA-256 Freeze + Tier-1 & Tier-2 Audits!)**: Brand-new untouched seeds **`300..319`** (20 seeds).

### Stage-2 Dev Hard Go/No-Go Gates (Evaluated on Same Frozen `HEAD`, Dev Seeds `100..104`)
1. **G1 (Operational Dominance)**: On `ED-Staff-24` and `Microgrid-BESS-24` ($B=300, 500, 800$), beat BOTH parent `SHetKG` AND `FH-HetKG-FixedStage` in $U_\beta$ and CVR with matching/higher OOS HV, AND beat all 5 external baselines at $B=800$.
2. **G2 (`Het-RZDT2` Multi-Island Recovery)**: Exceed `92%` HV at $B=300, 500, 800$ and beat `SAASBO-cMOO`, parent `SHetKG`, AND `FH-HetKG-Hom`.
3. **G3 (Zero Ablation Inversion & Null Control)**: Zero joint HV–$U_\beta$ ablation inversions across all 7 benchmarks (`Hom`, `Gauss`, `Unrep`, `FixedStage`, `NoBasis`), strict HV & CVR advantage over `Gauss` on `HD-Skewed-20`, `ED-Staff-24`, `Microgrid-BESS-24`, and `Homo-Null-20` `< 1%` HV gap vs `Hom` with `CVR <= 1%`.
4. **G4 (Lean Complexity & Speed)**: Mean `B=800` wall time `< 150 s` (and strictly `< 300 s` & `>= 4×` faster than `SHetKG`'s `714 s`, i.e., `< 178.5 s`).
5. **G5 (Zero Cheating & Rigorous Theory Alignment)**: 100% complete receipts + independent `read-only` Codex forensic audit + ChatGPT Web `6.3 Astra Pro` Tier-2 sign-off BEFORE touching `300..319`.

---

## 4. Target *Operations Research* Theory & Publication Plan (Upgraded per Tier-W Review)
1. **Theorem 1 (Exact Compression & Finite-Sample RKHS Confidence Bounds)**: Exact $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$ sufficient-statistic likelihood under the normalized threshold-tilt observation law + fixed-feature / prefix-locked self-normalized RKHS confidence bounds scaling with effective information gain $\gamma_t$ and explicit approximation error.
2. **Theorem 2 (Exact 2D Set-Coverage Utility Identity & Two-Cover Optimality Certificate)**: Exact expected-$U_\beta(S)$ strip-coverage identity under arbitrary correlated feasibility events + computable two-cover lower/upper bounds via $O(K^3)$ pair-state DP with explicit optimality gap $B_2(S^*)$ + isolated-cell $\Phi_2$ option value.
3. **Theorem 3 (Flagship OR Contribution — Deferral-vs-Information Order Advantage $D - I$ & Whole-Block Capacity Optimality)**: Exact order-advantage decomposition $V_{\text{explore first}} - V_{\text{replicate first}} = D - I$ quantifying both obsolescence-avoidance deferral value $D = (E|X| - |EX|)/2 \ge 0$ and early-probe exploration-redirection value $I \ge 0$ (explaining empirically why deferral dominates on disconnected `Het-RZDT2` while operational coupling demands capacity-priced blocks), plus exact whole-block certification-capacity knapsack optimality on the frozen separable subproblem.
4. **Theorem 4 (Almost-Sure Finite-Lattice Recovery & Finite-Budget Loss Decomposition)**: Almost-sure Pareto recovery under $O(\sqrt{B})$ full-support audit draws and shrinking empirical-neighborhood consistency safeguard + exact telescoping 6-term finite-budget HV loss decomposition ($R_{\rm miss} + R_{\rm cert} + 2(L_1+L_2)e + R_{\rm util} + R_{\rm solve} + R_{\rm bad}$).
5. **Manuscript & EC**: Upon `code_stage_complete` + blind `300..319` confirmation, hand off to `paper-writing-relay` anchored to *Operations Research* exemplars in `E:\从Dell移动到X1\OR-JOC文献`.
