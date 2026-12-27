# Research Roadmap: Lean Finite-Horizon Heteroscedastic Multi-Objective Knowledge Gradient (`FH-HetKG` v6 — Single-Probe Adaptive Integer Portfolio) for *Operations Research*

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Precursor Snapshots: `c682a03` (`OR-v14` `SHetKG`, 6,560-run results on `200..219`), `cb47fc5` (full local archive snapshot), `aeff15a` (`FH-HetKG` v3.0 dev pilot archive), `5a19d11` (`FH-HetKG` v4 build `4b15295` + 1,215/1,215 dev pilot archive), `d6aa563` (`FH-HetKG` v5 build `9303d08` + 1,215/1,215 dev pilot archive).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [workflow/03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md)
  - **Unpublished Precursor Exclusion Rule**: Tan's unpublished Word drafts (`Section1and2/3and4/5and6(20221021)-Tan.docx`) are strictly internal writing/style reference only; ZERO citations, comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), or experimental results from them may enter the final manuscript or Electronic Companion.
- **Frozen Benchmarks, Operational Simulators & External Comparators (100% Untouched — ZERO Edits Permitted)**:
  - Synthetic 10-problem suite (`s_hetmoo_2026/benchmarks/synthetic_suite.py`): `Het-RZDT1` ($d=5$), `Het-RZDT2` ($d=5$, disconnected two-island feasible PF), `Het-RZDT5-Smooth` ($d=5$), `HD-Sparse-20`, `HD-Sparse-50`, `HD-Nonlin-20`, `HD-Spectral-30` (DCT-ordered), `HD-Spectral-30-Permuted` (anti-overfit permutation control), `HD-Skewed-20` (non-Gaussian right-skewed constraint), `Homo-Null-20` (homoscedastic null control).
  - Real 24D operational simulators:
    - `ED-Staff-24` (`s_hetmoo_2026/engineering_cases/ed_staffing_24.py`): 24-hour Emergency Department staffing discrete-event queueing simulator ($\tau=\log(0.80)$, $\alpha=0.05$).
    - `Microgrid-BESS-24` (`s_hetmoo_2026/engineering_cases/microgrid_bess_24.py`): 24-hour commercial microgrid battery dispatch simulator ($\tau=3.65$ MW feeder peak, $\alpha=0.05$, 3.10 MW inverter droop plateau + CAISO price spikes).
  - Five faithful published external comparators (`s_hetmoo_2026/baselines/sota_baselines.py` — NEVER simplify or modify!):
    1. `BoTorch-qLogNEHVI` (Daulton et al. 2021, *NeurIPS* `arXiv:2105.08195`; Ament et al. 2023, *NeurIPS* `arXiv:2310.20708`).
    2. `MORBO-c` (Daulton et al. 2022, *NeurIPS* `arXiv:2106.12639`).
    3. `SAASBO-cMOO` (Eriksson & Jankowiak 2021, *UAI* `arXiv:2103.00349`).
    4. `hetGP-cParEGO` (Binois, Gramacy & Ludkovski 2018, *JCGS* `arXiv:1611.05902`).
    5. `SK-MOO-MOCBA` (Ankenman, Nelson & Staum 2010, *Operations Research* `doi:10.1287/opre.1090.0754`; Lee et al. 2010, *IIE Trans.*).
  - Prior-version parent baseline (`s_hetmoo_2026/s_hetmoo_v2/`): frozen `SHetKG` (`OR-v14`, commit `c682a03`). Archived dev versions (`s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`) and their cluster dirs also remain untouched.
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes: `slurm_node001` through `slurm_node006` (shared `/home/zhengliang01/scheduleurm_work/.slurm_leases` broker, task venv `/home/zhengliang01/shetmoo_venv/bin/python`).
  - **Hard Rule**: Dispatch ALL HPC compute tasks strictly to `slurm_node001..slurm_node006` via `scheduleurm` Slurm leases; NEVER use direct sudo/non-slurm `node001..007`; aggregate remotely and pull compact summaries only.

---

## 2. Scientific Problem & Lean v6 Architecture (`s_hetmoo_v6/` — Single-Probe Adaptive Integer Portfolio Flagship)

