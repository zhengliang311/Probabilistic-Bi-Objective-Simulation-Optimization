# Research Roadmap: Lean Finite-Horizon Heteroscedastic Multi-Objective Knowledge Gradient (`FH-HetKG` v5 — Route A Flagship + Route B Challenger) for *Operations Research*

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Precursor Snapshots: `c682a03` (`OR-v14` `SHetKG`, 6,560-run results on `200..219`), `cb47fc5` (full local archive snapshot), `aeff15a` (`FH-HetKG` v3.0 dev pilot archive), `5a19d11` (`FH-HetKG` v4 build `4b15295` + 1,215/1,215 dev pilot archive).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [workflow/03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md)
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
  - Prior-version parent baseline (`s_hetmoo_2026/s_hetmoo_v2/`): frozen `SHetKG` (`OR-v14`, commit `c682a03`). Archived dev versions (`s_hetmoo_v3/`, `s_hetmoo_v4/`) also remain untouched.
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes: `slurm_node001` through `slurm_node006` (shared `/home/zhengliang01/scheduleurm_work/.slurm_leases` broker, task venv `/home/zhengliang01/shetmoo_venv/bin/python`).
  - **Hard Rule**: Dispatch ALL HPC compute tasks strictly to `slurm_node001..slurm_node006` via `scheduleurm` Slurm leases; NEVER use direct sudo/non-slurm `node001..007`; aggregate remotely and pull compact summaries only.

---

## 2. Scientific Problem & Lean v5 Architecture (`s_hetmoo_v5/` — Route A Flagship + Route B Competing Challenger)

### Core *Operations Research* Thesis
Build a lean, unified, mathematically consistent finite-horizon probabilistic bi-objective simulation optimization framework centered on the **predictable economic value of deferral versus early information ($V_{ER} - V_{RE} = D - I$)**, linking **exact two-cover terminal frontier utility**, **consistent single-law heteroscedastic threshold-tilt inference with online filter-to-acquisition equivalence**, and **executable finite-horizon capacity allocation**:

