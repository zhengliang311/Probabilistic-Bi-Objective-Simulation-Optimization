# Research Roadmap: Lean Finite-Horizon Heteroscedastic Multi-Objective Knowledge Gradient (`FH-HetKG` v7 — Adaptive Certification Stopping Against an Integer Opportunity-Cost Portfolio) for *Operations Research*

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Precursor Snapshots: `c682a03` (`OR-v14` `SHetKG`, 6,560-run results on `200..219`), `cb47fc5` (full local archive snapshot), `aeff15a` (`FH-HetKG` v3.0 dev pilot archive), `5a19d11` (`FH-HetKG` v4 build `4b15295` + 1,215/1,215 dev pilot archive), `d6aa563` (`FH-HetKG` v5 build `9303d08` + 1,215/1,215 dev pilot archive), `5865618` (`FH-HetKG` v6 build `87b067a` + 1,215/1,215 dev pilot archive).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [workflow/03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_009_v6_dev_pilot_100_104/04_triage_decision.md)
  - **Unpublished Precursor Exclusion Rule**: Tan's unpublished Word drafts (`Section1and2/3and4/5and6(20221021)-Tan.docx`) are strictly internal writing/style reference only; ZERO citations, comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), or experimental results from them may enter the final manuscript or Electronic Companion.
