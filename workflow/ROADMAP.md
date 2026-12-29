# Research Roadmap: *Structurally-Compressed Adaptive-Partition Heteroscedastic Knowledge Gradient (`SCAP-HetKG`)* — Tan-Inherited Algorithm Pivot (2026-12-29)

> **[STAGE-2A COMPLETE (`300/300`, `60/60` SLURM SHARDS) + TIER-W RULING (`CONDITIONAL_GO_STAGE_2A_R2 · HOLD_STAGE_2B`) → ROUND 20 STAGE-2A-R2 BUILD & 200-RUN PILOT — 2026-12-29]**: Completed 300/300 Stage-2A Slurm-lease competing-route pilot (`8e285b9`, `MERGE_CERTIFICATE_STAGE2A.json` complete=True). `SCAP-A` won overall rank (`1.80`, `47.3s` mean) and crushed `Het-RZDT2` (`HVr 0.973->0.992, CVR 0.00-0.01`), `ED-Staff-24 B=500` (`+0.2366, CVR=0.00`), and `Microgrid-BESS-24 B=300/500`, but beat all 6 frozen baselines on only `5/17` positive-service cells (`6/17` raw). Forensic probes + ChatGPT Web `6.3 Astra Pro` (max) review (`batch_019/03_web_diagnosis.md`, `SCAP_R2_Review.md`) isolated 4 root causes: (1) `fresh`-first preemption (`94/94` reversals) + revisit starvation (`0–13/500` revisits -> `14–23%` winner's-curse CVR); (2) arithmetic-scale `2*root` shrinkage (`15x–85x` quiet-leaf variance blowup) + CAP depth-2 $\ge 14.88\times$ worst-case floor on `HD-Nonlin`; (3) collapsing 2-param logistic tail slope & `Plan`-`Event` disconnect on `Microgrid-BESS-24`; (4) irreversible positive-gain false splitting (`80` splits across 15 `Homo-Null-20` runs). Adopting **`SCAP_R2_Now.patch` (`1,098` core LOC <= `1,100`)**: harmonic KL-minimizing center $m_C = 2Ru_C/(R+u_C)$, martingale E-value node-local forward split test, 1D calibrated probit shift `b`, unified `Plan`-`Event` marginals + `.75` boundary interleaving, and immediate opposite-payment-class KG comparison. Testing **`SCAP-A` (incumbent) vs `SCAP-C` (structural challenger)** across 20 cells × 5 dev seeds (`200` runs, `40` Slurm-lease shards via `scheduleurm`), governed by frozen `SCAP_R2_Gate.py` (`>= 12/17` positive-service wins, `<= 2` null splits). Blind confirmation **`seeds 300..319`** remain 100% SEALED.

> **[STAGE-1 CLOSED (`PASS · 0 P0 · 0 P1`) → ROUND 19 STAGE-2A SLURM-LEASE COMPETING-ROUTE PILOT — 2026-12-29]**: Isolated core package `s_hetmoo_2026/s_hetmoo_scap/` (`1,099 / 1,100` core physical LOC across 5 files; `1,395` test LOC) passed full independent forensic verification (`02_codex_audit.md` → Cycle-1 → `02_codex_audit_signoff.md` → Cycle-2 → `02_codex_audit_cycle2_signoff.md` + final `NEW P0-C` & `P1-2` closures; `100/100 pytest -W error` in `147.68s`, combined `N=800` wall time `< 160s < 200s`, 0 bytes diff on all 22 frozen/protected directories). Single-seed sanity checks already show `Microgrid-BESS-24 B=500` `HV=0.0291 / CVR=0.000 / U_cov=+0.0195` (`18.0s`), `ED-Staff-24 B=300` `HV=0.4886 / CVR=0.000 / U_cov=+0.2101` (`7.9s`), and `Het-RZDT2 B=800` `HV_ratio=0.994 / CVR=0.000` (`46.0s`). Now launching **Round 19 Stage-2A** via **`scheduleurm` Slurm lease (`slurm_node001, slurm_node002, slurm_node004, slurm_node006`)**: 1-item remote canary -> 300-run competing-route pilot (`SCAP-A`, `SCAP-B`, `SCAP-C` × 6 Stage-2A problems `{300, 500, 800}` + `HD-Spectral-30 {300, 500}` × dev seeds `100..104`). Blind confirmation seeds **`300..319`** remain 100% SEALED.

> **[STAGE-0 TRIAGE COMPLETE → ROUND 18 STAGE-1 BUILD — 2026-12-29]**: ChatGPT Web `6.3 Astra Pro` (max) stress-test (`workflow/01_brainstorm/attachments/SCAP_Stage0_Review.md`, `SCAP_Stage0_Checks.py` EXIT=0) ruled **`CONDITIONAL_GO_STAGE_1 · HOLD_STAGE_2`** and upgraded all 4 core mechanisms before coding: (1) replaced clamped LODO with **precommitted fresh-block contrast likelihood** $\ell(\eta) = \frac{1}{2}\sum_b[k_b\eta(x_b) + T_b e^{-\eta(x_b)}] + \mathcal{R}(\eta)$ across Routes A/B/C; (2) separate per-output variance dictionaries nominated via exact compressed-likelihood score $(h_\perp^\top s)^2/(h_\perp^\top I h_\perp)$; (3) **Architecture I Convex Finite-Horizon Coverage-Loss Allocation** $J(n) = D_{\mathrm{miss}}(n) + \frac{1}{4\beta}\sum_{i\in D} A_i e^{-z_i^2/2}\sqrt{v_i(n)/v_i(0)}$ + **Architecture II Integrated Two-Call Continuation KG**; (4) decisive causal-attribution ablation **`NoCrossSiteVarianceUpdate`** + replacement Theorems 1–4. See [03_stage0_triage_and_stage1_contract.md](01_brainstorm/03_stage0_triage_and_stage1_contract.md).

> **[USER-MANDATED STRATEGIC PIVOT — 2026-12-29]**: Previous Option 1 structural/offline-audit manuscript (`s_hetmoo_2026/paper/or_option1_structural_20261228/`, archived cleanly on GitHub at commits `bdf8ebb`/`1cda34d`/`b613f0e`) deviated from the user's true core vision. We are now cleanly archiving Option 1 as frozen history (0 bytes diff) and pivoting to a **lean, principled, theoretically grounded heteroscedastic simulation optimization algorithm inheriting Tan's 4-module backbone** (parametric basis + orthogonal residual GP, compressed-space adaptive partitioning for heteroscedastic variance learning, chance-constraint handling, and horizon-aware single-charge coverage Knowledge Gradient) with **rigorous convergence & finite-sample error analysis** (Theorems 1–4) and **comprehensive uncheated superiority across HV, GD, IGD, CVR, and $U_{\mathrm{cov}}$** over all 5 unaltered published baselines AND all internal ablations on both synthetic (10 problems) and operational (24D ED-Staff-24 & Microgrid-BESS-24) benchmarks. Full competing-routes blueprint: [TAN_COMPRESSED_PARTITION_HETKG_BLUEPRINT_20261229.md](01_brainstorm/TAN_COMPRESSED_PARTITION_HETKG_BLUEPRINT_20261229.md). Compute dispatch: **`scheduleurm` Slurm-lease ONLY (`slurm_node001..006`)**. Blind confirmation seeds **`300..319`** remain 100% SEALED.

> **[ARCHIVED — OPTION 1 PAPER STAGE COMPLETE — 2026-12-28]**: Complete publication-ready *Operations Research* (Area of Review: *Simulation*) manuscript (`s_hetmoo_2026/paper/or_option1_structural_20261228/main.pdf`, 39 pp.: 36 pp. body + 3 pp. 51/51 verified references) and Electronic Companion (`electronic_companion.pdf`, 17 pp.) passed dual independent blind Tier-S reviews (ChatGPT Web `6.3 Astra Pro` max blind Kill-Argument/Soundness audit + blind 3-Referee/AE/De-AI panel) with unanimous **Minor Revision (`P0 = 0`, `goal_achieved = true`)**, followed by complete closure of all 7 Round-2 minor precision items (`P1-A/B`, `P2-A..E`, `R2-P1.1`, `R2-P2.1..P2.5`), `0` LaTeX warnings/overfulls/undefs across both PDFs, `EXIT = 0` clean-run relative-path scripts (`generate_figures_and_tables.py`, `verify_first_discount_rational.py`), full 5-item pre-submission release gate PASS, **0 new optimization runs**, **0 bytes diff** across all 22 protected directories + `s_hetmoo_cov/` + frozen `review_revision_30f27f0_20261201/`, and **0 unpublished Tan precursor mentions**.

> **[CODE STAGE COMPLETE — 2026-12-28]**: Audited package commit `0332810` (`s_hetmoo_cov`, 7-file SHA-256 digest `34e68a790a004d00b410a378e4b764267b4d003ec24b18b2f53b10d61eaa3ae2`) and Tier-W Dossier commit `16effff` received unanimous **`code_stage_complete`** sign-off from independent `read-only` Codex (`PASS P0=0`, `36/36 pytest -W error` on default PATH & native Lean Clang, `Lean 4.37.1` exit `0` `[propext, Quot.sound]`, `128/128` HPC shards, `15/15` snapshots, `2,899` saved reports, `0/22` protected dirs edited) and ChatGPT Web `6.3 Astra Pro` max (`R17_Code_Stage_Ruling.md` & `R17_Offline_Audit.py`, `35/35` GCC 14.2 & Python fallback passed). **Formally accepted bounded scope**: 1 decisive full-menu counterfactual (`Microgrid-BESS-24 frac=0.25`, `5,337 × 16 × 1,024`) + all 15 frozen snapshots audited via identical-archive terminal selectors (in place of 15 full-menu counterfactuals). Transitioning immediately to **`paper-writing-relay`** (`Operations Research`, `tier_s`, LaTeX) with **0 new optimization runs**, **0 edits to all 22 physical protected directories**, and **sealed `seeds 300..319` (`0` runs)**.

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Milestones: `c682a03` (`OR-v14` `SHetKG`, 6,560-run `seeds 200..219`), `8ff2332` (`v7.2` 510/510 mechanism panel), `6323cae` (Round-15 unanimous `direction_refuted`), `921a373` (audited `P0=0` `s_hetmoo_v8` + 79-shard `A0.3b`), `9595314` (Round-16 unanimous Stage-A0 freeze + `117.19%` offline causal attribution + Option 1 brief).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Verdict.md](03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Verdict.md)
  - [workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/attachments/RPR_HetKG_R16_Verdict.md](03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/attachments/RPR_HetKG_R16_Verdict.md)
  - [workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/RPR_HetKG_R16_Decision_Brief.md](03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/RPR_HetKG_R16_Decision_Brief.md)
  - **Unpublished Precursor Exclusion Rule**: Tan's unpublished Word drafts (`Section1and2/3and4/5and6(20221021)-Tan.docx`) are strictly internal writing/style reference only; ZERO citations, comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), or experimental results from them may enter the final manuscript or Electronic Companion.