### Core *Operations Research* Thesis
Build ONE lean, unified, mathematically airtight finite-horizon probabilistic bi-objective simulation optimization framework centered on the **computable economic value of one adaptive decision within a hard integer capacity budget** ($Q^*(h) \ge F(h)$ with exact branchwise dual certificates and $V_{ER} - V_{RE} = D - I$ deferral analysis), linking **exact two-cover returned-path terminal frontier utility**, **independently scored single-law heteroscedastic threshold-tilt inference with coherent full-observation online sites**, and **symmetric physical-reference one-probe adaptive portfolio allocation**:

1. **Pillar 1 — Sparse-Trend + Uniform-Lattice Orthogonalized Low-Rank Variance GP & Tail-Neutral Basis Lock**:
   - Mean GP: Inducing-feature ($r \le 96$) ARD Matérn-5/2 + linear kernel with FITC site residuals, frozen pivot IDs and identical jitter convention carried from `fit_kernel` into final factorization (`P1-03`), projected KKT check $r_\infty = \|x - \Pi_{[l,u]}(x - \nabla f(x))\|_\infty$ with selective warm restart and qualified fallback logging.
   - **Variance Field**:
     $$h(x) = a + z_x^\top b + \tau_v \bigl[P_\ell(x) - (1, z_x^\top) C_\ell\bigr] u, \qquad \eta(x) = T(h(x))$$
     - $L_1$-sparse linear trend $z_x^\top b$ spanning ALL transformed coordinates + rank-24 Matérn-5/2 residual orthogonalized against `(1, z_x)` on a **fixed response-free uniform Sobol lattice measure** of size $2^{\lceil\log_2(4(d+1))\rceil}$ (rounded to lattice, deduplicated, rank-checked, independent of evaluator probes — eliminating 36-point near-degeneracy at $d=30$!).
     - Smooth safety link $T(h) = l + \mathrm{softplus}(h - l) - \mathrm{softplus}(h - u)$ ($l = \log 10^{-6}, u = \log 10^4$), fitted via residual-space REML (`-2 ell_R`).
   - **Tail-Neutral Extended Prefix Basis Lock**:
     - Leave-new-site-out Gaussian bounded CDF contest $D_{\rm basis} = \sum_{t_0 < t \le L} \mathbf{1}\{x_t \text{ new}\} \frac{1}{3} \sum_{k=1}^3 [C_k(F_{k,t-}^{\rm box}, Y_{kt}) - C_k(F_{k,t-}^{\rm DCT}, Y_{kt})]$ on first visits only, locked at $L = \min(\lfloor B/3 \rfloor, t_0 + 2 m_0)$ (`72` obs at Spectral `B=500`, `58` at `B=300`).
   - **Variance Null-vs-Slab Selection**: Bounded proper prequential CDF score comparing two independently conditioned Gaussian magnitude forecasts (null vs slab) on the identical data stream.

