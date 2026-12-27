# Origin Genesis & Research Evolution Arc

## 1. Original Conception & North Star
- **Target Venue**: *Operations Research* (INFORMS — Simulation Area).
- **Problem Formulation**: Expensive bi-objective stochastic discrete simulation optimization over huge finite integer lattices $\mathcal{X} \subset \mathbb{Z}^d$ ($|\mathcal{X}| \in [10^6, 10^{60}]$) with a physical chance constraint under **unknown input-dependent heteroscedastic noise** (and potentially skewed/clamped non-Gaussian tails) at **tight-to-moderate simulation budgets** ($N \in \{300, 500, 800\}$):
  $$\min_{x \in \mathcal{X} \subset \mathbb{Z}^d} \bigl(\mu_1(x), \mu_2(x)\bigr) \quad \text{s.t.} \quad \Pr_{\xi}\!\bigl(G(x, \xi) \le \tau\bigr) \ge 1 - \alpha.$$
- **User's Core Architectural & Theoretical Expectations** (reconstructed verbatim from the finalized precursor Word drafts and three Codex threads `019e2add`, `019f205b`, `01a07f59`):
  1. **Rooted in the problem spirit of Tan's finalized precursor drafts** (`Section1and2(20221021)-Tan.docx`, `Section3and4(20221021)-Tan.docx`, `Section5and6(20221021)-Tan.docx`, strictly used as internal structural/writing reference only — **ZERO citations, algorithms, or results from unpublished Tan drafts may appear in the submitted manuscript or Electronic Companion**).
  2. **Lean, fundamentally innovative mathematical core — NOT a bloated patchwork of bolted-on heuristics** ("不要把算法搞得太臃肿，不是之前算法方法模块的拼凑，但是要有根本的创新").
  3. **Genuine *Operations Research* convergence & optimality theory** (asymptotic Pareto front convergence $\mathrm{HV}\to\mathrm{HV}^*$, $\mathrm{GD}\to 0$, $\mathrm{IGD}\to 0$, $\mathrm{CVR}\to 0$, finite-sample regret/concentration bounds, and finite-horizon allocation optimality — NOT just static matrix algebra).
  4. **User's key domain intuitions**:
     - Model the unknown heteroscedastic variance field smoothly via GP / structured priors rather than coarse hard partitions (Thread 1, 2026-05-24).
     - Exploit large structural priors — **additivity, orthogonality, sparsity, dominant frequency / ordered profiles** — to extract low-complexity skeletons in huge discrete spaces (Thread 2, 2026-07-13/14; Thread 1, 2026-08-11/29; profile-space figures archived in `reviews/codex_history_archive_20261227/external_referenced_docs/`).
     - Allow strategic replication alongside exploration in general black-box discrete spaces under finite evaluation budgets (Thread 3, 2026-09-24 & 2026-10-16).
  5. **Decisive empirical superiority** across tight ($N=300$), medium ($N=500$), and large ($N=800$) budgets over **BOTH** all five published external baselines (`BoTorch-qLogNEHVI`, `MORBO-c`, `SAASBO-cMOO`, `hetGP-cParEGO`, `SK-MOO-MOCBA`) **AND** all internal component ablations on **HV, GD, IGD, CVR, and $U_\beta$** across both synthetic benchmarks and real operational problems (`ED-Staff-24`, `Microgrid-BESS-24`).

## 2. Historical Evolution & Falsified Routes (Negative-Result Memory)
1. **Phase I (2026-05–2026-09-08, `Final_Submission` / `DSC-HetEVSI` / `POSLS-KG`)**:
   - Audited 11 P0 proof flaws in early draft and revealed that strict one-call ($r=1$) squared residuals satisfy $\mathbb{E}[(Y-\hat{\mu})^2] = \sigma^2(x) + (\mu-\hat{\mu})^2$, irreparably confounding mean misspecification with aleatoric variance. Minimizing global Gaussian log-loss did not control local chance-boundary variance.
2. **Phase II (2026-09-08–2026-10-16, `research_rebuild_20260908` `v2.0–v4.23`)**:
   - First over-specialized to a 3,125-point linear model with known relative variance $s(x)$; then swung to 512 binomial verification runs per finalist (8,192 evals/arm, 4–5.4 days CPU per arm, 68.8% nested MC-KG argmax flips), violating the 300–800 budget regime.
3. **Phase III (2026-11-19–2026-12-01, `s_hetmoo_2026/s_hetmoo` `OR-v1–OR-v13`)**:
   - Established the 12-problem benchmark suite (10 synthetics + 24D `ED-Staff-24` + 24D `Microgrid-BESS-24`) and 5 faithful external baselines at $N \in \{300, 500, 800\}$.
   - Failed sharp dominance: 14W/7L/29T vs external baselines in HV at $N=800$, IGD won only 23/60 pairs, and `R1-ZeroRep` significantly beat full `S-HetMOO` in HV on 6/10 problems.
4. **Phase IV (2026-12-26, `s_hetmoo_2026/s_hetmoo_v2` `OR-v14` `SHetKG`, Commit `c682a03`)**:
   - Achieved dramatic external dominance on untouched seeds `200..219`: **136W / 44T / 0L** in HV and **117W / 63T / 0L** in $U_\beta$ across all 180 external pairs, #1 across all 5 metrics on the 10-problem synthetic aggregate at all 3 budgets ($>2.67\times$ sample efficiency).
   - **Four critical flaws exposed by brutal self-audit (triggering Phase V `FH-HetKG` lean redesign)**:
     1. **Architectural bloat (3,807 LOC, 15 interacting heuristics)**: Huber clip, forward Rao, kurtosis-capped Quasi-eBIC (`4.5`/`2.0`), linear-only $d>8$ cap, aggregate feature hack, Sobolev LRT + ARD BF, $\Delta_q$ + James–Stein Bahadur + 1D Probit MAP + BMA `0.50`, 4-batch Chick–Frazier envelope, 4-stream candidate mutation + polish; wall time at $N=800$ rebounded to `1,385 s`.
     2. **Internal ablation inversion (`SHetKG-FixedStage` beats `Full SHetKG`)**: Horizon-blind myopic `cHV-KG` wasted mid-run replications on dominated designs (95.4 reps on `ED-Staff-24` $N=800$ -> HV `0.5375`, CVR `20.2%`) while `FixedStage` used fewer reps (80.0) strictly on the terminal frontier -> HV `0.6113`, CVR `7.9%` (**Holm-significant loss in $U_\beta$, $p=0.0279$**); on `Microgrid-BESS-24` $N=800$, `FixedStage` jumped +76% to HV `0.01035` (crushing `BoTorch 0.00734` and `MORBO 0.00675`), vs `Full 0.00587`; on `HD-Nonlin-20` $N=300$, `FixedStage` beat `Full` significantly ($p=0.0079$).
     3. **`Het-RZDT2` single-island replication trap**: Finite-$\rho$ exploration attenuation crushed unexplored Island 2, causing `Full SHetKG` to waste 45% of its budget (360/800 reps) on Island 1 and trail `SAASBO` by `-9.5 pp` HV and `SHetKG-Hom` by `-8.5 pp`.
     4. **Linear log-variance failure on nonlinear operational noise**: `nv3_mean = 0.10–0.25` on `ED-Staff-24` (missed nonlinear queueing variance completely); linear extrapolation hurt `Microgrid-BESS-24` (`SHetKG-Hom` beat `Full` on all 3 budgets).
     5. **Theory lacked true sequential convergence & finite-horizon optimality proofs** (Theorems 1–3 in `OR-v14` were static algebraic/1-step identities).