- **Frozen Benchmarks, Simulators, External Comparators & Archived Results (ZERO Edits Permitted)**:
  - Synthetic 10-problem suite (`s_hetmoo_2026/benchmarks/synthetic_suite.py`) & 24D operational simulators (`ED-Staff-24`, `Microgrid-BESS-24` in `s_hetmoo_2026/engineering_cases/`).
  - Five faithful published external comparators (`s_hetmoo_2026/baselines/sota_baselines.py`):
    1. `BoTorch-qLogNEHVI` (Daulton et al. 2021, *NeurIPS* `arXiv:2105.08195`; Ament et al. 2023, *NeurIPS* `arXiv:2310.20708`).
    2. `MORBO-c` (local constrained adaptation of Daulton et al. 2022, *UAI*, PMLR 180:493–503, `arXiv:2106.12639`).
    3. `SAASBO-cMOO` (local constrained adaptation of David Eriksson & Martin Jankowiak 2021, *UAI*, PMLR 161:493–503, `arXiv:2103.00349`).
    4. `hetGP-cParEGO` (Binois, Gramacy & Ludkovski 2018, *JCGS* `arXiv:1611.05902`).
    5. `SK-MOO-MOCBA` (Ankenman, Nelson & Staum 2010, *Operations Research* `doi:10.1287/opre.1090.0754`; Lee et al. 2010, *IIE Trans.*).
  - **Prior-Art Anchors for Option 1 Novelty Differentiation**:
    - Classical 2D/3D Hypervolume Subset Selection (HSSP) & Surveys: Bader (2009); Bringmann, Friedrich & Klitzke (2014, *GECCO*, pp. 589–596, `doi:10.1145/2576768.2598276`); Kuhn, Fonseca, Paquete, Ruzika, Duarte & Figueira (2016, *Evolutionary Computation* 24(3):411–425, `doi:10.1162/EVCO_a_00157`); Bringmann, Cabello & Emmerich (2018, *Maximum Volume Subset Selection for Anchored Boxes*, `arXiv:1803.00849`, proving 3D HSSP is NP-hard); Guerreiro, Fonseca & Paquete (2021, *ACM Computing Surveys* 54(6):118, `doi:10.1145/3453474`) — unweighted union area with cardinality cap $|S| \le k$ vs. our reliability-weighted 3D lifted coverage $W(S) = \mathrm{HV}_3(\{(x_i, y_i, 1-q_i)\})$ constrained to a 2D objective-space strict antichain with simultaneous **reoptimized** all-deletions DP (plus Lovász extension / convex closure of submodular coverage).
    - Multi-Objective Simulation Optimization, Stochastically Constrained R&S, & Lookahead BO: Hunter & Pasupathy (2013, *IJOC* 25(3):527–542, `doi:10.1287/ijoc.1120.0519`); Hunter et al. (2019, *ACM TOMACS*); Cooper, Hunter & Nagaraj (2020, *IJOC*); Applegate, Feldman, Hunter & Pasupathy (2020, *J. Sim.*); Herzel, Ruzika & Thielen (2021, *IJOC*, `doi:10.1287/ijoc.2020.1028`); Baucells & Zorc (2024, *OR*, `doi:10.1287/opre.2023.0150`); Daulton, Balandat & Bakshy (`qNEHVI` 2021 *NeurIPS*, `HVKG` 2023 *ICML* PMLR 202:7167–7204); Salemi, Song, Nelson & Staum (2019, *Operations Research*).
    - Reference Corpus: 41 OR/IJOC papers cataloged in `E:\从Dell移动到X1\OR-JOC文献` (primary style anchors: Ankenman, Nelson & Staum 2010 *OR* and Salemi, Song, Nelson & Staum 2019 *OR*).
  - **Protected Directories (22 physical directories total — ZERO modifications permitted)**: `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`..`s_hetmoo_v8/`, `cluster/fh_hetkg_dev_20261227/`..`cluster/fh_hetkg_v7_2_dev_20261227/` (including `v7_1` and `v7_2`), `cluster/rpr_hetkg_v8_dev_20261228/`.
  - **Archived HPC Read-Only Result Repositories**:
    - `/home/zhengliang01/fh_hetkg_dev_20261227_results/dev_panel` (93 shards: 17 cells × 6 comparators `SHetKG + 5 baselines` × 5 dev seeds `100..104`, full `recommended_x`, `oos_f12`, `oos_viol_probs`).
    - `/home/zhengliang01/shetkg_prod_20261226_results` (635 shards: 20 seeds `200..219`, full operational `recommended_x`, `oos_f12`, `oos_viol_probs`).
    - `/home/zhengliang01/fh_hetkg_v7_2_dev_20261227_results` (25 shards: 330 mechanism runs).
    - `/home/zhengliang01/scheduleurm_work/rpr_hetkg_v8_stageA0_p6_20261228/{snapshots,shards}` (15 frozen `B=800` `s=100` snapshots + 79/79 high-res `A0.3b` shards).
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes `slurm_node001..slurm_node006` ONLY (`/home/zhengliang01/shetmoo_venv/bin/python`); aggregate remotely and pull compact summaries only.