2. **Pillar 2 — Independently Scored One-Law Tail Switch (`D_t^{T-N}`) & Coherent Conditional Quadratic Sites (`P1-02`)**:
   - **Truly Independent Competitors**: Maintain 2 Gaussian constraint states (null & slab) + 1 independently conditioned joint-tilt state ($g = z_\alpha + a + e^{\kappa/2}(z - z_\alpha)$, zero-centered shrinkage) on the active variance track; all continue assimilating every observation (`<= v5` cost!).
   - **Predictable Single-Law Switch (`P0-01` Exact)**: $D_t^{T-N} = \sum_{s \le t}[S(F_{s-}^N, Y_s) - S(F_{s-}^T, Y_s)]$ on the common prefix-standardized grid (half-mass at $\tau$). Gaussian on tie / initial review; activate tilt at scheduled rebuilds iff $D_t^{T-N} > 0$. The ONE selected law drives $\pi$, physical variance, $J$, online updates, probe conditioning, and terminal predictions.
   - **Consistent Event & Admission Forecasts**: Conditional on $(h, \kappa)$ with conditional joint $(\mu, a)$ giving normal $g \sim \mathcal{N}(m_g, v_g)$:
     $$p_{\rm exc}^{\rm pred} = \mathbb{E}_{h,\kappa}\bigl[\Phi(m_g / \sqrt{1 + v_g})\bigr], \qquad \pi = \mathbb{E}_{h,\kappa}\bigl[\Phi((z_\alpha - m_g) / \sqrt{v_g})\bigr]$$
     preserving `P0-02` exact attenuation $D = 1 + r^2 v$ in every marginalized calculation.
   - **Coherent Full-Observation Conditional Quadratic Site (`P1-02` Closed)**:
     - $\ell = \log f_N(y; \mu, \sigma^2) + \log\Phi(sg) - \log\Phi(sz)$, exact gradient $u = \nabla \ell$ with $T'(h)$, exact conditional Fisher $J = J_{\rm within}^{(T')} + m(g)m(-g)\nabla g\nabla g^\top$.
     - Predictable site power $\gamma \in [0, 1]$ (default `1.0`, reduced predictably before seeing $y$ only if innovation conditioning requires it, priced identically in `observation_info`): $P_\gamma = (P^{-1} + \gamma A^\top J A)^{-1}$, $\Delta_\gamma = P_\gamma A^\top (\gamma u)$.
     - Atomic scratch-then-commit (including FITC cross terms & slopes); on numerical failure rollback atomically (`gamma = 0`), keep observation in sufficient statistics, force rebuild before next action, log `inference_exception_count`.

3. **Pillar 3 — Flagship Symmetric Physical-Reference One-Probe Adaptive Integer Portfolio (`Q_j(h)`) & Exact Two-Cover Returned-Path Terminal DP**:
   - **Strict Physical Reference `(1, 1)` Everywhere (ZERO Padded-HV Rewards!)**:
     - When $\mathcal{A} = \emptyset$, BOTH in-box incumbents AND uncertain out-of-box sites (openings and incumbents) compete symmetrically over $b = 1, \dots, h$ via exact prospective physical area $A_{jb} = \prod_{k=1}^2 [(1 - f_k)\Phi(t_k) + s_{kb}\phi(t_k)]$ times $M(q, \rho_b)$, evaluated with underflow-safe `log_ndtr` + `expm1`/Mills fallback, positive 1D tail integral for tiny $M$, and common log shift before capacity DP. Proposal parents when $\mathcal{A} = \emptyset$ use prospective physical gains / joint log entry probability (fallback to admissibility shortfall ONLY when all physical gains are zero).
   - **Single-Probe Adaptive Integer Portfolio (`Q_j(h)`)**:
     - Window $h = \min(8, \text{payable calls before next audit, lock, or terminal boundary})$.
     - Compute forward/backward prefix-suffix integer knapsack tables once in $O(Jh^2)$ for exact exclusion curves $F_{-j}(c)$ across $c = 0, \dots, h$ (top $h+1$ distinct jobs per duration suffice losslessly for single deletions).
     - For each candidate first probe $j$ (symmetric across openings and repeats; production candidate set = static portfolio funded jobs, at most 8, with logged omission bound $\max_{j \notin \mathcal{P}}(F_{-j}(h-1) + G_{jh}) - F(h)$):
       $$Q_j(h) = \mathbb{E}_Z \max_{1 \le b \le h}\bigl\{g_{jb}(Z) + F_{-j}(h - b)\bigr\} = \bar{W}_{b_0} + \mathbb{E}_Z\bigl[\max_{1 \le b \le h} W_b(Z) - W_{b_0}(Z)\bigr]$$
       using 3 positive Gauss-Hermite nodes per innovation coordinate $Z = (Z_1, Z_2, Z_g)$ on the nonnegative flexibility increment (analytic static control variate guarantees rare 8-draw island-2 options can NEVER be erased!).
     - Execute draw 1 of the winning job $j^*$, map realized $Y$ via the fixed pre-draw innovation map $Z$, choose exact $b^*(Z) = \arg\max_{1 \le b \le h}\{g_{j^*b}(Z) + F_{-j^*}(h - b)\}$ (ties to smaller $b$), commit remaining $b^*(Z) - 1$ draws without changing the frozen law, release $h - b^*(Z)$, and replan!
     - **Accounting**: Log per-decision reservation ($h$), realized probe, conditional commitment ($b^*$), released capacity ($h - b^*$), delivered draws ($= b^*$), and branchwise LP dual certificate ($h-1$ capacity + continuation row $D_{jk}$).
   - **Exact Returned-Path Two-Cover Terminal DP (`P1-06` Closed)**:
     - Evaluate `robust_returned` along the ACTUAL returned path $\widehat{S}$ (`two_cover_gap_frechet = max(0.0, hi - robust_returned)`), retaining $K_B = \max(48, \lceil\sqrt{B}\rceil)$, production shrinking empirical-neighborhood safeguard, and paid $O(\sqrt{B})$ audits.