1. **Pillar 1 — Sparse-Trend + Orthogonalized Low-Rank Variance GP & Bounded Proper Prequential Selection**:
   - Mean GP: Inducing-feature ($r \le 96$) ARD Matérn-5/2 + linear kernel with FITC site residuals and exact sufficient-statistic Woodbury REML.
   - **Variance Field (`Option 1`, Route A)**:
     $$h(x) = a + z_x^\top b + \tau_v \bigl[P_\ell(x) - (1, z_x^\top) C_\ell\bigr] u, \qquad \eta(x) = T(h(x))$$
     - $L_1$-sparse linear trend $z_x^\top b$ spanning ALL transformed coordinates (zero benchmark knowledge; captures linear spectral trends like `HD-Spectral-30`'s `±8.41` log-variance range!) + prefix-orthogonalized rank-24 Matérn-5/2 nonlinear residual with 1 learned lengthscale $\ell$.
     - Smooth numerical safety link $T(h) = l + \mathrm{softplus}(h - l) - \mathrm{softplus}(h - u)$ ($l = \log 10^{-6}, u = \log 10^4$ in prefix-standardized units) — prevents variance collapse on clamped plateaus without truncating true benchmark ranges!
     - Fitted via integrated residual-space REML (`-2 ell_R`, retaining common-scale uncertainty under the nested null $b = \tau_v = 0$).
   - **Bounded Proper Prequential CDF Selection**:
     $$S(F, y) = \int \bigl(F(t) - \mathbf{1}\{y \le t\}\bigr)^2\, dH(t), \qquad D_t = \sum_{s \le t} [S(F_{0,s-}, Y_s) - S(F_{1,s-}, Y_s)]$$
     - Fixed prefix-calibrated probability measure $H$ (half-weight atom at $\tau$ + half diffuse logistic CDF on constraint; diffuse logistic only on objectives). Increments are strictly bounded in `[-1, 1]` -> immune to single-outlier shocks! Used for BOTH variance null-vs-slab selection AND single prefix basis lock (`box` vs `DCT-II`).
   - **One Observation, One Decision (Fixes `P0-01`)**: Single predictable active law per fitted state (zero component-wise Jensen mixing inside acquisition!). Online low-rank $O(p^2)$ filter updates **ALL** credited directions (location, scale, and tilt); un-updated transverse residual $v_\perp$ is excluded from credited resolution $\rho_b$.

2. **Pillar 2 — Joint Variational Normalized Affine Signed Tilt (Route A) vs. Modular 1-Way Calibration (`FH-HetKG-Cut` Diagnostic)**:
   - Normalized signed threshold-tilt likelihood ($g = z_\alpha + a_t + e^{\kappa/2}(z - z_\alpha)$, zero-centered shrinkage, NO spatial discrepancy field $u_\delta$ in initial v5 build): exact density integral `1`, exact $p = \Phi(g)$, exact sufficient statistics $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$, exact Gaussian null at $a_t = \kappa = 0$, coherent Fisher split.
   - **Route A**: Jointly iterates Gaussian variational location factor $Q$ and $(h, a_t, \kappa)$ against one explicit penalized variational objective $\mathcal{J}$ (5-node location quadrature, exact $T'(h)$ and slope derivatives, KKT/descent/PD checks) + consistent online low-rank updates.
   - **1-Switch Calibration Diagnostic (`FH-HetKG-Cut`)**: Identical Route A variance, search, and allocation, fitting $(a_t, \kappa)$ modularly on frozen Gaussian magnitude $z_i$ (isolating whether joint feedback helps or hurts on `HD-Skewed-20` and `ED-Staff-24`).

3. **Pillar 3 — Executable Finite-Horizon Capacity Allocation (Route A Committed Portfolio vs. Route B Adaptive Stopping Challenger) & Two-Cover Terminal DP**:
   - **Strict Physical Utility Contract**: ALL acquisition valuations and terminal reports use the frozen physical reference `(1, 1)` (**ZERO padded-HV acquisition rewards!** Temporary $r^a$ may select parents ONLY when physical eligible set is empty).
   - **Route A (Flagship — Committed Multiple-Opening Integer Portfolio DP)**:
     - Dense executable integer window $b \in \{1, \dots, h\}$, $h = \min(H, 8, \text{calls before next audit or lock})$.
     - Multiple openings and incumbents compete as distinct jobs in one exact integer capacity DP: $F_j(c) = \max_{a \in \mathcal{A}_j,\, b \le c}\{G_{jab} + F_{j-1}(c - b)\}$, with computable LP dual scarcity bound $U(\lambda) = \lambda h + \sum_j \max_{a,b}\{G_{jab} - \lambda b\}$.
     - Lossless streaming screen retaining top-$h$ distinct jobs at every $b = 1, \dots, h$.
     - **Committed Execution**: Backtrack optimal portfolio (prefer opening first if both enter to preserve deferral value $D$), **execute ALL $b$ funded draws** of the first chosen job, update online filter after each draw, then reprice! When physical eligible set is empty, take 1 fresh physical-discovery draw at a time.
   - **Route B (1-Switch Competing Challenger — Adaptive Stopping Index `FH-HetKG-Stop`)**:
     - Identical Route A surrogate, search, and physical reference — swapping ONLY the allocator to an $h = 3$ quadrature-tree adaptive stopping index $\lambda_i^*(h) = \sup_{1 \le T \le h} \mathbb{E}_i[L(s_T) - L(s_0)] / \mathbb{E}_i[T]$, executing 1 draw at the highest-index site and repricing. Permits replication during empty physical front ONLY for physically in-box designs beating the best fresh-site rate.
   - **Terminal Rule (Theorem 2 & Theorem 4)**: Uncapped Two-Cover Expected-$U_\beta$ DP (`O(K^3)`, `Risk01` retired online!) with growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$, optional dependence-robust Fréchet pair bound, and production **shrinking empirical-neighborhood consistency safeguard** ($r_n = c\sqrt{\log(n+1)/n}$) + scheduled full-support $O(\sqrt{B})$ audits.

4. **Pillar 4 — Lean 24D/30D Sparse Oblique Two-Frame Search**:
   - Maintain `n_candidates = 640` (protecting G4 `< 150 s` runtime!), remove duplicate DC vector, replace half of local rays with 2-coordinate ARD-weighted sparse oblique moves $v = \cos(\theta) v_j + \sin(\theta) v_k$ in physical/DCT frames with guaranteed movable breakpoint, replace $\pi = 0.5$ parents with $\pi \approx 0.75$ boundary parents.

### 2.5 Negative-Result Memory (Falsified in Rounds 2–5, Never Repeat)
1. **Prefix-cutoff certification demand (`v3`)**: Returns `N_cert = 0` on S-curve blocks (`0.0773`).
2. **Global greedy $P_{\mathrm{feas}} \ge 1-\beta$ Pareto admission (`v3`)**: Loses 95% expected $U_\beta$ (`0.0324` vs `0.64`).
3. **Isotropic log-normal variance screen penalty (`v3`)**: Diverges as $\psi_j \to 0^+$, collapsing `tau_eta3 = 0` on 10/10 `ED` runs.
4. **Uncoupled Probit Tail GP (`H2a`) & global nonnegative excess shift (`H2b`) (`v3`)**: Double-counts info, sign-reversal failure.
5. **Component-wise separately maximized mixture acquisition (`v4 _block_values`)**: Awards `+0.30..+0.40` fake gain at zero/vanishing information (Jensen free-revelation bug `P0-01`).
6. **Single-opening dyadic whole-block DP with `b=H` screening (`v4`)**: Causes `b=700` rank reversal, `H=127` dyadic endpoint cliff (`0.0783` vs `0.00084`), and zero-cost phantom `b=15..144` openings.
7. **Padded-reference acquisition rewards (`v4`)**: Fuels 235–272 uncertified repeats on `Microgrid` (`pad=713/800`).
8. **Online hard 1% reporting-risk cap (`FH-HetKG-Risk01`)**: Crushes `Het-RZDT2` (`82.8%` vs `99.0%`), empties 2–3/5 `ED` reports, `6.82×` slower allocation.
9. **Fixed-`ell=0.4` one-shot score-energy variance kernel & unbounded cumulative log-score switch (`v4`)**: Misses `Spectral` linear trend (`0.960` vs `0.333` RMSE); `-52,800` single-outlier shock shuts down variance GP.

---

## 3. Strict Dev / Confirmation Isolation & Hard Go/No-Go Acceptance Gates (Unchanged!)

- **Dev Split (Design & Hypothesis Selection ONLY)**: Seeds **`100..104`** (5 seeds).
- **Inspected Legacy Split (NEVER Reused as Untouched!)**: Seeds `200..219`.
- **Frozen Blind Confirmation Split (Touched ONCE After SHA-256 Freeze + Tier-1 & Tier-2 Audits!)**: Brand-new untouched seeds **`300..319`** (20 seeds).

### Stage-2 Dev Hard Go/No-Go Gates (Evaluated on Same Frozen `HEAD`, Dev Seeds `100..104`)
1. **G1 (Operational Dominance)**: On `ED-Staff-24` and `Microgrid-BESS-24` ($B=300, 500, 800$), beat BOTH parent `SHetKG` AND same-build `FixedStage` in $U_\beta$ and CVR with $\ge$ OOS HV, AND beat all 5 external baselines at $B=800$ (higher HV & $U_\beta$, no higher CVR).
2. **G2 (`Het-RZDT2` Multi-Island Recovery)**: Exceed `92%` HV at $B=300, 500, 800$ and beat `SAASBO-cMOO`, parent `SHetKG`, AND same-build `Hom` (stretch research target: $\ge 99\%$ & 5/5 two-island recovery).
3. **G3 (Zero Ablation Inversion, Null Control & Calibration)**: `0` joint HV–$U_\beta$ ablation inversions across all 73 registered comparisons (`Hom`, `Gauss`, `Unrep`, `FixedStage`, `NoBasis`), strict HV & CVR advantage over honest same-build `Gauss` on 8/8 skewed/ops cells, and `Homo-Null-20` `< 1%` HV gap vs `Hom` with `CVR <= 1%`. Additional v5 design targets: `HD-Spectral-30` `logvar3_rmse <= 0.35` (and $\le 0.333$ at `B=500`), strictly higher HV & $U_\beta$ than `Hom` on all 6 operational cells.
4. **G4 (Lean Complexity & Speed)**: Mean `B=800` wall time `< 150 s` (budget `148 s`) and `>= 4×` faster than `SHetKG`'s `714.0 s` (`< 178.5 s`).
5. **G5 (Zero Cheating & Rigorous Theory Alignment)**: 100% complete receipts + independent `read-only` Codex forensic audit + ChatGPT Web `6.3 Astra Pro` Tier-2 sign-off BEFORE touching `300..319`.

---

## 4. Target *Operations Research* Theory & Publication Plan (Exact Scopes Verified in Round 5)
1. **Theorem 1 (Exact Compression & Prefix-Locked RKHS Confidence Band)**: Exact $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$ sufficient-statistic likelihood under the normalized threshold-tilt law + separate prefix-locked finite-feature self-normalized RKHS confidence band (with explicit approximation error $b$ and sub-Gaussian constant $R = 1/2$ for exceedance indicators).
2. **Theorem 2 (Arbitrary-Dependence Strip-Coverage Utility Identity, Two-Cover Certificate & Isolated Option Formula)**: Exact expected-$U_\beta(S)$ identity under arbitrary correlated feasibility events + $O(K^3)$ pair-state DP lower/upper bounds with computable optimality gap $U^* - L^*$ (using valid pair-failure probabilities or Fréchet upper bound) + exact scalar Gaussian isolated-cell $\Phi_2$ option value.
3. **Theorem 3 (Flagship OR Contribution — Certifiable Deferral-vs-Information Order Advantage $D - I$ & Executable Capacity Optimality)**: Exact $V_{ER} - V_{RE} = D - I$ decomposition with certifiable sign test ($| \widehat{D - I} | > 2\epsilon$) + Route A exact integer portfolio DP with explicit 1-fractional-job LP dual certificate $0 \le \min_{\lambda \ge 0} U(\lambda) - F_J(h) \le \max_j(\max G_j - \min G_j)$ (and Route B exact local stopping index $\lambda_i^*(h)$).
4. **Theorem 4 (Almost-Sure Finite-Lattice Recovery & Finite-Budget HV Loss Bound)**: Almost-sure Pareto recovery under scheduled $O(\sqrt{B})$ full-support audits, production shrinking empirical-neighborhood safeguard ($r_n = c\sqrt{\log(n+1)/n}$), and growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$ + dimensionally consistent 6-term finite-budget HV loss bound $H^* - H(S \cap F) \le R_{\rm miss} + R_{\rm cert} + 2(L_1+L_2)e + R_{\rm util} + R_{\rm solve} + R_{\rm bad}$.
5. **Manuscript & EC**: Upon `code_stage_complete` + blind `300..319` confirmation, hand off to `paper-writing-relay` anchored to *Operations Research* exemplars in `E:\从Dell移动到X1\OR-JOC文献`.