---

## 2. Option 1 Scientific Charter: Five Original Pillars (`s_hetmoo_2026/s_hetmoo_cov/`)

1. **Theorem 1 — Exact Pathwise Decomposition of Exclusive-Area Risk Utility & Unified Discontinuity (`Proposition 1 + Corollary`)**:
   - Exact pathwise identity for any report $S$ and feasibility realization $F$:
     $$U_{\mathrm{excl}}(S) = \frac{H_+(S) - c H(S)}{\beta} + \lambda B_{\ge 2}(S), \qquad c = 1-\beta,\ \lambda = \frac{c}{\beta}.$$
   - Proves that exclusive-area failure penalties reimburse multiply-covered failures ($\lambda B_{\ge 2}$). The single term $\lambda B_{\ge 2}$ simultaneously causes:
     1. **Comonotonic Twin-Pair Redundancy Arbitrage**: Two strict-antichain near-clones with overlap $I$ and identical failure indicator earn $+ \lambda (1-p) I$ even as geometric separation $\to 0$.
     2. **Discontinuous Negative Weak-Signal Information Value**: At eligibility threshold $p = c$, adding/dropping an overlap partner jumps payoff by $J = \lambda I (1 - p_2)$ (`0.075`), yielding limiting forced-deletion value $\lim_{\rho \downarrow 0^+} I_{j1} = -J/2$ (`-0.0375`).