- **Frozen Benchmarks, Operational Simulators & External Comparators (100% Untouched — ZERO Edits Permitted)**:
  - Synthetic 10-problem suite (`s_hetmoo_2026/benchmarks/synthetic_suite.py`): `Het-RZDT1` ($d=5$), `Het-RZDT2` ($d=5$, disconnected two-island feasible PF: 84 left / 2,104 right feasible $(u_0, u_2)$ pairs), `Het-RZDT5-Smooth` ($d=5$), `HD-Sparse-20`, `HD-Sparse-50`, `HD-Nonlin-20`, `HD-Spectral-30` (DCT-ordered), `HD-Spectral-30-Permuted` (anti-overfit permutation control), `HD-Skewed-20` (non-Gaussian right-skewed constraint), `Homo-Null-20` (homoscedastic null control).
  - Real 24D operational simulators:
    - `ED-Staff-24` (`s_hetmoo_2026/engineering_cases/ed_staffing_24.py`): 24-hour Emergency Department staffing discrete-event queueing simulator ($\tau=\log(0.80)$, $\alpha=0.05$; objective 0 is piecewise-linear deterministic staffing+ramp cost).
    - `Microgrid-BESS-24` (`s_hetmoo_2026/engineering_cases/microgrid_bess_24.py`): 24-hour commercial microgrid battery dispatch simulator ($\tau=3.65$ MW feeder peak, $\alpha=0.05$, 3.10 MW inverter droop plateau + CAISO price spikes).
  - Five faithful published external comparators (`s_hetmoo_2026/baselines/sota_baselines.py` — NEVER simplify or modify!):
    1. `BoTorch-qLogNEHVI` (Daulton et al. 2021, *NeurIPS* `arXiv:2105.08195`; Ament et al. 2023, *NeurIPS* `arXiv:2310.20708`).
    2. `MORBO-c` (Daulton et al. 2022, *NeurIPS* `arXiv:2106.12639`).
    3. `SAASBO-cMOO` (Eriksson & Jankowiak 2021, *UAI* `arXiv:2103.00349`).
    4. `hetGP-cParEGO` (Binois, Gramacy & Ludkovski 2018, *JCGS* `arXiv:1611.05902`).
    5. `SK-MOO-MOCBA` (Ankenman, Nelson & Staum 2010, *Operations Research* `doi:10.1287/opre.1090.0754`; Lee et al. 2010, *IIE Trans.*).
  - Protected Directories (14 total — ZERO modifications permitted): `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/` (frozen parent `SHetKG`), `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `s_hetmoo_v6/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`, `cluster/fh_hetkg_v6_dev_20261227/`.
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes: `slurm_node001` through `slurm_node006` (shared `/home/zhengliang01/scheduleurm_work/.slurm_leases` broker, task venv `/home/zhengliang01/shetmoo_venv/bin/python`).
  - **Hard Rule**: Dispatch ALL HPC compute tasks strictly to `slurm_node001..slurm_node006` via `scheduleurm` Slurm leases; NEVER use direct non-slurm `node001..007`; aggregate remotely and pull compact summaries only.

---

## 2. Scientific Problem & Lean v7 Architecture (`s_hetmoo_v7/` — Adaptive Certification Stopping vs Two-Site Contingent Portfolio)

### Core *Operations Research* Thesis
Build ONE lean, mathematically exact finite-horizon probabilistic bi-objective simulation optimization framework centered on **the economic value of retaining the right to stop a verification experiment when forgone alternatives follow an integer capacity curve**:

1. **Pillar 1 — Total-Signal Convex-Weight Kernel, Black-Box Deterministic-Objective Interpolation & Proven v6 Variance Field**:
   - **Mean Kernel**: $K = A\bigl[(1-w) K_{5/2} + w \frac{XX^\top}{dc}\bigr]$ with $c = \mathbb{E}\|x\|^2/d$ on the fixed response-free Sobol lattice measure `proj_U`, weak prior $\log A \sim \mathcal{N}(0, 9)$, $w \in [0, 1]$, explicitly evaluating boundary models ($w=0$ pure Matérn, $w=1$ pure linear with QR linear factor) on the same objective with fixed pivot IDs and projected KKT convergence checks.
   - **Black-Box Deterministic-Objective Mode**: On objective coordinates $k \in \{0, 1\}$ ONLY (never on constraint $k=2$), when replicate degrees of freedom $> 0$ AND all duplicate observations are exact ties ($\mathrm{SSE} = 0$), use noiseless exact interpolation at paid sites (`jitter = 1e-10`), zero variance GP, zero replication gain, while retaining full epistemic GP variance at unobserved sites; automatically revert and rebuild from raw sufficient statistics if any future duplicate produces a nonzero contrast.
   - **Proven v6 Variance Field & Basis Lock**: Preserve v6's winning components verbatim — sparse $L_1$ linear trend + rank-24 residual orthogonalized on fixed response-free Sobol lattice `proj_U`, smooth link $T(h) = l + \mathrm{softplus}(h-l) - \mathrm{softplus}(h-u)$, marginal Gaussian variance factor `sd^2/(V[0,0,0]+sd^2)`, and tail-neutral first-visit extended basis lock $L = \min(\lfloor B/3 \rfloor, t_0 + 2 m_0)$ (which already passed `HD-Spectral-30` at `0.2357 / 0.2712` and `Homo-Null-20` at `0.98% / 0.36%, 0% CVR`).
   - **Anchor Design**: Retain `farthest` and `opt_var` plus the response-free finite minimax compromise `minimax` minimizing $\max\{R(S)/\min_D R(D), A(S)/\min_D A(D)\}$ over the candidate sets.

2. **Pillar 2 — Exact Conditional Admission Integration (`P1-02`) & Continuous Normalized $\lambda$-Tilt Law (`P1-01`, `P1-05`)**:
   - **Exact Admission Integration (`P1-02` Closed)**: Replace 5-node GH in `chance_log_and_event_probability`. For Gaussian ($\lambda = 0$), integrate the exact conditional Gaussian CDF of $h \mid \mu$ analytically over $\mu < \tau$ using the closed-form link boundary $h \le \log(B - e^L) - \log(1 - B e^{-U})$ where $B = ((\tau - \mu)/(-z_\alpha))^2$. For $\lambda > 0$, condition on $(\mu, a, \kappa)$ and solve the monotone boundary in $h$ (splitting at sign changes and verifying $< 10^{-6}$ precision around $1 - \beta = 0.75$).
   - **Single Continuous Normalized $\lambda$-Tilt Predictive Law (`P1-01`, `P1-05` Closed)**:
     $$p_\lambda = (1-\lambda)\Phi(z) + \lambda\Phi(g), \qquad f_\lambda(y) = f_N(y;\mu,\sigma^2)\frac{p_\lambda^e (1 - p_\lambda)^{1-e}}{\Phi(z)^e \Phi(-z)^{1-e}}, \quad e = \mathbf{1}\{y > \tau\}$$
     - Maintain a live tilted shadow alongside independent Gaussian competitors so both endpoints are evaluated at the **common pre-observation latent state** for proper-score regression:
       $$\lambda_t = \Pi_{[0,1]} \frac{\sum_{s<t, l} w_l \Delta_{sl}(I_{sl} - N_{sl})}{\sum_{s<t, l} w_l \Delta_{sl}^2}$$
     - Refit the deployed law from exact compressed sufficient statistics $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$ at $\lambda_t$ (pure Gaussian with zero tilt parameters when $\lambda_t = 0$).
     - Use location-integrated marginal score and Fisher information whose $\lambda = 0$ limit matches the marginal Gaussian score ($\mathbb{E}[u_h] = 0$) and exact $b$-draw block scale information $J_{hh}(b) = \frac{1}{2}T'(h)^2[b - 1 + (1 + bv/\sigma^2)^{-2}]$.

3. **Pillar 3 — Common Frozen Finite Observation Experiment, Path A Adaptive Certification Stopping (Flagship) & Path B Two-Site Contingent Portfolio (Challenger)**:
   - **Horizon Separation**: Per-job maximum $h = \min(8, \text{calls to next boundary})$, total opportunity-pricing capacity $H = \min(2h, \text{calls to next boundary})$ (so TWO full 8-draw verification jobs coexist in the outside price whenever budget permits; retain $H = h$ as matched `SingleH` control).
   - **Common Frozen Finite Observation Experiment (`P0-01` Closed)**:
     - For each job in the retained menu, construct a positive discrete latent posterior $(\theta_\ell, w_\ell)$ stratified cleanly at the feasibility boundary ($\sum w_\ell c_\ell = \pi$, preserving rare physical-entry tails in log domain).
     - Freeze a $K = 3$ observation partition before sampling: bin 0 = exceedance ($y_3 > \tau$); bins 1–2 = safe half split at the pre-draw conditional median of prospective physical objective improvement (or safe constraint reading median when objectives are deterministic or improvement is degenerate).
     - Recombining sufficient counts $n = (n_0, n_1, n_2)$ with $t = \sum n_k \le h$ give only $\binom{h+K}{K} = 165$ states (vs 9,841 ordered tree nodes), exact Bayesian updates $w_\ell(n) \propto w_\ell \prod_k a_{\ell k}^{n_k}$, $P_k(n) = \sum_\ell w_\ell(n) a_{\ell k}$, $\pi(n) = \sum_\ell w_\ell(n) c_\ell$, physical utility $L_j(n) = A_{-j}(\sum_\ell w_\ell(n) f_\ell) \frac{[\pi(n) - (1-\beta)]_+}{\beta}$, and consistent fixed-duration curves $G_j(b) = \mathbb{E}[L_j(n_b)] - L_{j0}$.
     - Preserve strict physical reference `(1, 1)` everywhere (ZERO padded HV!) and fix `P2-01` singleton zero-baseline deletion log handling.
   - **Path A (Recommended Flagship — `alloc_mode="stopping"`)**:
     - Exact multiple-choice knapsack outside curves $F_{-j}(c)$ ($c = 0, \dots, H$) + exact finite stopping recursion:
       $$S_j(n) = L_j(n) - L_{j0} + F_{-j}(H - t), \qquad V_j(n) = \max\left\{S_j(n),\ \sum_{k=1}^K P_k(n) V_j(n + e_k)\right\}$$
       with mandatory stopping at $t = h$ and initial probe value $Q_j = \sum_k P_k(0) V_j(e_k)$.
     - Provably weakly dominates static portfolios AND one-probe-then-commit policies on the same finite experiment tables, with computable sup-norm LP upper bound $\bar{V}_j(0) - V_j(0) \le \max_c(\bar{F}_{-j}(c) - F_{-j}(c))$!
     - During execution, map each raw simulator vector $y$ into the frozen partition to advance $n \leftarrow n + e_k$ while updating the production GP filter & prequential scores on the complete raw $y$; stop when `stop_mask[n]` fires or $t = h$ or a forced filter rebuild invalidates the certificate, then replan cleanly.
   - **Path B (Controlled Architectural Challenger — `alloc_mode="two_site"`)**:
     - Pre-commit a probe set $P$ with $1 \le |P| \le 2$ distinct sites on the IDENTICAL finite experiment tables, observe one draw on each $i \in P$, then solve the exact residual incremental integer MCKP over $H - |P|$ with exact 1-fractional-job branchwise LP certificate:
       $$Q(P) = \mathbb{E}\left[\max_{\substack{0 \le k_i \le h-1 \\ \sum k_i \le H - |P|}}\left\{\sum_{i \in P} g_{i,1+k_i}(Z_i) + F_{-P}\!\left(H - |P| - \sum_i k_i\right)\right\}\right]$$
   - **Exact Theorem 2 Physical Two-Cover Terminal Reporting & Theorem 4 Full-Support Audits**: Retained verbatim (strict `(1, 1)` reference, returned-path Fréchet gap, shrinking empirical safeguard, growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$, paid $O(\sqrt{B})$ audits).

### 2.5 Negative-Result Memory (Falsified in Rounds 2–9, Never Repeat)
1. Prefix-cutoff certification demand (`v3`).
2. Global greedy $P_{\mathrm{feas}} \ge 1-\beta$ Pareto admission (`v3`).
3. Isotropic log-normal variance screen penalty (`v3`).
4. Uncoupled Probit Tail GP (`H2a`) & global nonnegative excess shift (`H2b`) (`v3`).
5. Component-wise separately maximized mixture acquisition (`v4 _block_values`, Jensen `P0-01`).
6. Single-opening dyadic whole-block DP with `b=H` screening (`v4`, `H=127` cliff).
7. Padded-reference acquisition rewards (`v4`, `Microgrid pad=713/800`).
8. Hard 1% online reporting-risk cap (`FH-HetKG-Risk01`).
9. Fixed-`ell=0.4` one-shot score-energy variance kernel & unbounded cumulative log-score switch (`v4`).
10. Unconditional fresh-only prohibition on empty physical front (`v5` Route A).
11. Asymmetric opening-always-preempts-repeat execution priority (`v5`).
12. Shared-state `D_tail` switch comparing tilted vs de-tilted same state (`v5`).
13. Projecting 24 residual features onto 31 trend columns on 36 initial points (`v5`).
14. Blanket removal of post-selection $L_1$ trend penalty (`v5` replay).
15. Monotone feasibility-innovation shortcut $Z = \Phi^{-1}(1 - F_-(Y))$ under uncertain scale (`v6`, `P0-01`).
16. 3-node Gauss-Hermite continuous recourse integration (`v6`, violates continuous upper bound `0.907 > 0.717`).
17. 5-node GH admission integration (`v6`, crosses `.75`: `0.767` vs `0.504`).
18. Unconditional promotion of `OptAnchor` or `AlwaysTilt` or oracle combination of v6 arms (`v6`).
19. Hard binary `D^{T-N} > 0` tail switch (`v6`, martingale noise flips off despite positive conditional drift).

---

## 3. Strict Dev / Confirmation Isolation & Hard Go/No-Go Acceptance Gates (Unchanged!)

- **Dev Split (Design & Hypothesis Selection ONLY)**: Seeds **`100..104`** (5 seeds).
- **Inspected Legacy Split (NEVER Reused as Untouched!)**: Seeds `200..219`.
- **Frozen Blind Confirmation Split (Touched ONCE After SHA-256 Freeze + Tier-1 & Tier-2 Audits!)**: Brand-new untouched seeds **`300..319`** (20 seeds).

### Stage-2 Dev Hard Go/No-Go Gates (Evaluated on Same Frozen `HEAD`, Dev Seeds `100..104`)
1. **G1 (Operational Dominance)**: On `ED-Staff-24` and `Microgrid-BESS-24` ($B=300, 500, 800$), beat BOTH parent `SHetKG` AND same-build `FixedStage` in $U_\beta$ and CVR with $\ge$ OOS HV, AND beat all 5 external baselines at $B=800$ (higher HV & $U_\beta$, no higher CVR) — 22/22 comparisons.
2. **G2 (`Het-RZDT2` Multi-Island Recovery)**: Exceed `92%` HV at $B=300, 500, 800$ and beat `SAASBO-cMOO`, parent `SHetKG`, AND same-build `Hom` (report `.95`, `.99`, and strict two-island recovery counts).
3. **G3 (Zero Ablation Inversion, Null Control & Calibration)**: `0/73` joint HV–$U_\beta$ ablation inversions (`Hom`, `Gauss`, `Unrep`, `FixedStage`, `NoBasis`), strict HV & CVR advantage over honest same-build `Gauss` on 8/8 skewed/ops cells (reporting exact zero-CVR ties honestly), `Homo-Null-20` `< 1%` HV gap vs `Hom` with `CVR <= 1%` at both budgets, 6/6 operational HV & $U_\beta$ wins vs `Hom`, and `HD-Spectral-30` physical `logvar3_rmse <= 0.35` (`B=300`) and `<= 0.33` (`B=500`).
4. **G4 (Lean Complexity & Speed)**: Historical gate `< 150 s` & `>= 4×` faster than `SHetKG` (`714.0 s`), PLUS tighter pooled `B=800` engineering target `< 100 s`.
5. **G5 (Zero Cheating & Rigorous Theory Alignment)**: 100% complete receipts with per-decision stopping/commitment/release/delivery accounting + independent `read-only` Codex forensic audit + ChatGPT Web `6.3 Astra Pro` Tier-2 sign-off BEFORE touching `300..319`.

---

## 4. Target *Operations Research* Theory & Publication Plan (Updated for v7!)
1. **Theorem 1 (Exact Compression Under Normalized $\lambda$-Tilt & Prefix-Locked RKHS Confidence Band)**: Exact $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$ sufficient-statistic likelihood at any fixed $\lambda \in [0, 1]$ (with exact deterministic-atom equality constraint and $\lambda = 0$ marginal Gaussian limit) + separate prefix-locked finite-feature self-normalized RKHS confidence band ($R = 1/2$, explicit misspecification bias $b$).
2. **Theorem 2 (Arbitrary-Dependence Strip-Coverage Utility Identity & Returned-Path Two-Cover Certificate)**: Exact expected-$U_\beta(S)$ identity + $O(K_{\rm front}^3)$ pair-state DP lower/upper bounds with valid returned-path Fréchet optimality gap $U^* - L_{\rm Fr}(\widehat{S})$ under strict physical `(1, 1)` reference.
3. **Theorem 3 (Flagship OR Contribution — Adaptive Certification Stopping & Two-Site Contingent Portfolios Against Integer Opportunity-Cost Curves + Deferral Identity $V_{ER} - V_{RE} = D - I$)**: Exact sufficiency of recombining count states $n$ ($\binom{h+K}{K}$ states) on the frozen finite observation experiment; exact backward-induction optimality of Path A stopping weakly dominating static portfolios and one-probe-then-commit policies with computable sup-norm LP upper bound $\bar{V}_j(0) - V_j(0) \le \max_c(\bar{F}_{-j}(c) - F_{-j}(c))$; exact residual incremental MCKP and 1-fractional-job LP certificate for Path B paired probes; and matched-experiment deferral identity $V_{ER} - V_{RE} = D - I$ (explicitly delineating frozen-experiment optimality from raw-GP replanning rollout).
4. **Theorem 4 (Almost-Sure Finite-Lattice Recovery & 6-Term Finite-Budget HV Loss Bound)**: Almost-sure Pareto recovery under paid $O(\sqrt{B})$ full-support audits, production shrinking empirical-neighborhood safeguard, and growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$ + 6-term finite-budget HV loss decomposition (explicitly separating optimization gap from training-to-OOS distribution shift).
5. **Manuscript & EC**: Upon `code_stage_complete` + blind `300..319` confirmation, hand off to `paper-writing-relay` anchored to *Operations Research* exemplars in `E:\从Dell移动到X1\OR-JOC文献`.
