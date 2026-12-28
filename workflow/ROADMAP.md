# Research Roadmap: *The Value of Replacing a Risky Pareto Recommendation* (`RPR-HetKG` / `s_hetmoo_v8` — Option A Bounded Research Charter) for *Operations Research*

> **[ROUND 16 STAGE-A0 STOP-LOSS — 2026-12-28]**: Unanimous Neon + ChatGPT Web `6.3 Astra Pro` (`FREEZE_V8_ENFORCE_A0_VETO_PIVOT_TO_STRUCTURAL_OR`) Stage-A0 freeze on `RPR-HetKG` (`s_hetmoo_v8`, commit `921a373`, Codex `read-only` audit `PASS P0=0`, `111/111 pytest -W error`, `0/20` protected dirs modified, `0/130` Stage A1 runs, `0` blind `300..319` runs). Pre-registered `A0.3b` triggered a formal MG veto (`10.198%`, 95% Fieller LCB `10.142% > 10.0%`, `stable=True`; later-4-state regret `28.57% ED / 50.44% MG / 68.48% RZ`), `A0.4 < 100 s` remained unpassed (`105.46 s` Pass-5 idle), and offline 16-scramble causal attribution proved `117.19%` (95% LCB `116.89%`) of the MG `frac=0.25` gap comes from `U_excl = U_cov + 3 B_{>=2}` redundancy arbitrage (Propositions 1–4 verified). Paused at `direction_refuted --strategic-fork` awaiting user sign-off on [RPR_HetKG_R16_Decision_Brief.md](03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/RPR_HetKG_R16_Decision_Brief.md).
>
> **[CHARTER RATIFICATION — 2026-12-28]**: Following the unanimous Round-15 `direction_refuted` verdict on the standalone count-grid / Snell-stopping-recourse `FH-HetKG` (`v3–v7.2`) flagship, the user formally authorized **Option A** (new bounded parent-based research charter). Operational within-site adaptive stopping (`v3–v7.2`) is permanently retired as a headline claim. Blind confirmation `seeds 300..319` remain strictly sealed (`0` runs executed). All **20 protected directories** remain untouched (`0` edits).

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Precursor Snapshots: `c682a03` (`OR-v14` `SHetKG`, 6,560-run results on `200..219`), `cb47fc5` (full local archive snapshot), `aeff15a` (`FH-HetKG` v3.0), `5a19d11` (`v4`), `d6aa563` (`v5`), `5865618` (`v6`), `edd602c` (`v7`), `c6cd8c3` (`v7.1`), `8ff2332` (`v7.2` 510/510 certified mechanism panel), `6323cae` (Round-15 unanimous `direction_refuted` + Option A sign-off brief).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/04_triage_decision.md](03_diagnosis/batch_015_v72_mech_pilot_100_104/04_triage_decision.md)
  - [workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Verdict.md](03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Verdict.md)
  - [workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Stop_Loss.md](03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Stop_Loss.md)
  - **Unpublished Precursor Exclusion Rule**: Tan's unpublished Word drafts (`Section1and2/3and4/5and6(20221021)-Tan.docx`) are strictly internal writing/style reference only; ZERO citations, comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), or experimental results from them may enter the final manuscript or Electronic Companion.