4. **Pillar 4 — Clean Competing Hypotheses & Lean Search**:
   - Keep `n_candidates = 640`, 2-coordinate sparse oblique two-frame polish, physical-entry empty-front parents, and explicit lattice-exhaustion guard.
   - Competing 1-switch hypotheses evaluated on identical dev seeds `100..104`:
     - **`FH-HetKG-Commit`**: Identical v6 models, empty-front, and symmetric deletion-loss priority, with fixed commitment (no first-probe recourse).
     - **`FH-HetKG-AlwaysTilt`**: Identical v6 Full with always-on joint tilt (isolating independent `D^{T-N}` tail switching).
     - **`FH-HetKG-OptAnchor`**: Identical v6 Full selecting the existing 6 paid anchor duplicates via sequential integrated log-variance reduction $\Delta(x) = \frac{x^\top C M C x}{2 + x^\top C x}$ summed over both frames.
     - Standard 5 honest ablations: `FH-HetKG-Hom`, `FH-HetKG-Gauss`, `FH-HetKG-Unrep`, `FH-HetKG-FixedStage`, `FH-HetKG-NoBasis`.

### 2.5 Negative-Result Memory (Falsified in Rounds 2–7, Never Repeat)
1. Prefix-cutoff certification demand (`v3`).
2. Global greedy $P_{\mathrm{feas}} \ge 1-\beta$ Pareto admission (`v3`).
3. Isotropic log-normal variance screen penalty (`v3`).
4. Uncoupled Probit Tail GP (`H2a`) & global nonnegative excess shift (`H2b`) (`v3`).
5. Component-wise separately maximized mixture acquisition (`v4 _block_values`, Jensen `P0-01`).
6. Single-opening dyadic whole-block DP with `b=H` screening (`v4`, `H=127` cliff).
7. Padded-reference acquisition rewards (`v4`, `Microgrid pad=713/800`).
8. Hard 1% online reporting-risk cap (`FH-HetKG-Risk01`).
9. Fixed-`ell=0.4` one-shot score-energy variance kernel & unbounded cumulative log-score switch (`v4`).
10. Unconditional fresh-only prohibition on empty physical front (`v5` Route A, starved `Microgrid` 3–4/5 & `ED s=103`).
11. Asymmetric opening-always-preempts-repeat execution priority (`allocation_v5.py:279-293`).
12. Shared-state `D_tail` switch comparing tilted vs de-tilted same state (`+1.186` on pure Gaussian `HD-Spectral-30`).
13. Projecting 24 residual features onto 31 trend columns on 36 initial points (`ResidualMap` near-degeneracy).
14. Blanket removal of post-selection $L_1$ trend penalty (`FH_HetKG_v6_Spectral_Replay.py`).

---

## 3. Strict Dev / Confirmation Isolation & Hard Go/No-Go Acceptance Gates (Unchanged!)

- **Dev Split (Design & Hypothesis Selection ONLY)**: Seeds **`100..104`** (5 seeds).
- **Inspected Legacy Split (NEVER Reused as Untouched!)**: Seeds `200..219`.
- **Frozen Blind Confirmation Split (Touched ONCE After SHA-256 Freeze + Tier-1 & Tier-2 Audits!)**: Brand-new untouched seeds **`300..319`** (20 seeds).

