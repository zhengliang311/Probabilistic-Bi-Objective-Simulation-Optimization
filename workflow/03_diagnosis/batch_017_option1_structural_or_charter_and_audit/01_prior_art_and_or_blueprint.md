# Option 1 Prior-Art Novelty Verification & *Operations Research* Blueprint

**Date**: 2026-12-28  
**Target Journal**: *Operations Research* (Area of Review: *Simulation*)  
**Working Title**: *The Value of Replacing a Risky Pareto Recommendation: Redundancy Arbitrage, Discontinuous Information Value, and Exact Optimization*

## 1. Verified Novelty Separation from Prior Art

1. **Classical 2D Hypervolume Subset Selection (HSSP)** — Bader (2009); Bringmann, Friedrich & Klitzke (2014, *GECCO*, pp. 589–596, `doi:10.1145/2576768.2598276`); Kuhn, Fonseca, Paquete, Ruzika & Figueira (2016, *Evolutionary Computation* 24(3):411–425, `doi:10.1162/EVCO_a_00157`):
   - Maximizes **unweighted** union area $|\bigcup_{i\in S} R_i|$ subject to a cardinality cap $|S| \le k$ over an **already-nondominated** chain.
   - **Our gap & contribution**: Under chance-constrained feasibility uncertainty, dominated-but-safer designs can strictly improve robust utility (`0.0324` vs `0.6400`), cover cells earn reliability-weighted max-over-covers densities ($\max_{i\in C} q_i$ under $U_{\mathrm{cov}}$, or $\max(p_i, p_j)$ under $L_2$), and sequential value-of-information valuation requires **simultaneous all-deletions** ($V$ and $d_1,\dots,d_m$) in one pass ($O(m^2\log m)$ for $L_2$ and $O(m^3)$ inside-outside interval DP for sharp $W$).
2. **Constrained & Lookahead Multi-Objective Bayesian Optimization** — Daulton, Balandat & Bakshy (`qNEHVI` 2021 *NeurIPS*; `HVKG` 2023 *ICML* PMLR 202:7167–7204); Ament et al. (2023 *NeurIPS*); Daulton et al. (`MORBO` 2022 *UAI*); Eriksson & Jankowiak (`SAASBO` 2021 *UAI*); Binois, Gramacy & Ludkovski (`hetGP` 2018 *JCGS*); Gelbart et al. (2014 *UAI*); Feliot et al. (2017 *JGO*):
   - Standard constrained EHVI/HVKG multiplies improvement by feasibility probability or integrates over posterior Pareto fronts without exposing the pathwise redundancy-reimbursement arbitrage $\lambda B_{\ge 2}$ in exclusive-area risk utilities or the coupled-learning impossibility of single-site frozen-archive report-replacement indices (Proposition 2, regret $\to 100\%$ even as $r \to 0$).
3. **Multi-Objective & Stochastically Constrained Simulation Optimization (*OR*/*IJOC*)** — Ankenman, Nelson & Staum (2010 *OR*); Salemi, Song, Nelson & Staum (2019 *OR*); Hunter & Pasupathy (2013 *IJOC* 25(3):527–542, `doi:10.1287/ijoc.1120.0519`); Hunter et al. (2019 *ACM TOMACS*); Cooper, Hunter & Nagaraj (2020 *IJOC*); Applegate, Feldman, Hunter & Pasupathy (2020 *J. Sim.*); Herzel, Ruzika & Thielen (2021 *IJOC*, `doi:10.1287/ijoc.2020.1028`); Baucells & Zorc (2024 *OR*, `doi:10.1287/opre.2023.0150`); Eckman, Henderson & Shashaani (2023a,b *IJOC*).
4. **Value of Information & Blackwell Informativeness** — Blackwell (1953 *Ann. Math. Stat.* 24(2):265–272); Frazier, Powell & Dayanik (2008 *SICON*, 2009 *IJOC*); Ryzhov, Powell & Frazier (2012 *OR* 60(1):180–195); Chick & Inoue (2001 *OR* 49(5):732–743).
5. **Unpublished Precursor Exclusion**: Confirmed **0** occurrences of unpublished Tan precursor references/comparators in our clean `71`-entry main bib and `14`-entry EC bib (`s_hetmoo_2026/paper/review_revision_30f27f0_20261201/`).

## 2. Target *Operations Research* Paper Structure (Ankenman 2010 & Salemi 2019 Cadence)

- **Sec. 1 Introduction** (+ Sec. 1.1 Main Contributions; zero equations, non-defensive, 3–4 crisp verifiable contributions).
- **Sec. 2 Related Literature and Positioning** (+ Table 1 taxonomy distinguishing DOvS/MOSO, VoI/KG/SK, constrained MOBO, and 2D HSSP).
- **Sec. 3 Problem Formulation and Conditional Decision Model** (discrete chance-constrained bi-objective SO, risk-penalized portfolio utilities, compact 2-point illustrative example).
- **Sec. 4 Structural Pathology and Impossibility** (Theorem 1 pathwise identity $U_{\mathrm{excl}} = U_{\mathrm{cov}} + \lambda B_{\ge 2}$, Corollary 1 unified clone bonus & `-0.0375` weak-signal discontinuity, Theorem 2 single-site coupled-regret impossibility $\to 100\%$ even as $r \to 0$).
- **Sec. 5 Constructive Remedy and Exact All-Deletions Optimization** (Theorem 3 axiomatic uniqueness of $U_{\mathrm{cov}}$, sharp worst-case $W(S)$, Lipschitz continuity & nonnegative martingale VoI; Theorem 4 exact all-deletions duality: $O(m^2\log m)$ Monotone-CHT for $L_2$ and $O(m^3)$ Inside-Outside Interval DP for $W$, plus exact pair-forbidding $V_{\neg(i\land j)} = \max(d_i, d_j)$).
- **Sec. 6 Empirical Validation: Calibrated Surrogate, Offline Causal Attribution, and Dual-Utility Benchmark Evidence** (Theorem 5 prequential crossing-compression `T` vs `G`; Study 1 full-resolution offline causal attribution & full-menu counterfactual on `ED/MG/RZ`; Study 2 dual-utility $U_{\mathrm{excl}}$ vs $U_{\mathrm{cov}}$ & empirical $\lambda B_{\ge 2}$ audit across frozen 17-cell dev & 20-seed operational portfolios of `SHetKG` + 5 published baselines; Study 3 identical-archive terminal selector comparison & exact solver scaling; Managerial Insights & Scope).
- **Sec. 7 Conclusion**.
- **Electronic Companion (EC)**: Complete proofs, Lean 4 kernel-checked artifact summary, full pseudocode, extended per-cell tables, and raw-ledger provenance.