2. **Theorem 2 — Single-Site Coupled-Learning Acquisition Impossibility (`Proposition 2 + Vanishing-Correlation Corollary`)**:
   - Even with exact analytic integration, deterministic objectives, zero pruning error, and full-DP local reoptimization, freezing other paid sites causes relative coupled-posterior regret $\to 100\%$ (`98.74%` verified at $r = 10^{-6}$).
   - **Stronger Corollary**: Even as cross-site correlation $r_{ij} = r \to 0$ (paid loading $r^2 = 10^{-8}$), relative regret still $\to 100\%$ (`87.40%` verified) as paid sites approach the eligibility surface — proving no fixed correlation cutoff is uniformly safe.
   - Complemented by two mechanisms that persist even under $U_{\mathrm{cov}}$: common-mode objective cancellation ($\delta + (\ell_j - \ell_i) Z$) and pure-measurement spatial sensing (`RZ site 648`, own gain $0$, coupled gain $2.71\times 10^{-4}$).
3. **Theorem 3 — Axiomatic Uniqueness of Coverage Utility $U_{\mathrm{cov}}$ & Restored Information Continuity (`Proposition 3`)**:
   - Area-additive local payoffs, zero uncovered payoff, unit covered success, and multiplicity-invariant failed-coverage charge $-\lambda$ uniquely define $U_{\mathrm{cov}}(S) = (H_+(S) - cH(S))/\beta$.
   - Sharp marginal-only worst-case expectation $W(S) = \int_{\cup R_i} \max_{i\in S: t\in R_i} q_i\, dt$ ($q_i = (p_i - c)/\beta$), attained simultaneously by comonotonic $U \sim \mathrm{Unif}(0,1)$.
   - Restores **redundancy invariance** (zero clone premium), **convexity in $p$**, **Lipschitz continuity** $|W(p) - W(\tilde p)| \le \beta^{-1} \sum_i |R_i| |p_i - \tilde p_i|$, and **nonnegative expected information value** $\mathbb{E}[W(p')] \ge W(p)$ for any martingale update on fixed geometry.
4. **Theorem 4 — Exact All-Deletions Dynamic Programming Duality (`Proposition 4` + Legacy Theorem 2)**:
   - **Two-Cover $L_2$ (`pareto_dp_v8.py`)**: Exact $O(m^2 \log m)$ time / $O(m^2)$ space forward-backward Monotone-CHT + range-maximum all-deletions oracle (`0.0` error at `m = 600`).
   - **Sharp All-Cover $W$ (`s_hetmoo_cov/coverage_dp.py`)**: Exact $O(m^3)$ time / $O(m^2)$ space Inside-Outside Interval DP computing $W^*$ and all $m$ single-site deletion values $d_1^W, \dots, d_m^W$ simultaneously (`0` errors across `2,187` archives, `73,629` reports, `13,122` deletions), plus exact pair-forbidding $V_{\neg(i\land j)} = \max(d_i, d_j)$ and cross-group forbidding $V_{\neg(i\land G)} = \max(d_i, V(\mathcal{A}\setminus G))$.
5. **Theorem 5 (Controlled Calibration Input) — 1D Crossing Compression & Prequential Two-Expert Aggregation (`s_hetmoo_v8/surrogate_v8.py`)**:
   - Exact $L_{\rm agg} \le \min(L_G, L_T) + \log 2$ regret bound; `T` beats `G` on `3/3` `B=800` streams (`MG -42.15`, `RZ -4.38`, `ED -2.17` nats, `0/2,301` nonconverged tail fits).

---

## 3. Option 1 Verification & Empirical Execution Plan (Zero New Optimization Simulations!)

### Round 17 — Build `s_hetmoo_cov/`, Lean 4 Kernel Proofs, & Offline Empirical Studies 1–3
1. **Lean 4 Kernel-Checked Proofs (`s_hetmoo_cov/lean/StructuralOR.lean`)**: Zero `sorry`, verified by `lean.exe` (Lean 4.37.1, axioms `propext`, `Quot.sound` only), formally certifying: (i) `proposition1_pathwise_identity` (exact pathwise partition and identity for arbitrary admissible integer scales), (ii) `corollary1_redundancy_premium_and_jump` (exact redundancy premium, jump, and half-jump arithmetic), (iii) `proposition3_lipschitz_and_martingale_voi` (two-sided Lipschitz bound and finite weighted Jensen martingale nonnegative VoI for positive-part max-density coverage at $\beta = 1/4$), and (iv) `proposition4_pair_forbidding_and_pivot_decomp` (exact pair-forbidding identity with abstention/optional maxima and exact pivot inequality/equality under `Highest`). The continuous-domain Gaussian weak-signal limit is established analytically and supported numerically (`structural_theorems.py`); the full outer inside-outside DP induction over strict antichains is proved analytically in the manuscript/EC and verified exhaustively across 2,187 archives, 73,629 reports, and 13,122 deletions.
2. **Study 1 — Full-Resolution Offline Causal Attribution & Full-Menu Counterfactual (`0` simulator calls)**:
   - Re-run `16` fresh independent scrambles × `1,024` Sobol draws (`16,384` QMC draws) on `Microgrid-BESS-24_s100_frac1.npz` for Legacy $L_2$ vs. Neutral $L_2$ vs. Sharp All-Cover $W$, saving ALL raw per-scramble validation vectors verbatim (fixing P2 provenance gap).
   - **First-Discount Continuity Uniqueness Characterization**: Within nonincreasing failed-coverage charges $\gamma_1 \ge \gamma_2 \ge \dots \ge 0$ ($\gamma_1 = c/(1-c)$), continuity of the sharp worst-case optimum over eligible strict antichains in $p$ across all finite geometries holds **if and only if** $\gamma_k = \gamma_1$ for all $k \ge 1$ (uniquely recovering $U_{\mathrm{cov}}$; verified by exact rational fixtures $k = 2,\dots,8$ in `R17_Offline_Audit.py`). Exact 3D lifting identity $W(S) = \mathrm{HV}_3(\{(x_i,y_i,1-q_i): i\in S\}, (1,1,1))$, where the 2D objective-space strict-antichain constraint is substantive (`.6400` vs `.6468` unrestricted).
   - **Study 1B Accepted Bounded Scope**: Full-menu counterfactual (`5,337 × 16 × 1,024`) executed on the decisive Round-16 veto state (`Microgrid-BESS-24 frac=0.25`, `89.87%` of MG loss) under BOTH `sharp_w` and `neutral_l2`; all 15 frozen `ED/MG/RZ` snapshots audited via identical-archive terminal selectors in Study 3.
3. **Study 2 — Dual-Utility (`U_excl` vs. `U_cov`) & Empirical Redundancy Arbitrage $\lambda B_{\ge 2}(S)$ Across ALL Frozen Benchmark Portfolios (`0` simulator calls)**:
   - Read-only remote aggregation on HPC across:
     - `fh_dev_100_104` (17 cells × 6 comparators `SHetKG + 5 baselines` × 5 dev seeds = `510` runs),
     - `shetkg_prod_200_219` (2 operational problems × 3 budgets × 6 comparators × 20 seeds = `720` runs + ablations),
     - `v72_mech_100_104` (`330` mechanism runs).
   - Verify exact `abs(U_excl - stored_u_beta) <= 1e-9` (empirically `0.0` on HPC and `<= 6.67e-15` on Windows across all `1,459/1,459` stored runs); report exact empirical prevalence & magnitude of $\lambda B_{\ge 2}(S)$ and dual-utility rankings (`U_excl` vs `U_cov`, paired Wilcoxon-Holm).
4. **Study 3 — Identical-Archive Terminal Selector Comparison & Exact Solver Scaling (`0` optimization calls)**:
   - Compare `mean-Pareto` vs. `L_2` ($O(m^2\log m)$) vs. `W` ($O(m^3)$) on identical frozen paid archives (`ED-800`, `MG-800`, `RZ-800`) + exact wall-time scaling across $m \in \{50, 100, 200, 400, 600\}$.
5. **Pre-Paper Audit Gate**:
   - Independent `read-only` Codex `gpt-6.3-astra @ ultra` audit (`P0 = 0`, `pytest -W error`, `lean` exit `0`, `0/22` protected dirs touched, verified raw-ledger arithmetic) -> Tier-W Dossier commit & push -> ChatGPT Web `6.3 Astra Pro` (`or-hetmoo-code-gpt`) final `code_stage_complete` sign-off -> hand off cleanly to **`paper-writing-relay`**!

---

## 4. Negative-Result Memory (Falsified in Rounds 2–16 — Never Repeat)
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
30. Standalone count-grid / Snell-stopping-recourse `FH-HetKG` (`v3–v7.2`) operational flagship (`Round 15`, `direction_refuted`).
31. `Route S` (`FH-HetKG-S`) on multi-island and microgrid benchmarks (`Round 15`).
32. Finite-scenario (`L=32`) report-switching KG when current report `C` is empty or likelihood ratios are bounded (`Round 15`).
33. Unverified end-to-end 5–8× runtime speedup promises from isolated rank-1 caching (`Round 15`).
34. Legacy `SHetKG` mean-Pareto terminal selector `select_bayes_optimal_frontier` (`0.0324` vs `0.6400` counterexample) & unadjusted Jensen assumption under hard eligibility (`-0.0375` limiting jump loss).
35. Single-site frozen-archive analytic report-switching acquisition (`s_hetmoo_v8` Theorem 3) as a standalone flagship under legacy $U_{\mathrm{excl}}$ (`Round 16`: formal Stage-A0 MG veto `10.142%` LCB `> 10%`, later-4-state coupled regret `28.57% ED / 50.44% MG / 68.48% RZ`, and Proposition 2 proves relative coupled regret $\to 100\%$ even as cross-site correlation $r \to 0$).
36. Unmodified exclusive-area penalty utility $U_{\mathrm{excl}} = \frac{H_+ - cH}{\beta} + \lambda B_{\ge 2}$ treated as redundancy-invariant (`Round 16` Proposition 1 & offline 16-scramble causal proof: $\lambda B_{\ge 2}$ reimburses multiply-covered failures, explains both the `-0.0375` discontinuity and `117.19%` [95% LCB `116.89%`] of the MG `frac=0.25` gap via `{226, 211}` twin-pair arbitrage).
37. Fixed correlation-cutoff heuristics to repair single-site coupled regret (`Round 16` Proposition 2 corollary: `87.40%` relative regret persists even at paid loading $10^{-8}$ when paid sites approach the eligibility surface).
38. Unconditional `fresh`-first execution preemption under receding-horizon replanning (`Round 19` Stage-2A: `94/94` preemptions, `0–13/500` revisits, `14%–23%` winner's-curse CVR even on homoscedastic Gaussian `Homo-Null-20`).
39. Arithmetic-scale pooled-root variance shrinkage `2*root` on high-dynamic-range heteroscedastic fields (`Round 19` Stage-2A: `14.6x–85.0x` quiet-region inflation on `HD-Nonlin-20` & `4.2x–45.7x` on `HD-Spectral-30`) and global positive-gain split acceptance (`80` false splits across 15 `Homo-Null-20` runs).
40. Free-slope 2-parameter ridge logistic tail expert on clipped predictive margins (`Round 19` Stage-2A: flattens to slope `-0.4` under uncertain exploration openings, locking out feasible `Microgrid-BESS-24` designs when `beta_0 > -0.544`).