### Stage-2 Dev Hard Go/No-Go Gates (Evaluated on Same Frozen `HEAD`, Dev Seeds `100..104`)
1. **G1 (Operational Dominance)**: On `ED-Staff-24` and `Microgrid-BESS-24` ($B=300, 500, 800$), beat BOTH parent `SHetKG` AND same-build `FixedStage` in $U_\beta$ and CVR with $\ge$ OOS HV, AND beat all 5 external baselines at $B=800$ (higher HV & $U_\beta$, no higher CVR) — 22/22 comparisons.
2. **G2 (`Het-RZDT2` Multi-Island Recovery)**: Exceed `92%` HV at $B=300, 500, 800$ and beat `SAASBO-cMOO`, parent `SHetKG`, AND same-build `Hom` (report `.95` and `.99` & two-island recovery counts).
3. **G3 (Zero Ablation Inversion, Null Control & Calibration)**: `0/73` joint HV–$U_\beta$ ablation inversions (`Hom`, `Gauss`, `Unrep`, `FixedStage`, `NoBasis`), strict HV & CVR advantage over honest same-build `Gauss` on 8/8 skewed/ops cells, `Homo-Null-20` `< 1%` HV gap vs `Hom` with `CVR <= 1%` at both budgets, 6/6 operational HV & $U_\beta$ wins vs `Hom`, and `HD-Spectral-30` physical `logvar3_rmse <= 0.35` (`B=300`) and `<= 0.33` (`B=500`).
4. **G4 (Lean Complexity & Speed)**: Historical gate `< 150 s` & `>= 4×` faster than `SHetKG` (`714.0 s`), PLUS tighter v6 pooled `B=800` engineering target `< 100 s`.
5. **G5 (Zero Cheating & Rigorous Theory Alignment)**: 100% complete receipts with per-decision reservation/commitment/release/delivery accounting + independent `read-only` Codex forensic audit + ChatGPT Web `6.3 Astra Pro` Tier-2 sign-off BEFORE touching `300..319`.

---

## 4. Target *Operations Research* Theory & Publication Plan (Updated for v6!)
1. **Theorem 1 (Exact Compression & Prefix-Locked RKHS Confidence Band)**: Exact $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$ sufficient-statistic likelihood under each frozen law independently (Gaussian null & normalized threshold-tilt) + separate prefix-locked finite-feature self-normalized RKHS confidence band ($R = 1/2$ for exceedance indicators, explicit bias $b$).
2. **Theorem 2 (Arbitrary-Dependence Strip-Coverage Utility Identity, Returned-Path Two-Cover Certificate & Isolated Option Formula)**: Exact expected-$U_\beta(S)$ identity + $O(K^3)$ pair-state DP lower/upper bounds with valid **returned-path** Fréchet optimality gap $U^* - L_{\rm Fr}(\widehat{S})$ + exact scalar Gaussian isolated-cell $\Phi_2$ option value.
3. **Theorem 3 (Flagship OR Contribution — Single-Probe Adaptive Integer Portfolio Recourse, Branchwise Dual Certificate & Certifiable Deferral Advantage $D - I$)**: Exact $Q^*(h) \ge F(h)$ dominance over static integer portfolios and restricted `{1, b}` commitment; proof that static LP bounds fail to certify adaptive recourse ($0.50 < 17/30 < 0.70$) while **conditional branchwise LP relaxations** on capacity $h - 1$ preserve the exact 1-fractional-job extreme-point structure and yield computable dual optimality gap $0 \le \max(0, \max_j \mathbb{E}[U_j(Z)]) - Q^* \le \max_j \mathbb{E}[R_j(Z)]$; plus certifiable $V_{ER} - V_{RE} = D - I$ under common action product.
4. **Theorem 4 (Almost-Sure Finite-Lattice Recovery & Finite-Budget HV Loss Bound)**: Almost-sure Pareto recovery under scheduled $O(\sqrt{B})$ paid full-support audits, production shrinking empirical-neighborhood safeguard ($r_n = c\sqrt{\log(n+1)/n}$), and growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$ + 6-term finite-budget HV loss bound (explicitly distinguishing training-distribution consistency from operational OOS day transport).
5. **Manuscript & EC**: Upon `code_stage_complete` + blind `300..319` confirmation, hand off to `paper-writing-relay` anchored to *Operations Research* exemplars in `E:\从Dell移动到X1\OR-JOC文献`.
