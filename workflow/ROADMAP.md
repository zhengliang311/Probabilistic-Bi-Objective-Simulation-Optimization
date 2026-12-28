# Research Roadmap: Probabilistic Bi-Objective Simulation Optimization for *Operations Research* — Round-15 Strategic Fork (`FH-HetKG v3–v7.2` Standalone Flagship `direction_refuted`, Awaiting User Sign-Off)

> **[ROUND-15 STOP-LOSS STATUS — 2026-12-28]**: Unanimous three-way confirmation (`Neon` + `ChatGPT Web 6.3 Astra Pro` + `510/510` certified Slurm mechanism panel) triggered the pre-registered Stop Rule: the standalone count-grid / Snell-stopping-recourse `FH-HetKG` (`v3–v7.2`) operational flagship is formally **`direction_refuted`** (`Path B` v7.3 patch rejected; `seeds 300..319` remain strictly sealed at `0` runs). Code Loop paused at `--strategic-fork` awaiting user sign-off on: **(Option A — Recommended)** new bounded parent-based research charter (*"The Value of Replacing a Risky Pareto Recommendation"*: frozen `SHetKG` operational backbone + 1D crossing two-expert aggregation + exact $O(m^2 \log m)$ all-deletions robust Pareto DP + threshold-correct analytic report switching + Stage A0 profiling/equivalence gate before 130-run A1 panel), **(Option B)** honest failure-boundary & mechanism study on frozen evidence, or **(Option C)** archive & stop.

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Precursor Snapshots: `c682a03` (`OR-v14` `SHetKG`, 6,560-run results on `200..219`), `cb47fc5` (full local archive snapshot), `aeff15a` (`FH-HetKG` v3.0 dev pilot archive), `5a19d11` (`FH-HetKG` v4 build `4b15295` + 1,215/1,215 dev pilot archive), `d6aa563` (`FH-HetKG` v5 build `9303d08` + 1,215/1,215 dev pilot archive), `5865618` (`FH-HetKG` v6 build `87b067a` + 1,215/1,215 dev pilot archive), `edd602c` (`FH-HetKG` v7 build `a93ea9c` + 360/360 Phase-1 identification archive), `c6cd8c3` (`FH-HetKG` v7.1 build `438066a` + 630/630 certified Phase-1 identification archive), `8ff2332` (`FH-HetKG` v7.2 build `8251a68` + 510/510 certified 11-arm mechanism panel archive).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [workflow/03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_009_v6_dev_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_011_v7_ident_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_013_v71_ident_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_015_v72_mech_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Stop_Loss.md](03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Stop_Loss.md)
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
  - **Protected Directories (20 total — ZERO modifications permitted)**: `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/` (frozen parent `SHetKG`), `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `s_hetmoo_v6/`, `s_hetmoo_v7/`, `s_hetmoo_v7_1/`, `s_hetmoo_v7_2/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`, `cluster/fh_hetkg_v6_dev_20261227/`, `cluster/fh_hetkg_v7_dev_20261227/`, `cluster/fh_hetkg_v7_1_dev_20261227/`, `cluster/fh_hetkg_v7_2_dev_20261227/`.
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes: `slurm_node001` through `slurm_node006` (shared `/home/zhengliang01/scheduleurm_work/.slurm_leases` broker, task venv `/home/zhengliang01/shetmoo_venv/bin/python`).
  - **Hard Rule**: Dispatch ALL HPC compute tasks strictly to `slurm_node001..slurm_node006` via `scheduleurm` Slurm leases; NEVER use direct non-slurm `node001..007`; aggregate remotely and pull compact summaries only.

---

## 2. Scientific Problem & Lean v7.2 Architecture (`s_hetmoo_v7_2/` — Shared 1D Chance-Crossing Law + Report-Switching `Route R` Flagship vs Structural `Route S` Challenger)

### Core *Operations Research* Thesis
Build ONE lean, mathematically exact finite-horizon probabilistic bi-objective simulation optimization framework centered on **buying simulation information that changes a constrained Pareto recommendation, priced symmetrically by adaptive opportunity cost**:

1. **Shared Foundation 1 — Conditioned Kernel, Proven Variance Field & Cached Incremental Algebra**:
   - Retain the conditioned convex-weight kernel $K = A[(1-w)K_{5/2} + w XX^\top/(dc)]$, black-box noiseless objective equality detection, affine support check, sparse $L_1$ + rank-24 Sobol-orthogonalized variance field, fixed-episode-start cavity information (`P1-A`), tail-neutral basis lock, and response-free `minimax` anchor design.
   - **Performance Engineering (Targeting `< 60–75 s` Pooled `B=800`)**: Cache fixed-feature matrices, cross-products, and factorizations between hyperparameter fits; use incremental rank-1 precision updates $\Delta w\,bb^\top$ (with PSD guard + fallback rebuild) during online updates; batch candidate projections; fix `_safe_quantile` log-bracket overflow warning cleanly (zero warnings under `pytest -W error`).

2. **Shared Foundation 2 — 1D Chance-Crossing Tail Model & Prequential Two-Expert Aggregation**:
   - **Chance-Crossing Parameterization**: Set $s = e^{\kappa/2} > 0$, $b = a / s$, so $g = z_\alpha + s(z - z_\alpha + b)$ and $\Phi(g) \le \alpha \iff z + b \le z_\alpha$. Fit directly in $(\mu, h, b, \kappa)$ with exact normalized observation density, compressed sufficient statistics $(n, \bar{y}, \mathrm{SSE}, E)$, and Jacobian prior $p(b, \kappa) = s\,p_{\rm old}(sb, \kappa)$ ($\log\text{Jac} = \kappa/2$).
   - **1D Scalar Admission Integral**: Condition the joint Gaussian $(\mu, h, b, \kappa)$ on $h$ alone (`kappa` drops out of classification!):
     $$\pi_T = \mathbb{E}_h\!\left[\Phi\!\left(\frac{z_\alpha - u(m_\mu - \tau) - m_b}{\sqrt{u^2 C_{\mu\mu} + 2u C_{\mu b} + C_{bb}}}\right)\right], \qquad u = e^{-T(h)/2},$$
     evaluated via vectorized adaptive 1D subdivision near crossings + rigorous outward-rounded interval fallback whenever straddling `0.75` (completely eliminating 3D $96^3$ quadrature and the `5,521 s` runtime blow-up!).
   - **Prequential Two-Expert Aggregation**: Maintain ONLY two deployable endpoint models — Gaussian $G$ and Crossing-Tilted $T$ — initialized at $w_{G,0} = w_{T,0} = 0.5$ and updated strictly prequentially on the observed exceedance bit $I_t = \mathbf{1}\{Y_{3,t} > \tau\}$ using each law's integrated predictable Bernoulli forecast $p_{m,t}(I_t)$:
     $$w_{m,t+1} = \frac{w_{m,t} p_{m,t}(I_t)}{\sum_l w_{l,t} p_{l,t}(I_t)}, \qquad L_{\rm agg} \le \min(L_G, L_T) + \log 2.$$
   - **Coherent Shared Latent Model Index**: $\pi = \sum_m w_m \pi_m$, joint pair failure probability $= \sum_m w_m P_m(i,j\text{ both fail})$, count-experiment atoms concatenated with weights $w_m w_{m,\ell}$, maximizing acquisition ONCE after mixing (ZERO interior refit!).

3. **Shared Foundation 3 — Exact Pre-Polish Joint Retention**:
   - Keep 640 proposals, projected integer lines, and 4 polish origins. Evaluate exact full-model screening score (`predict_menu` — fast via 1D crossing + cached algebra) on the raw pool **BEFORE** picking the 4 polish seeds, polish once, and rank paid and fresh sites **jointly** (`screen_mode="joint"` default; `separate_fast` retired). Preserve canonical PSD root, per-row martingale eligibility mask, cancellation-free Abel area increments, and exact integer tie-breaking (including `Commit` and flat openings).

4. **Recommended Flagship — `Route R` (`FH-HetKG-R`: Report-Switching Knowledge Gradient + Symmetric Adaptive Opportunity Pricing)**:
   - **Coupled Posterior Scenarios & Local Report Family**: At each review, freeze $L = 32$ deterministically stratified coupled posterior scenarios $\ell$ (shared latent model index $m \in \{G, T\}$ + shared posterior feature draws across current paid report $C$, alternative paid report $D$ maximizing lower strip score after deleting $C$'s largest exclusive contributor, and each job $j$). Local report family $\mathcal{R}_j(0)$ contains $\{\emptyset, C, D, C\setminus\{j\}\}$ (plus paid insertions $C\cup\{j\}, D\cup\{j\}, \{j\}$ at $t=0$ if $j$ is paid, or ONLY after purchase $t \ge 1$ if $j$ is unopened).
   - **Exact Realized Physical Utility**: Precompute $u_{\ell S} = U_\beta(S; \ell)$ using the exact exclusive-deletion physical utility formula. At count state $n$:
     $$w_\ell(n) = \frac{w_\ell \prod_k p_{\ell k}^{n_k}}{\sum_r w_r \prod_k p_{rk}^{n_k}}, \qquad V_j(n) = \max_{S \in \mathcal{R}_j(n)} \sum_\ell w_\ell(n) u_{\ell S}.$$
     *Zero-Illusion Property*: Every fixed report's conditional expected utility is a martingale, so an unchanged optimal paid report automatically has **0** expected information gain.
   - **Symmetric Adaptive Opportunity Pricing (Fractional Snell / Dinkelbach Stopping)**:
     $$\rho^* = \max_{j,\, 1 \le T \le h} \frac{\mathbb{E}[V_j(N_T)] - V_j(0)}{\mathbb{E}[T]}, \qquad W_j(n; \rho) = \max\!\left\{V_j(n),\; \sum_k P_k(n) W_j(n+e_k; \rho) - \rho\right\},$$
     solving $Z(\rho) = \max_j \{\sum_k P_k(0) W_j(e_k; \rho) - \rho - V_j(0)\} = 0$ in 3–5 Dinkelbach iterations (~5–10 ms) with exact bracketed residual certificate $|\rho - \rho^*| \le |Z(\rho)|$ and LP upper bound.
   - **Residual-Coupled Challenger (`FH-HetKG-R-Joint`) & Nested Control (`FH-HetKG-R-Joint0`)**: Cross $I = \mathbf{1}\{Y_3 > \tau\}$ and $M = \mathbf{1}\{Y_2 > m_{2,0}\}$ into 4 symbols via a Gaussian copula with prequentially fitted $\rho_c$ vs fixed $\rho_c = 0$ (measuring true incremental residual coupling cleanly).

5. **Competing Hypothesis — `Route S` (`FH-HetKG-S`: Structural Repair of Finite Portfolio + Single Objective-2 First-Draw Sign)**:
   - Uses identical shared v7.2 1D crossing+aggregation law, exact pre-polish joint retention, centered `SingleH` integer deletion portfolio, and **single** objective-2 first-draw sign $B_\pm(u, t)$ with exact correlation $\rho_t = v / (s_t \sqrt{v + \nu})$ (no mark if deterministic `v == 0`).

6. **Matched v7.2 Mechanism Identification Panel (`330` runs = 6 cells `ED/MG/RZ × {300, 800}` × 11 arms × 5 dev seeds `100..104`)**:
   - **Core 2×2 Factorial** (identical shared law, exact pre-polish joint screen, 4 constraint bins):
     `FH-HetKG-Control` (Geometric + Integer) | `FH-HetKG-PriceOnly` (Geometric + Rate $\rho^*$) | `FH-HetKG-RewardOnly` (Report + Integer) | **`FH-HetKG-R`** (Report + Rate $\rho^*$).
   - **Challengers & Controls**: `FH-HetKG-S` (Route S), `FH-HetKG-R-Joint` (4-symbol copula), `FH-HetKG-R-Joint0` ($\rho_c = 0$), `FH-HetKG-R-Commit` (fixed-duration commit under Route R payoff), `FH-HetKG-R-OneDraw` (1-draw-then-replan control), `FH-HetKG-R-Gauss`, `FH-HetKG-R-Hom`.
   - **Surviving Candidates -> Remaining 3 Synthetic Cells** (`HD-Skewed-20`, `HD-Spectral-30`, `Homo-Null-20` `B=500`) before any 17-cell Stage-2E expansion.
   - **Explicit Research Stop Rule**:
     - If `Route S` closes operational + RZDT2 deficits -> select simpler `Route S`.
     - If report payoff or adaptive price closes them -> promote `Route R`.
     - If `OneDraw` matches/beats adaptive stopping -> drop recourse as headline empirical claim.
     - If neither route closes both operational deficits while protecting RZDT2 -> pause architecture expansion and escalate to user for stop-loss decision.

### 2.5 Negative-Result Memory (Falsified in Rounds 2–13, Never Repeat)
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
25. Separate fast approximate pre-polish opening screen (`_fast_proposals` + wholesale opening protection in `v7.1`, changed 15/108 matched actions despite `exact_top1_in_retained = 100%`, costing `-0.184` HV on `ED-Staff-24`).
26. Interior mixed-tilt refit ($0 < \lambda < 1$) + 3D `order 32->64->96` tensor quadrature (`_mixed_admission` in `v7.1`, shadow-vs-deployed statistical mismatch AND `5,521 s` runtime explosion on `Het-RZDT2 RawTilt s=102`).
27. Unmodified posterior-mean geometric paid proxy $(\bar{A}_b - \bar{A}_0)r(\pi_0)$ (`v7.1`, awards `+0.0351` illusionary value when optimal report cannot switch) AND naive replacement by constant latent area $\mathbb{E}[A(\Theta)]$ (`LatentPilot`, crushed Microgrid utility on 5/5 seeds).
28. Operational recourse claim under v7.1's deployed geometric+integer stopping policy (rejected by matched `Commit` on both `B=800` operational cells).
29. Simple first-draw objective-2 sign logistic correction of next constraint bin (negative LOO log-score on all 3 problems: `-0.00216` ED, `-0.00328` MG, `-0.00184` RZ).
30. Standalone count-grid / Snell-stopping-recourse `FH-HetKG` (`v3–v7.2`) operational flagship (`Round 15`, `direction_refuted`: all 11 v7.2 arms lost to frozen parent `SHetKG` on `ED-300`, `ED-800`, and `MG-800`; all 4 operational recourse screens failed; `Route R` `0W/5L` vs `SHetKG` on `ED-800` HV; operational adaptive within-site stopping retired as headline manuscript claim).
31. `Route S` (`FH-HetKG-S`, single obj-2 first-draw sign + geometric portfolio) on multi-island and microgrid benchmarks (`Round 15`, `0/5` islands on `Het-RZDT2 B=300` `HV 0.5758`, `2/5` at `B=800` `HV 0.7465`, `0W/5L` vs `SHetKG`; collapsed on `Microgrid` `0.0016 / 0.0082`).
32. Finite-scenario (`L=32`) report-switching KG when current report `C` is empty or likelihood ratios are bounded (`Round 15`, proved structurally zero even as `L -> inf` whenever `prior_odds * M^h <= 3`, e.g., `p=0.1, M=1.5, h=8 -> 2.848 < 3`; caused `dHV = -0.180, dCVR = +0.415` on `ED-300` and `31/194` to `93/224` uniform tie draws; `L=32` vs `64` root agreement `0.32–0.76`).
33. Unverified end-to-end 5–8× runtime speedup promises from isolated rank-1 Woodbury caching without full-pipeline profiling (`Round 15`, Amdahl math: `714 s -> <100 s` requires `>86%` removable time or `>98.3%` share for an 8× local speedup).
34. Legacy `SHetKG` mean-Pareto terminal selector `select_bayes_optimal_frontier` & unadjusted Jensen assumption under hard eligibility (`Round 15`, verified counterexample: `A=(0.1,0.1), p=0.76` dominates `B=(0.2,0.2), p=1.0`, yet `U(A)=0.0324` vs `U(B)=0.6400`; hard admission cutoff creates a `0.075` upward jump and `-0.0375` limiting loss as `rho -> 0+` that any analytic KG must explicitly model).

---

## 3. Strict Dev / Confirmation Isolation & Hard Go/No-Go Acceptance Gates (Unchanged!)

- **Dev Split (Design & Hypothesis Selection ONLY)**: Seeds **`100..104`** (5 seeds).
- **Inspected Legacy Split (NEVER Reused as Untouched!)**: Seeds `200..219`.
- **Frozen Blind Confirmation Split (Touched ONCE After SHA-256 Freeze + Tier-1 & Tier-2 Audits!)**: Brand-new untouched seeds **`300..319`** (20 seeds).

### Stage-2 Dev Hard Go/No-Go Gates (Evaluated on Same Frozen `HEAD`, Dev Seeds `100..104`)
1. **G1 (Operational Dominance)**: On `ED-Staff-24` and `Microgrid-BESS-24` ($B=300, 500, 800$), beat BOTH parent `SHetKG` AND same-build `FixedStage` in $U_\beta$ and CVR with $\ge$ OOS HV, AND beat all 5 external baselines at $B=800$ (higher HV & $U_\beta$, no higher CVR) — 22/22 comparisons. *(Additional recourse screen: positive mean HV & $U_\beta$ vs matched `Commit` on both `B=800` ops cells with no CVR increase, 0 fallbacks, and stable LOO paired utility.)*
2. **G2 (`Het-RZDT2` Multi-Island Recovery)**: Exceed `92%` HV at $B=300, 500, 800$ and beat `SAASBO-cMOO`, parent `SHetKG`, AND same-build `Hom` (report `.95`, `.99`, and strict two-island recovery counts).
3. **G3 (Zero Ablation Inversion, Null Control & Calibration)**: `0/73` joint HV–$U_\beta$ ablation inversions (`Hom`, `Gauss`, `Unrep`, `FixedStage`, `NoBasis`), strict HV & CVR advantage over honest same-build `Gauss` on 8/8 skewed/ops cells (reporting exact zero-CVR ties honestly), `Homo-Null-20` `< 1%` HV gap vs `Hom` with exact rational `CVR <= 1/100` at both budgets, 6/6 operational HV & $U_\beta$ wins vs `Hom`, and `HD-Spectral-30` physical `logvar3_rmse <= 0.35` (`B=300`) and `<= 0.33` (`B=500`).
4. **G4 (Lean Complexity & Speed)**: Historical gate `< 150 s` & `>= 4×` faster than `SHetKG` (`714.0 s`), PLUS tighter pooled `B=800` engineering target `< 100 s` (Route R stretch `< 60 s`, flag any run `> 250 s`).
5. **G5 (Zero Cheating & Rigorous Theory Alignment)**: 100% complete receipts with exact rational CVR denominators, scenario resolution stability checks, and calendar accounting + independent `read-only` Codex forensic audit + ChatGPT Web `6.3 Astra Pro` Tier-2 sign-off BEFORE touching `300..319`.

---

## 4. Target *Operations Research* Theory & Publication Plan (Updated for v7.2!)
1. **Theorem 1 (1D Chance-Crossing Compression, Prequential Regret & Prefix-Locked RKHS Band)**: Exact sufficient-statistic compression $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$ under the crossing parameterization $b = a / e^{\kappa/2}$ with exact 1D scalar admission integral over $h$; exact telescoping prequential regret $L_{\rm agg} \le \min(L_G, L_T) + \log 2$ for two-expert exceedance aggregation on the live adaptive sequence; separate prefix-locked finite-feature RKHS confidence band.
2. **Theorem 2 (Arbitrary-Dependence Strip-Coverage Utility Identity & Returned-Path Two-Cover Certificate)**: Unchanged exact expected-$U_\beta(S)$ identity + $O(K_{\rm front}^3)$ pair-state DP lower/upper bounds under coherent shared latent model index.
3. **Theorem 3 (Flagship OR Contribution — Report-Switching Knowledge Gradient & Fractional Snell Adaptive Opportunity Pricing [`Route R`] vs Centered Signed Stopping [`Route S`])**:
   - Under `Route R`: Zero-illusion martingale property of fixed-report expected utilities; submartingale optimality of the frozen report-switching envelope $V_j(n)$; exact uniqueness, monotonic Dinkelbach convergence, error certificate $|\rho - \rho^*| \le |Z(\rho)|$, and LP upper-bound duality for the symmetric adaptive opportunity price $\rho^* = \max_{j, 1 \le T \le h} (\mathbb{E}[V_j(N_T)] - V_j(0)) / \mathbb{E}[T]$ (weakly dominating fixed-duration commitment on identical jobs; explicitly scoped to the frozen coupled-scenario experiment).
   - Under `Route S` (if simpler route wins): Exact 2-branch Owen's-$T$ signed stopping optimality against integer deletion curves with sup-norm LP certificate.
4. **Theorem 4 (Almost-Sure Finite-Lattice Recovery & Finite-Budget HV Loss Decomposition)**: Almost-sure Pareto recovery under paid $O(\sqrt{B})$ full-support audits, shrinking empirical-neighborhood safeguard, and growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$ (explicitly separating training-to-OOS distribution shift from optimization error).
5. **Manuscript & EC**: Upon `code_stage_complete` + blind `300..319` confirmation, hand off to `paper-writing-relay` anchored to *Operations Research* exemplars in `E:\从Dell移动到X1\OR-JOC文献`.
