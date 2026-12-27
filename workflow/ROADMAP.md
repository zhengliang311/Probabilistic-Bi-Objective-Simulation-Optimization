# Research Roadmap: Lean Finite-Horizon Heteroscedastic Multi-Objective Knowledge Gradient (`FH-HetKG` v7.1 — Centered Analytic-Objective Adaptive Certification Stopping Against an Integer Opportunity-Cost Portfolio) for *Operations Research*

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Precursor Snapshots: `c682a03` (`OR-v14` `SHetKG`, 6,560-run results on `200..219`), `cb47fc5` (full local archive snapshot), `aeff15a` (`FH-HetKG` v3.0 dev pilot archive), `5a19d11` (`FH-HetKG` v4 build `4b15295` + 1,215/1,215 dev pilot archive), `d6aa563` (`FH-HetKG` v5 build `9303d08` + 1,215/1,215 dev pilot archive), `5865618` (`FH-HetKG` v6 build `87b067a` + 1,215/1,215 dev pilot archive), `edd602c` (`FH-HetKG` v7 build `a93ea9c` + 360/360 Phase-1 identification archive).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [workflow/03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_009_v6_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_011_v7_ident_pilot_100_104/04_triage_decision.md)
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
  - Protected Directories (16 total — ZERO modifications permitted): `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/` (frozen parent `SHetKG`), `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `s_hetmoo_v6/`, `s_hetmoo_v7/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`, `cluster/fh_hetkg_v6_dev_20261227/`, `cluster/fh_hetkg_v7_dev_20261227/`.
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes: `slurm_node001` through `slurm_node006` (shared `/home/zhengliang01/scheduleurm_work/.slurm_leases` broker, task venv `/home/zhengliang01/shetmoo_venv/bin/python`).
  - **Hard Rule**: Dispatch ALL HPC compute tasks strictly to `slurm_node001..slurm_node006` via `scheduleurm` Slurm leases; NEVER use direct non-slurm `node001..007`; aggregate remotely and pull compact summaries only.

---

## 2. Scientific Problem & Lean v7.1 Architecture (`s_hetmoo_v7_1/` — Centered Analytic-Objective Adaptive Certification Stopping + `FirstSign` Challenger)

### Core *Operations Research* Thesis
Build ONE lean, mathematically exact finite-horizon probabilistic bi-objective simulation optimization framework centered on **the economic value of retaining the right to stop a verification experiment when forgone alternatives follow an integer capacity curve**:

1. **Pillar 1 — Conditioned Convex-Weight Kernel, Black-Box Deterministic-Objective Interpolation & Proven v6 Variance Field**:
   - **Mean Kernel**: $K = A\bigl[(1-w) K_{5/2} + w \frac{XX^\top}{dc}\bigr]$ with $c = \mathbb{E}\|x\|^2/d$ on the fixed response-free Sobol lattice measure `proj_U`, weak prior $\log A \sim \mathcal{N}(0, 9)$, $w \in [0, 1]$, retaining all $d$ ARD length scales at $w = 0$.
   - **Conditioned Endpoint & Interior Mixture Solver**: Black-box noiseless equality detection on objectives $k \in \{0, 1\}$ (never on constraint $k=2$, auto-reverts on nonzero contrast); rank-revealing centered QR/SVD backward-error affine support check (marking nonlinear deterministic responses like ED's cyclic ramp cost as `out_of_support`, not optimizer failure); scalar profiled amplitude at linear endpoint; warm-started curvature-scaled interior mixture with exact inward face derivative $\partial_w L$, original `1e-3` projected KKT residual check, and separate counters (`unqualified_interior_count`, `selected_fit_nonconverged_count`, `fixed_fallback_count`, `linear_out_of_support_count`).
   - **Proven v6 Variance Field, Basis Lock & Minimax Anchors**: Retain sparse $L_1$ trend + rank-24 Sobol-orthogonalized residual, smooth link $T(h)$, fixed-episode-start Gaussian cavity block information (`P1-A`), tail-neutral extended first-visit basis lock, and response-free `minimax` anchor design.

2. **Pillar 2 — Exact Reciprocal Admission (`P1-E`), Canonical PSD Constraint Atoms & Hyperparameter-Free Proper-Score Moment-Shrinkage $\lambda$-Tilt Law**:
   - **Reciprocal Analytic Admission (`P1-E` Closed)**: Retain exact closed-form Gaussian ($\lambda=0$) and full-tilt ($\lambda=1$) paths; for $0 < \lambda < 1$, choose unit-consistent analytic pivot between location $\mu$ and offset $a \mid (\mu, h, \kappa)$ (full correlations & rank 0..4 support), cross-checking orders 32/64/96 and opposite orientation whenever straddling `0.75` (flagging unresolved if persistent).
   - **Canonical Symmetric PSD Constraint Atoms**: Factor $\Sigma_{WW} = U \Lambda U^\top$ via canonical symmetric PSD square root $R = U \Lambda_+^{1/2} U^\top$ and conditional loading $\ell = \Sigma_{\mu W} R^\dagger$ (100% invariant to all eigenvector sign flips and repeated-eigenspace rotations).
   - **Hyperparameter-Free Proper-Score Moment Shrinkage**: Maintain live tilted shadow alongside separately fitted deployable Gaussian; accumulate $A = \text{num}$, $B = \text{den}$, $C = D_{\text{tail}} - 2A + B$, and exact $O(G)$ predictable Gaussian-null numerator variance $V = \sum_s d_s^\top[(\min(N_{sk}, N_{sl}))_{kl} - N_s N_s^\top] d_s$. Deploy $\lambda = \min(1, \gamma A / B)$ with $\gamma = (1 - V/A^2)_+$ ONLY when $A > 0, B > 0, A^2 > V$ AND $C + 2Ax - (B + R)x^2 > 0$ ($R = B(\gamma^{-1} - 1)$); otherwise deploy genuine Gaussian ($\lambda = 0$).

3. **Pillar 3 — Option 1B Analytic-Objective Stopping on Targeted 4-Bin Constraint Counts (Flagship), `FirstSign` (`1A-sign`) Challenger & Separate Opening Retention**:
   - **Option 1B (Recommended Flagship — `alloc_mode="stopping"`, `horizon_mode="single_job"`)**:
     - Analytic Gaussian objective posterior-mean displacement variance $s_k^2(t) = \frac{t v_k^2}{\nu_k + t v_k}$ ($s_k(t) = \sqrt{v_k}$ for $t \ge 1$ when $\nu_k = 0, v_k > 0$; $s_k(0) = 0$) and exact strip-integrated incremental physical area $\bar{A}_{-j}(t)$ (with exact paid-incumbent self-deletion by identity once and stable log-domain positive parts).
     - `K_c = 4` constraint-only bins (`exceed`, `high_safe`, `mid_safe`, `deep_safe`; `495` recombining count states at `h = 8`) WITH mandatory **targeted admission re-split (`_posterior_edge`)** whenever no safe tercile count state crosses `1 - beta`.
     - Exact terminal local reward $L_j(n) = \bar{A}_{-j}(|n|) [\pi_j(n) - (1-\beta)]_+ / \beta$ under the declared independent-objective working law (noting observed operational residual correlations and keeping conditional residual coupling as a contingency if operational shortfalls persist), plus stable paid-site martingale static gain $G_j(b) = (\bar{A}_b - \bar{A}_0) r(p_0) + \bar{A}_b \Delta r_b$.
     - **Centered SingleH Integer Stopping (`P0` Closed)**: Default $H = h = \min(8, \text{calls to boundary})$. Define $\delta_j(t) = F_{-j}(H-t) - F_{-j}(H-t-1)$ and recurse $W_j(n) = \max\{L_j(n), \sum_k P_k(n) W_j(n+e_k) - \delta_j(t)\}$ with explicit stop on equality and explicit zero-reward subtree termination (both linear and centered log domain), plus separately centered LP certification reporting BOTH selected-job gap and global envelope gap $\max(\bar{F}_{\rm all}(H), \max_j \bar{Q}_j) - Q_{j^*}$.
   - **Matched Challenger (`FirstSign` / `1A-sign`, Path B `TwoSite` Retired)**: Reveal ONLY the signs of both first-draw objective innovations via exact Owen's-$T$ conditional positive parts $B^\pm(u, t)$ (no rare-row fallback) on the identical 4-bin constraint counts and static curves `G`.
   - **Separate Opening Retention + Fast Prescreen + Complete Omission Bound**: Rank unvisited openings by first-order Gaussian approximation at the fitted tilt center, protect top `h + 2` per duration (independent of `H`!) plus reserves, recompute exact full-model admission on every surviving opening before `build_tables`, and log the complete omission bound covering ALL pruned pool candidates (`JointScreen` retained as matched ablation).
   - **Exact Calendar-Order Accounting Validator (`P1-D2` Closed)**: Record initial & audit coordinates and replay first visits in calendar order verifying exact ID-coordinate bijection, open flags, `n_unique_designs`, and `n_seq_rep`.
   - **Exact Theorem 2 Physical Two-Cover Terminal Reporting & Theorem 4 Full-Support Audits**: Retained verbatim.

### 2.5 Negative-Result Memory (Falsified in Rounds 2–11, Never Repeat)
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
20. Path B `TwoSite` paired-probe contingent portfolio (`v7`, collapsed on `ED-Staff-24` `0.147/0.301` and `Microgrid B=800` `0.0046`; permanently retired).
21. All-coordinate `noise > 0` guard and unconditional median `split > 0` objective binning (`v7`, blacked out noiseless-objective ED and `<50%` improvement openings).
22. Uncentered Bellman propagation of full outside values $F_{-j}(H-t)$ (`v7`, P0 floating-cancellation false continuations on 56 zero-reward prefixes).
23. Unregularized `clip(num/den, 0, 1)` tilt selector without null-variance shrinkage or deployable-Gaussian comparison (`v7`, false-positive `lambda = 0.60..1.00` on Gaussian benchmarks).
24. Non-canonical eigenvector factor `U sqrt(Lambda)` in `constraint_atoms` (`v7`, arbitrary sign flips shifted `G(8)` by `0.015`).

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

## 4. Target *Operations Research* Theory & Publication Plan (Updated for v7.1!)
1. **Theorem 1 (Exact Compression Under Normalized $\lambda$-Tilt & Prefix-Locked RKHS Confidence Band)**: Exact $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$ sufficient-statistic likelihood at any fixed $\lambda \in [0, 1]$ (with exact deterministic-atom equality constraint and $\lambda = 0$ marginal Gaussian limit, preserving raw ordered records for prequential selection) + separate prefix-locked finite-feature self-normalized RKHS confidence band ($R = 1/2$, explicit misspecification bias $b$; no coverage claim for adaptive empirical-Bayes posteriors).
2. **Theorem 2 (Arbitrary-Dependence Strip-Coverage Utility Identity & Returned-Path Two-Cover Certificate)**: Exact expected-$U_\beta(S)$ identity + $O(K_{\rm front}^3)$ pair-state DP lower/upper bounds with valid returned-path Fréchet optimality gap $U^* - L_{\rm Fr}(\widehat{S})$ under strict physical `(1, 1)` reference.
3. **Theorem 3 (Flagship OR Contribution — Centered Analytic-Objective Adaptive Certification Stopping Against Integer Opportunity-Cost Curves + Deferral Identity $V_{ER} - V_{RE} = D - I$)**: Exact sufficiency of recombining 4-bin constraint count states $n$ ($\binom{h+4}{4} = 495$ states) on the frozen independent-objective working law with analytic Gaussian objective integration $\bar{A}_{-j}(t)$ (and matched `FirstSign` Owen's-$T$ filtration challenger); exact backward-induction optimality weakly dominating static portfolios and one-probe-then-commit policies over the declared filtration with computable sup-norm selected-job and global LP envelope bounds $\bar{Q}_j - Q_j \le \max_c(\bar{F}_{-j}(c) - F_{-j}(c))$; and matched-experiment deferral identity $V_{ER} - V_{RE} = D - I$ (explicitly delineating frozen-experiment optimality from raw-GP replanning rollout and product-law scope).
4. **Theorem 4 (Almost-Sure Finite-Lattice Recovery & 6-Term Finite-Budget HV Loss Bound)**: Almost-sure Pareto recovery under paid $O(\sqrt{B})$ full-support audits, production shrinking empirical-neighborhood safeguard, and growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$ + 6-term finite-budget HV loss decomposition (explicitly separating optimization gap from training-to-OOS distribution shift).
5. **Manuscript & EC**: Upon `code_stage_complete` + blind `300..319` confirmation, hand off to `paper-writing-relay` anchored to *Operations Research* exemplars in `E:\从Dell移动到X1\OR-JOC文献`.