- **Frozen Benchmarks, Operational Simulators & External Comparators (100% Untouched — ZERO Edits Permitted)**:
  - Synthetic 10-problem suite (`s_hetmoo_2026/benchmarks/synthetic_suite.py`): `Het-RZDT1` ($d=5$), `Het-RZDT2` ($d=5$, disconnected two-island feasible PF), `Het-RZDT5-Smooth` ($d=5$), `HD-Sparse-20`, `HD-Sparse-50`, `HD-Nonlin-20`, `HD-Spectral-30`, `HD-Spectral-30-Permuted`, `HD-Skewed-20`, `Homo-Null-20`.
  - Real 24D operational simulators:
    - `ED-Staff-24` (`s_hetmoo_2026/engineering_cases/ed_staffing_24.py`): 24-hour Emergency Department staffing queueing simulator ($\tau=\log(0.80)$, $\alpha=0.05$; objective 0 piecewise-affine staffing+ramp cost).
    - `Microgrid-BESS-24` (`s_hetmoo_2026/engineering_cases/microgrid_bess_24.py`): 24-hour commercial microgrid battery dispatch simulator ($\tau=3.65$ MW feeder peak, $\alpha=0.05$).
  - Five faithful published external comparators (`s_hetmoo_2026/baselines/sota_baselines.py` — NEVER simplify or modify!):
    1. `BoTorch-qLogNEHVI` (Daulton et al. 2021, *NeurIPS* `arXiv:2105.08195`; Ament et al. 2023, *NeurIPS* `arXiv:2310.20708`).
    2. `MORBO-c` (Daulton et al. 2022, *NeurIPS* `arXiv:2106.12639`).
    3. `SAASBO-cMOO` (Eriksson & Jankowiak 2021, *UAI* `arXiv:2103.00349`).
    4. `hetGP-cParEGO` (Binois, Gramacy & Ludkovski 2018, *JCGS* `arXiv:1611.05902`).
    5. `SK-MOO-MOCBA` (Ankenman, Nelson & Staum 2010, *Operations Research* `doi:10.1287/opre.1090.0754`; Lee et al. 2010, *IIE Trans.*).
  - **Protected Directories (20 total — ZERO modifications permitted)**: `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/` (frozen parent `SHetKG`), `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `s_hetmoo_v6/`, `s_hetmoo_v7/`, `s_hetmoo_v7_1/`, `s_hetmoo_v7_2/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`, `cluster/fh_hetkg_v6_dev_20261227/`, `cluster/fh_hetkg_v7_dev_20261227/`, `cluster/fh_hetkg_v7_1_dev_20261227/`, `cluster/fh_hetkg_v7_2_dev_20261227/`.
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes: `slurm_node001` through `slurm_node006` (task venv `/home/zhengliang01/shetmoo_venv/bin/python`).
  - **Hard Rule**: Dispatch ALL HPC compute tasks strictly to `slurm_node001..slurm_node006` via `scheduleurm` Slurm leases; NEVER use direct non-slurm `node001..007`; aggregate remotely and pull compact summaries only.

---

## 2. Option A Scientific Charter: *The Value of Replacing a Risky Pareto Recommendation* (`s_hetmoo_v8/` / `RPR-HetKG`)

### Core *Operations Research* Thesis
Keep our frozen parent `SHetKG` (`s_hetmoo_v2`, which already beats all 5 external baselines in 13/17 dev cells on HV) as the controlled operational search & Woodbury–REML conditioning backbone (imported cleanly via an isolated sibling adapter in `s_hetmoo_v8/` with zero edits to `s_hetmoo_v2/`), and replace the decision mathematics strictly where proven inadequate with **four theorem-backed pillars**:

1. **Controlled Backbone (Fixed Across New Arms — Zero Ad-Hoc Tuning)**:
   - Fixed single physical reference normalized to $(1,1)$ via one fixed positive affine scaling per objective (multiply back by fixed scale product to report physical $U_\beta$; zero dynamic reference or padded improvements).
   - Paid initialization + 6 pure-error anchor pairs, 1,600 proposals (`_generate_candidates` geometry), 3 polish origins, parent 15/25 refit cadence & basis competition, passive trace (no trace-triggered refits), separate search/simulation RNG streams, charged $O(\sqrt{B})$ full-support audits + shrinking empirical safeguard.
   - Exact fixed-hyperparameter rank-1 Woodbury repeat/append updates & cached-kernel monotone upper-bound pruning verified against the unmodified parent (`<= 1e-9` on well-conditioned fixtures; legacy-jitter discrepancy explicitly separated and documented).

2. **Theorem 1 (1D Chance-Crossing Compression & Prequential Two-Expert Aggregation)**:
   - Crossing parameterization $g = z_\alpha + e^{\kappa/2}(z - z_\alpha + b)$ ($\Phi(g) \le \alpha \iff z + b \le z_\alpha$) with exact normalized site likelihood ratio (no data double-counting!) and 1D conditional Gaussian admission integral over $h$.
   - Prequential two-expert $G/T$ exceedance aggregation $w_{m,t+1} \propto w_{m,t} p_{m,t}(I_t)$ satisfying exact predictable log-loss regret $L_{\rm agg} \le \min(L_G, L_T) + \log 2$.
   - Exact first/second moments $\bar Q = \mathbb{E}[Q]$, $\mathbb{E}[Q^2]$ via Owen's $T$ ($\Phi(a) - 2 T_{\rm Owen}(a, 1/\sqrt{1+2v})$) mixed across experts before taking $\lambda = \operatorname{Var}(Q)/(\bar Q(1-\bar Q))$ and working signal correlation $\rho_b^2 = b\lambda/(1+(b-1)\lambda)$ for $b \in \{1, 2, 4, 8\}$.

3. **Theorem 2 (Exact All-Deletions Robust Pareto Optimization in $O(m^2 \log m)$)**:
   - Replaces `SHetKG`'s suboptimal mean-Pareto selector (counterexample: $A=(0.1,0.1), p_A=0.76$ dominates $B=(0.2,0.2), p_B=1$, yet $U(A)=0.0324 < 0.6400=U(B)$).
   - Uncapped eligible antichain DP over ALL paid in-box sites with $p_i \ge c = 1-\beta = 0.75$ (retaining safer dominated alternatives!), with conservative two-cover strip charge $L(i,j,k) = (x_k - x_j)[(y_i - y_j)(p_j - c)/\beta + (1 - y_i)\max(p_i, p_j)]$ and upper bound $H_2$.
   - Simultaneous all-deletions identity via forward $D(j,k)$ and backward $H(i,j)$ sweeps:
     $$d_r = \max_{i < r < j,\, (i,j)\text{ valid}}\{D(i,j) + H(i,j)\},$$
     implemented via convex-hull queries + interval maximum updates in $O(m^2 \log m)$ time and $O(m^2)$ space (verified against cubic recurrence and exhaustive enumeration).

4. **Theorem 3 (Threshold-Correct Analytic Report-Switching Valuation $I_{jb}$ & Certified Pruning Bound)**:
   - Replaces `L=32` scenario sampling and Snell within-site stopping with an **exact analytic report-replacement index** under the frozen single-site Gaussian working experiment $P' = \Phi((q + \rho_b Z)/\sqrt{1-\rho_b^2})$ and independent updated objectives $(X,Y)$.
   - Partitioning on breakpoints of $C\setminus\{j\}$, exact truncated-normal moments yield convex piecewise-affine $B_R(p')$ with explicit **upward eligibility jump** $J_R = [B_R(c) - d_j]_+$ (capturing the verified `0.075` jump / `-0.0375` limiting forced-deletion loss as $\rho \downarrow 0^+$!).
   - Exact closed-form Owen-$T$ / `bvnorm` expectations $T(t) = \Phi(z_t)$ and $K(t) = \Phi_2(q, z_t; \rho) - t\Phi(z_t)$ (fixing `s_hetmoo_v2`'s `3.84e-5` near-singular quadrature bug) yield:
     $$I_{jb} = \frac{d_j - V + \sum_R w_R\left[J_R T(c) + s_R K(c) + \sum_\ell \Delta s_{R\ell} K(t_{R\ell})\right]}{b}, \quad b \in \{1, 2, 4, 8\}.$$
   - Empty-front analytic reduction $I_{jb} = \mathbb{E}[(1-X)_+(1-Y)_+] K(c)/(\beta b)$ with log-domain tail + continuous probit-margin EI lexicographic tie-breaker on true numerical zero ties.
   - Certified pruning upper bound $I_{jb} \le [d_j - V + T(c)\mathbb{E}[(1-X)_+(1-Y)_+]]/b$ (zero false pruning, including all 3 polish origins).
   - **Receding single-draw execution**: Execute ONE simulation call on the maximizer of $I_{jb}$ (NO Snell-stopping headline claim!), recondition, and replan; compare against matched `A11-Commit` (which commits the selected $b$ calls) purely as a replanning-vs-commitment control.

5. **Theorem 4 (Almost-Sure Finite-Lattice Recovery & Finite-Budget Loss Decomposition)**:
   - Charged $O(\sqrt{B})$ full-support audits + shrinking empirical safeguard enforcing $\pi_i \to 1$ on truly feasible sites -> almost-sure optimal feasible HV recovery on the finite lattice under the training law + telescoping search/admission/selection/OOS-shift loss decomposition.

---

## 3. Staged Verification & Hard Stop-Loss Protocol (Zero Scope Creep!)

### Stage A0 — Mandatory Verification, Regret & Profiling Gate (BEFORE Stage A1's 130 Runs!)
1. **A0.1 (Unmodified Parent Profiling & Exact Cache Equivalence)**:
   - Profile unmodified `SHetKG` (`s_hetmoo_v2`) passively with exclusive scopes (`kernel_opt`, `var_fit`, `tail_fit`, `recondition`, `candidate_gen`, `candidate_pred`, `acquisition`, `polish`, `simulation`, `terminal`) on real Slurm hardware (`ED-800`, `MG-800`, `RZ-800`).
   - Verify cache-only equivalent produces identical discrete decisions outside certified ties (`<= 1e-9` error on matched equations) and separate any dense-prediction legacy jitter correction cleanly.
2. **A0.2 (Exact Mathematics & Regression Suite)**:
   - Exhaustively verify $O(m^2 \log m)$ all-deletions DP vs cubic DP and brute-force enumeration (`2,187` archives, `13,122` queries, `75,087` paths, plus `0.0324` vs `0.6400` counterexample).
   - Verify analytic $I_{jb}$ vs high-accuracy adaptive integration (`< 1e-9`), including the `0.075` jump / `-0.0375` limiting loss, `p=0,1`, `rho=0,1`, `rho=0.99999`, zero noise/variance, rare-event log-domain ordering, and zero false pruning.
3. **A0.3 (Frozen-State Same-State Action Regret & End-to-End Runtime Feasibility)**:
   - Measure same-state action regret of Theorem 3 vs high-resolution coupled-posterior full-DP reference at post-init fractions `{0, 0.25, 0.50, 0.75, 0.95}` (veto if LCB on relative regret `> 10%` of positive reference gain in any operational cell) + frozen-state generator coverage (`640` vs `1,600`).
   - Profile complete end-to-end `A11` at `B=800` on Slurm hardware; **if measured unavoidable work already violates `< 100 s` pooled `B=800` mean, STOP at Stage A0** (do NOT cheat by shrinking proposal geometry or skipping refits!).

### Stage A1 — Minimum Informative Panel (130 Slurm Runs ONLY After Stage A0 PASS + Codex `read-only` Audit)
- **4-Arm 2×2 Factorial** × 6 cells (`ED/MG/RZ × {300, 800}`) × 5 dev seeds (`100..104`) = 120 runs, PLUS `A11-Commit` on `ED-800` & `MG-800` = 10 runs (**130 runs total**):
  - `A00` (`Parent SECTP` + `Scalar exclusive-area control`)
  - `A10` (`Crossing G/T` + `Scalar exclusive-area control`)
  - `A01` (`Parent SECTP` + `Threshold-correct analytic report switch`)
  - **`A11`** (`Crossing G/T` + `Threshold-correct analytic report switch` — **SOLE PRESPECIFIED FLAGSHIP**)
  - `A11-Commit` (`A11` winner & duration $b$, committed before replanning — execution control ONLY)
- **Hard Unrounded Survival Thresholds for `A11`** (NO retrospective promotion of `A01`/`A10`; if `A11` fails, **FREEZE AND STOP**!):
  - `ED-300`: `HV >= 0.52786474`, `U > 0.20890349`, `CVR < 0.37777778`
  - `ED-800`: `HV > 0.61760256`, `U > 0.25832843`, `CVR < 0.15079365`
  - `MG-300`: `HV >= 0.00567853`, `U > 0.00211190`, `CVR < 0.44`
  - `MG-800`: `HV > 0.01714441`, `U > 0.011412998`, `CVR < 0.04`
  - `RZ-300`: `HV >= 0.98`, `U > 0.50052422`, `CVR = 0`, 5/5 both islands (mean loss `<= 0.01` on parent-success seeds)
  - `RZ-800`: `HV >= 0.99`, `U > 0.49804382`, `CVR = 0`, 5/5 both islands (mean loss `<= 0.01` on parent-success seeds)
  - Zero operational terminal fallbacks; positive LOO paired `U` vs both `SHetKG` and `A11-Commit` at both `B=800` operational cells; `A11 > A10` on `RZ` utility and non-negative on `B=800` ops; pooled `B=800 < 100 s`; zero support/admission/receipt errors.

### Stage A2 — Only After Stage A1 Survival
- Run remaining 3 synthetic sentinels (`B=500`) -> full 17-cell Stage-2E matrix under exact preserved **G1 (22/22), G2, G3 (0/73, 8/8, 6/6, null `<= 1/100`, spectral RMSE), G4 (`< 100 s`), G5** + Codex `read-only` + ChatGPT Web `6.3 Astra Pro` sign-off -> ONLY THEN open blind confirmation **`seeds 300..319`** -> hand off to `paper-writing-relay`.

---

## 4. Negative-Result Memory (Falsified in Rounds 2–15 — Never Repeat)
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
16. 3-node Gauss-Hermite continuous recourse integration (`v6`).
17. 5-node GH admission integration (`v6`).
18. Unconditional promotion of `OptAnchor`, `AlwaysTilt`, or oracle arm combinations (`v6`).
19. Hard binary `D^{T-N} > 0` tail switch (`v6`).
20. Path B `TwoSite` paired-probe contingent portfolio (`v7`, permanently retired).
21. All-coordinate `noise > 0` guard and unconditional median `split > 0` objective binning (`v7`).
22. Uncentered Bellman propagation of full outside values $F_{-j}(H-t)$ (`v7`).
23. Unregularized `clip(num/den, 0, 1)` tilt selector without null-variance shrinkage (`v7`).
24. Non-canonical eigenvector factor `U sqrt(Lambda)` in `constraint_atoms` (`v7`).
25. Separate fast approximate pre-polish opening screen (`_fast_proposals` in `v7.1`, `-0.184` HV on ED).
26. Interior mixed-tilt refit ($0 < \lambda < 1$) + 3D `order 32->64->96` quadrature (`v7.1`, `5,521 s` blow-up).
27. Unmodified posterior-mean geometric paid proxy & naive constant-latent-area replacement (`v7.1`).
28. Operational recourse claim under v7.1 geometric+integer stopping (`v7.1`).
29. Simple first-draw objective-2 sign logistic correction of next constraint bin (`v7.1`).
30. Standalone count-grid / Snell-stopping-recourse `FH-HetKG` (`v3–v7.2`) operational flagship (`Round 15`, `direction_refuted`; operational within-site stopping retired as headline claim).
31. `Route S` (`FH-HetKG-S`) on multi-island and microgrid benchmarks (`Round 15`, `0/5` & `2/5` islands on `Het-RZDT2`, Microgrid collapse).
32. Finite-scenario (`L=32`) report-switching KG when current report `C` is empty or likelihood ratios are bounded (`Round 15`, structurally zero even as `L -> inf`; caused `31/194–93/224` uniform tie draws on ED).
33. Unverified end-to-end 5–8× runtime speedup promises from isolated rank-1 caching without full-pipeline profiling (`Round 15`).
34. Legacy `SHetKG` mean-Pareto terminal selector `select_bayes_optimal_frontier` (`0.0324` vs `0.6400` counterexample) & unadjusted Jensen assumption under hard eligibility (`-0.0375` limiting jump loss).
35. Single-site frozen-archive analytic report-switching acquisition (`s_hetmoo_v8` Theorem 3) as a standalone flagship under legacy $U_{\mathrm{excl}}$ (`Round 16`: formal Stage-A0 MG veto `10.142%` LCB `> 10%`, later-4-state coupled regret `28.57% ED / 50.44% MG / 68.48% RZ`, and Proposition 2 proves relative coupled regret $\to 100\%$ even as cross-site correlation $r \to 0$).
36. Unmodified exclusive-area penalty utility $U_{\mathrm{excl}} = \frac{H_+ - cH}{\beta} + \lambda B_{\ge 2}$ treated as redundancy-invariant (`Round 16` Proposition 1 & offline 16-scramble causal proof: $\lambda B_{\ge 2}$ reimburses multiply-covered failures, explains both the `-0.0375` discontinuity and `117.19%` [95% LCB `116.89%`] of the MG `frac=0.25` gap via `{226, 211}` twin-pair arbitrage).
37. Fixed correlation-cutoff heuristics to repair single-site coupled regret (`Round 16` Proposition 2 corollary: `87.40%` relative regret persists even at paid loading $10^{-8}$ when paid sites approach the eligibility surface; screening requires distance to the eligibility threshold as well as correlation).
