# Comprehensive Audit of Commit `8b40d06` (`OR-v9`), *Operations Research* Literature Blueprint, Root-Cause Performance Diagnosis, and Executable Upgrade Pipeline

- **Audit Date:** 2026-11-30
- **Audited Revision:** Git commit `8b40d06` (branch `codex/shetmoo-stage3-20261124`, manuscript package `s_hetmoo_2026/paper/or_v9_20261128/`)
- **Audit Scope:** Strictly read-only forensic review of Main Manuscript (31p), Electronic Companion (31p), Lean 4 & symbolic proof scripts, `s_hetmoo/` solver, `baselines/sota_baselines.py`, `benchmarks/synthetic_suite.py`, `engineering_cases/`, merged 20-seed results (`results_or_v8_20261128/merged/`), post-`8b40d06` budget-response analysis (`cluster/metric_budget_20261128/`), Tan's reference Word manuscript (`Paper submission/extracted_text.txt`), and **all 167 PDFs** in `E:\从Dell移动到X1\OR-JOC文献` (including deep structural analysis of all **11 unique published *Operations Research* (`10.1287/opre`) articles**).
- **Non-Mutation Guarantee:** No production code, manuscript `.tex`/`.pdf`, baseline, benchmark, or experimental result in `8b40d06` was modified during this audit, and no cluster jobs were launched.

---

## 1. Executive Verdict: Is `8b40d06` (`OR-v9`) Ready to Target *Operations Research*?

### 1.1 Overall Readiness Judgment
**Honest verdict:** `8b40d06` represents a genuinely rigorous, transparent, and well-verified computational study with **zero evidence of fabrication, cherry-picking, or baseline sabotage**. Its core scientific problem—high-dimensional discrete bi-objective simulation optimization under unknown design-dependent heteroscedasticity and individual-replication physical chance constraints—sits squarely inside the *Operations Research* (Area: *Simulation*) sweet spot.

**However, if submitted to *Operations Research* in its current `8b40d06` state, it faces a high probability of Major Revision or Reject**, driven by **four concrete, diagnosable, and fixable gaps**:

| *OR* Evaluation Dimension | Current Grade (`8b40d06`) | Core Strengths Already Achieved | Specific Gaps Threatening *OR* Acceptance |
|---|---|---|---|
| **1. Problem & Modeling Significance** | **A-** | Authentic OR operational problem ($|\mathcal{X}| \le 11^{50}$), physical single-replication chance constraints, real 2024 CAISO data + nonstationary $M_t/G/s_t$ DES queue. | Framing in Abstract/Intro/Sec. 5 is overly defensive; operational significance is diluted by repeated caveats rather than foregrounding modeling insights. |
| **2. Algorithmic & Empirical Convincingness** | **B-** | On 10 synthetics ($N=800$), `S-HetMOO` beats all 6 external comparators on aggregate HV (`93.61%`), CVR (`1.09%`), and log-var RMSE (`0.605`), and crushes `Pooled-S-MOO` (7/9 Holm wins). | **Three referee red flags:** (i) `R1-ZeroRep` beats `S-HetMOO` on synthetic HV (9/10, 6 Holm wins), synthetic log-var RMSE (7/10), `ED-Staff-24` CVR (`10.8%` vs `25.9%`), and `Microgrid` ($N=800$) HV & CVR; (ii) Stage-2 adaptive replication nearly vanishes on both 24D real cases (`1.55` and `0.20` calls out of ~610); (iii) `Pooled-S-MOO` beats `S-HetMOO` on `Microgrid` across all three budgets (`N=300,500,800`), with 0/6 Holm-significant external wins at $N=800$. **Code audit reveals 3 genuine algorithmic defects inside `S-HetMOO` causing these!** |
| **3. Theoretical Depth & Alignment** | **B+** | Clean exact identities (full-UK LOO/rank-1, post-pooling Total-SSE, noncentral $\chi^2_1$ bias, $r_0^\star=3$, HV loss decomposition) + Lean 4 & SymPy checks. | Main `Lemma 1` has **no proof in EC**; Main `Prop 3/4` are **scrambled/split** relative to EC `Prop B.3–B.5`; Lemmas shift by 1 (`Main Lem 2 = EC Lem B.1`); `EC Lem B.3` (DKW) is orphaned from Main; `Thm 2` omits explicit reference-point/boundedness hypotheses for $L_{\mathrm{HV}}$; 2 concrete code-to-EC formula discrepancies in Algorithm A.2. |
| **4. Literature Lineage & *OR* Positioning** | **B** | Covers classic SK (`Ankenman 2010`), GMRF (`Salemi 2019`), hetGP (`Binois 2018/2019`), MOBO (`Daulton 2021/2022`). | Missing **4 directly relevant published *OR* papers** (`Lu et al. 2020`, `Wang et al. 2020`, `Zhang et al. 2023`, `Lam & Zhang 2024`) and **6 recent INFORMS/SO neighbors** (`Gu et al. 2024`, `Tay & Osorio 2024`, `Eckman et al. 2023a,b`, `Cooper & Hunter 2020`, `Fan et al. 2025`, `Daulton et al. 2024 HVKG`) sitting in `OR-JOC文献`; **0/62 Main and 0/15 EC entries include DOIs**; awkward reliance on unpublished `Anonymous (2023)` as a featured Table 1 row. |
| **5. *OR* Structural Architecture & Tone** | **B-** | Clean page count (Main 31p, non-ref $\le 28$p), zero equations in Intro, modular EC. | Violates dominant *OR* rhetorical craft: **over-defensive hedging** (Abstract closes on `"limits"`, Sec. 3–4 inject wet-blanket disclaimers, Sec. 5 repeats `"not significant"` 14+ times), lacks a signature *OR* pedagogical illustrative example, includes internal dev ledger (`7,000 + 160 = 12,172,000`) & engineering slang (`veto`, `rescreen`, `singleton`, `NoRep-NoOCBA`). |
| **6. Symbol, Formula, Acronym & Visual Craft** | **C+** | Clean LaTeX build, zero broken `\ref`, exact 1-to-1 `\cite`–`\bibitem` map. | **10+ genuine symbol collisions** (`h` 4×, `w/W` 5×, `b` 5×, `q` 5×, `P/p` 5×, `r` 4×, `\ell` 4×, `z` 5×, `M` 3×, `\eta_w` vs log-var $\eta$); **19+ duplicated displays** between Main & EC; unexpanded acronyms (`POSLS-KG`, `HVI`, `SP15`, `NoRep-NoOCBA`); concrete figure/table defects (Fig. 2(a) unlabeled red vertical line, Fig. 1 hides `HD-Spectral-30` & `Het-RZDT1`, Fig. 3(a) internal code label & inconsistent rounding, Fig. 4–5 missing legend markers & `$1-\hat p_{\mathrm{OOS}}$ (%)` unit mismatch, Main Table 2 drops `MORBO-c`). |

---

## 2. Code-Verified Root-Cause Diagnosis: Why HV & CVR Did Not Sweep Across All Benchmarks

Rather than speculating, we audited the complete 20-seed summary CSVs (`phase4_summary.csv`, `ed24_full_summary.csv`, `microgrid24_full_summary.csv`, `shetmoo_saved_allocation.csv`, `budget_comparison.md`) directly against `s_hetmoo/surrogate.py`, `s_hetmoo/acquisition.py`, `s_hetmoo/optimizer.py`, and `baselines/sota_baselines.py`.

### 2.1 Quantitative Evidence Snapshot ($N=800$, 20 Paired Macroreplications)

| Regime / Metric | `S-HetMOO` | `Pooled-S-MOO` | `R1-ZeroRep` | Best External Baseline | Key Diagnostic Numbers |
|---|---:|---:|---:|---:|---|
| **Synthetic 10-Prob Mean HV (%)** | **93.61** | 88.57 | **95.45** | 93.38 (`SAASBO`) | `S-HetMOO` beats all 6 external baselines on mean HV, CVR, and log-var RMSE, but trails `R1-ZeroRep` by `-1.84` pp. |
| **Synthetic 10-Prob Mean CVR (%)** | **1.09** | 4.62 | 1.94 | 2.98 (`hetGP`) | `S-HetMOO` achieves the **lowest CVR of all 9 policies** at $N=500, 800$. |
| **Synthetic 10-Prob Log-Var RMSE** | **0.605** | 1.257 | **0.496** | 0.706 (`SK-EHVI`) | `R1-ZeroRep` beats `S-HetMOO` on 7/10 synthetics; `S-HetMOO` wins on `HD-Nonlin-20` (`0.653` vs `1.029`). |
| **`Het-RZDT2` HV ($N=300\to500\to800$)** | 89.4 $\to$ **82.0** $\to$ 89.1 | 85.4 $\to$ 79.9 $\to$ 80.1 | 94.2 $\to$ 90.8 $\to$ 94.9 | 86.9 (`SAASBO`) | Non-monotone dip at $N=500$ while CVR drops `1.44% -> 0.06% -> 0.00%`. |
| **`HD-Spectral-30` HV / CVR** | **95.87 / 0.84** | 90.81 / 4.30 | 97.34 / 1.70 | 93.84 / 3.00 (`SK`) | `S-HetMOO` beats **all 6 external baselines** after Holm ($p \le 0.00064$). |
| **`ED-Staff-24` ($N=800$) HV / CVR** | **0.5707** / 25.87% | 0.4746 / 24.17% | 0.5647 / **10.81%** | 0.5478 / 41.30% (`BoTorch`) | `S-HetMOO`: `rho3_mean=0.093`, `s2_rep=1.55/610`, `n_rec=15.55` (range `6–66`, vs `max_finalists=12`!). `R1-ZeroRep`: `rho3=0.552`, `CVR=10.81%`. |
| **`Microgrid-BESS-24` ($N=800$) HV / CVR** | 0.0114 / 31.03% | **0.0150 / 25.31%** | 0.0140 / 26.95% | 0.0056 / 73.67% (`MORBO`) | `S-HetMOO` > 2× every external HV & half their CVR, yet `s2_rep=0.20/619`, 0/6 Holm $<0.05$, and `Pooled-S-MOO` wins all 3 budgets! |

### 2.2 Five Exact, Code-Verified Mechanisms Explaining Every Performance Gap

1. **Defect D1 (Code Bug in Subspace Sharing — `s_hetmoo/surrogate.py:L892–939` & `L35–40`):**
   - `StructuredHetSurrogate._fit_mean_models()` injects **pure-variance dimensions** (with `2.0 * |beta|` weight for $k=3$!) into the shared `active_coord_dims` ($d_{\mathrm{sub}} \le 8$) used by `Z_train`, and then fits an **ISOTROPIC** Matérn-5/2 kernel `_matern52_kernel(Z_train, Z_train, ls)` (a single scalar lengthscale `ls`!).
   - **Exact consequence:** On `HD-Sparse-20`, `HD-Sparse-50`, `HD-Nonlin-20`, and `HD-Skewed-20`, dimensions `{5, 6}` (or `{6, 7}`) have **ZERO effect on $\mu_1, \mu_2, \mu_3$** yet dominate `active_coord_dims`. Including them inside an isotropic Euclidean distance $\|z - z'\|_2$ injects pure coordinate noise into the mean GP kernel! By contrast, `hetGP-cParEGO`, `SK-EHVI-Rep`, `BoTorch-qLogNEHVI`, and `SAASBO-cMOO` all use **per-dimension ARD lengthscales** that automatically ignore variance-only coordinates in the mean GP. That directly explains why `S-HetMOO` leaves `1–2.5%` HV on the table on 20D/50D box benchmarks (`HD-Sparse-20`, `HD-Nonlin-20`, `HD-Skewed-20`, `Homo-Null-20`).

2. **Defect D2 (Over-Aggressive Variance Null-Shrinkage Killing Stage-2 Replication + Unconfirmed Singleton Leakage on `ED-Staff-24` — `surrogate.py:L794–805`, `acquisition.py:L519–526`, `optimizer.py:L41, L308–313`):**
   - On `ED-Staff-24` ($d=24$, `profile` dictionary with $p_v = 48$ correlated DCT+coordinate features), `surrogate.py:L797` applies a full **Bonferroni multiplier `p_adj = min(1, 48 * p_raw)`** together with a floored F-denominator `denom_ms = max(rss_het / df2, 0.70)`. Across the 20 runs at $N=800$, this forces **`rho3_mean = 0.093`** (~90% of runs shrink all the way back to homoscedastic pooling $\rho_3 = 0$!).
   - Once $\rho_3 \le 0.1$ and $|\mathcal{R}| \ge 20$, `acquisition.py:L519` flips `hom_confirmed = True`, setting $\eta_w = 0$ and multiplying the Stage-2 replication score by `0.35`—collapsing Stage-2 adaptive replication to **`1.55` calls out of `610` steps**!
   - Simultaneously, Stage 3 caps confirmation at **`max_finalists = 12`** (`optimizer.py:L41`), yet `_recommend_final_front()` (`optimizer.py:L311`) admits **unconfirmed $n_i = 1$ singletons** whenever $\widehat P_{\mathrm{hyb}} \ge 0.85$. Consequently, `S-HetMOO` returns an average of **`15.55` schedules (up to `66`!)**—meaning unconfirmed $n_i=1$ singletons evaluated on a single lucky calm DES day leak onto the final front under an under-dispersed pooled variance estimate, producing **`25.87%` CVR**!

3. **Mechanism M3 (Why `R1-ZeroRep` Outperforms `S-HetMOO` on Synthetic HV & `ED-Staff-24` CVR — `baselines/sota_baselines.py:L751–827`):**
   - **On smooth synthetics:** At $N=800$, `R1-ZeroRep` evaluates **`800` unique designs** (100% spatial discovery), whereas `S-HetMOO` spends **`44` extra Stage-1 anchor reps + `20–61` Stage-2 reps + `75–80` Stage-3 confirmation evals = `140–185` evals (`17.5%–23.1%` of budget)** not exploring new designs. On smooth polynomial/trigonometric benchmarks where the sparse trunk + residual GP already fits $\mu_k$ accurately, LOO residuals $e_{-i}$ have tiny mean bias ($\delta_{\mathrm{nc}} \approx 0$), giving `R1-ZeroRep` ~800 usable variance points vs `S-HetMOO`'s gated anchors/singletons (`logvar_rmse` `0.496` vs `0.605`) plus +160 extra exploration designs! Only on `HD-Nonlin-20` (strong non-polynomial kink/wave) does `R1-ZeroRep`'s mean-contamination trap visibly degrade `logvar_rmse` (`1.029` vs `0.653`).
   - **On `ED-Staff-24`:** Because `R1ZeroRepSurrogate` fits $\hat\sigma_3^2(x)$ directly to raw `e_loo ** 2` **without** subtracting mean-epistemic variance, its variance estimate absorbs the residual 16D mean-approximation error of the compressed 8D GP—inadvertently acting as a **conservative misspecification buffer** (`rho3=0.552`, mean OOS violation `2.68%` vs `3.34%`, `CVR=10.81%` vs `25.87%`)!

4. **Mechanism M4 (Point-Mass Clamping + Dead Stage-2 Replication on `Microgrid-BESS-24` — `microgrid_bess_24.py:L156–160`, `surrogate.py:L603–621`, `acquisition.py:L490–526`):**
   - Because the inverter droop controller clamps `net_grid` at **`3.10` MW** on 85–95% of days for well-sized BESS schedules, small $r_0=3$ pure-error anchors exhibit `SSE = 0` or artificially small variance on heavily shaved schedules even when rare 5–15% California heatwave/EV-surge days breach `3.65` MW.
   - `Pooled-S-MOO` pools `SSE` across *all* 22 anchors (including unshaved, high-variance schedules), producing a conservatively higher $\hat\sigma_3$ over shaved schedules (`CVR=25.31%`, `all_feas=70%`, `HV=0.0150`). In contrast, `S-HetMOO` ($\rho_3=0.563$) still estimates lower local $\hat\sigma_3(x)$ in the clamped region (`CVR=31.03%`, `HV=0.0114`).
   - Meanwhile, on `Microgrid-BESS-24`, feasible HV is small (`0.007–0.015`), and Stage-2 adaptive replication averages only **`0.20` calls out of `619` steps** (effectively disabled!), leaving boundary screening entirely to Stage 3.
   - Finally, because 20-seed OOS HV on `Microgrid-BESS-24` has high dispersion (`0.0114 ± 0.0111`, driven by runs with 0 strict-feasible plans), a 9-way Holm step-down correction lacks power at $n=20$ ($p_{\mathrm{adj}} \in [0.0953, 0.2229]$ despite >2× mean HV over every external baseline).

5. **Mechanism M5 (Genuine Coverage-vs-Reliability Trade-Off & `Het-RZDT2` $N=500$ Non-Monotonicity):**
   - `S-HetMOO` uses a much stricter terminal admission bar (`0.72` replicated / `0.85` singleton + binomial veto) than external baselines (`0.60–0.65`, no veto). On narrow-boundary problems (`Het-RZDT5-Smooth`, `HD-Sparse-20`, `HD-Nonlin-20`, `HD-Skewed-20`), this trades **`0.6–1.5%` boundary HV** for a **3×–15× reduction in CVR** (e.g., `HD-Skewed-20`: `2%` CVR vs `12–17%` for `SAASBO`/`BoTorch`/`SK`).
   - On `Het-RZDT2` (disconnected 2-branch front where the left branch has `7.4×` larger $\sigma_3$), increasing the Stage-3 budget from `30` ($N=300$) to `50` ($N=500$) causes the `0.72/0.85` gate to prune the noisy left branch on several seeds (`HV` dips `89.4% -> 82.0%` while `CVR` collapses `1.44% -> 0.06%`); by $N=800$, `61` Stage-2 reps + `80` Stage-3 evals shrink $\hat v_{\mu,3}$ enough to re-certify the left branch at **`0.00%` CVR** (`HV` recovers to `89.1%`).
   - On `HD-Spectral-30-Permuted`, the `88.8%` vs `92.1–93.1%` gap is an **intentional, scientifically valuable adversarial prior-misspecification control**, demonstrating that DCT alignment yields `+7.05` pp when ordered (`95.87%`) and costs `3–4` pp when coordinates are randomly permuted.

---

## 3. Baseline & Benchmark Implementation Fidelity Audit (Zero-Cheating Verification)

Every external comparator (`baselines/sota_baselines.py`) and every test problem (`benchmarks/synthetic_suite.py`, `engineering_cases/ed_staffing_24.py`, `engineering_cases/microgrid_bess_24.py`) was inspected line-by-line against its published literature specification.

### 3.1 External Comparator Fidelity Verification

| Comparator | Source Literature | Verified Implementation (`baselines/sota_baselines.py`) | Fidelity & Fairness Verdict |
|---|---|---|---|
| **`BoTorch-qLogNEHVI`** | Balandat et al. (2020); Daulton et al. (2021); Ament et al. (2023) | Lines 161–450: Native BoTorch `SingleTaskGP` (ARD RBF + `Standardize`), `ExactMarginalLogLikelihood`, `prune_inferior_points_multi_objective` (256 samples), native `qLogNoisyExpectedHypervolumeImprovement` (64 Sobol QMC) on 100% of sequential steps over top-48 pre-screened discrete pool; no silent fit failures (`BaselineFitError`). | **100% Honest & Strong.** Transparent discrete/chance adaptation accurately documented in EC Table C.2. Beats `S-HetMOO` on 3 synthetics. |
| **`SAASBO-cMOO`** | Eriksson & Jankowiak (2021, UAI) | Lines 1917–2185: Native BoTorch `SaasFullyBayesianSingleTaskGP` + Pyro NUTS MCMC (128 warmup, 64 draws thinned to 8, max tree depth 5, stratified 160-pt cap), exact law-of-total-variance mixture moments, SAAS-weighted local mutations, exact 2D cEHVI. Zero silent fallbacks. | **100% Honest & Strong.** Transparently discloses mixture moment matching (not exact mixture EHVI) and 160-pt NUTS cap. |
| **`MORBO-c`** | Daulton et al. (2022, UAI); Eriksson & Poloczek (2021, AISTATS) | Lines 876–1290: 4 trust regions with ARD lengthscale-weighted boxes, genuine TR restart with fresh global LHD burst, local ARD BoTorch GPs + periodic global archive GP (320-pt cap), constrained Thompson Sampling + exact 2D HVI (SCBO infeasible rule). | **Honest Adaptation.** Sequential (`q=1`) discrete adaptation of batch continuous MORBO; accurately labeled "MORBO-inspired" in EC Table C.2. |
| **`hetGP-cParEGO`** | Binois, Gramacy & Ludkovski (2018, JCGS); Binois et al. (2019, Technometrics); Knowles (2006) | Lines 1308–1912: Full PyTorch autograd + L-BFGS-B 3-stage implementation of Binois (2018) Eqs. (2)–(8) (ARD Matérn-5/2 `modHom` $\to$ `modNugs` $\to$ Joint Penalized MLE + exact Woodbury aggregation + `checkHom`), $r_0=3$ LHD init (`18%`), ParEGO augmented Chebyshev EI + Woodbury rank-1 boundary replication. | **100% Honest & Strong.** Accurately discloses pointwise boundary replication heuristic vs IMSPE lookahead in EC Table C.2. Beats `S-HetMOO` on `HD-Sparse-20` & `HD-Skewed-20`. |
| **`SK-EHVI-Rep`** | Ankenman, Nelson & Staum (2010, OR); Lee et al. (2010); Rojas-Gonzalez et al. (2020, EJOR) | Lines 2192–2630: Exact ARD Stochastic Kriging (`SingleTaskGP` with explicit `train_Yvar = sigma^2/n_i`) + auxiliary ARD log-var GP on unbiased `log(s^2) - bias_corr` + empirical-metamodel blend ($n_i\ge 5$) + constrained 2D EHVI infill ($r_{\mathrm{infill}}=2$) + MOCBA dominance-gap/boundary periodic allocation + 15% confirmation. | **100% Honest & Strong.** Accurately discloses 2D EHVI substitution for MEI in EC Table C.2. Beats `S-HetMOO` on 4 synthetics. |
| **`POSLS-KG (VEPM)`** | Negoescu, Frazier & Powell (2011, IJOC); prior working paper | Lines 469–744: Errata-fixed linear-belief GPR with local deviations $\zeta_x$, exact FPD monotone-stack log-KG, evolutionary posterior Pareto search, and scalable hash-dict VEPM partition sharing. | **100% Honest** (actually *stronger* than the original code after Phase-0 errata fixes). |

### 3.2 Benchmark Suite & Parameter Verification

- **Synthetic Suite (`benchmarks/synthetic_suite.py`, 10 problems):**
  - Dimensions $d \in \{5, 20, 30, 50\}$; coordinate ranges $\{0,\ldots,100\}^5$ (`Het-RZDT1/2`), $\{0,\ldots,30\}\times\{0,\ldots,5\}^4$ (`Het-RZDT5-Smooth`), $\{0,\ldots,10\}^d$ (`HD-*`, `Homo-Null-20`).
  - Decision-space cardinalities: $|\mathcal{X}| = 40{,}176$ (`Het-RZDT5-Smooth`), $101^5 \approx 1.05\times 10^{10}$ (`Het-RZDT1/2`), $11^{20} \approx 6.7\times 10^{20}$, $11^{30} \approx 1.7\times 10^{31}$, $11^{50} \approx 1.2\times 10^{52}$. **Decision spaces are genuinely massive.**
  - All statistical constants verified exact: $z_{0.95} = \Phi^{-1}(0.95) = 1.6448536$, shifted $\mathrm{Exp}(1)-1$ exact 95th quantile $-\ln(0.05)-1 = 1.9957323$, heteroscedastic variance ratios $Q_{99}/Q_{01} \in [43.3, 372.4]$ (and $1.0$ for `Homo-Null-20`), permutation-paired reference front for `HD-Spectral-30` vs `HD-Spectral-30-Permuted` (`HV_ref = 1.46359`).
- **Operational Simulators (`ed_staffing_24.py`, `microgrid_bess_24.py`):**
  - Both $d=24$, $|\mathcal{X}| = 11^{24} \approx 9.85\times 10^{24}$.
  - `ED-Staff-24`: Exact non-rewinding FCFS $M_t/G/s_t$ DES queue (`heapq`), 4h cyclic warm-up, lognormal daily surge $\Upsilon_{\mathrm{day}}$ with exact unit mean $\exp(-0.16^2/2 + 0.16^2/2)=1$, lognormal service times (mean `21.6` min, `CV=0.65`), event-preserving transform $Y_3 = \log(W_{90}+0.05)$ vs raw physical event $W_{90} \le 0.75$ hr in 1,000-day paired CRN OOS validation.
  - `Microgrid-BESS-24`: Authentic 2024 CAISO CSV (`8,784` hourly records), strict disjoint 183 even-day train / 183 odd-day OOS split, site scaling calibrated strictly on training split (zero OOS leakage), exact BESS SoC physics (`1.50` MW / `4.5` MWh, $\eta_c=\eta_d=0.94$), `3.10` MW droop shaving up to `0.90` MW, `3.65` MW peak feeder chance constraint.
- **Conclusion:** **Zero test-problem bugs or baseline-sabotage issues found.**

---

## 4. Deep-Read Synthesis of All 11 Published *Operations Research* Papers (`E:\从Dell移动到X1\OR-JOC文献`) & Tan's Reference Manuscript

Scanning all 167 PDFs in `E:\从Dell移动到X1\OR-JOC文献` identified **11 unique confirmed published *Operations Research* (`10.1287/opre`) articles** (17 PDFs including duplicates) plus **105 notable non-OR INFORMS/simulation-optimization papers**.

### 4.1 Structural DNA of All 11 Published *Operations Research* Articles

| # | Published *Operations Research* Article (DOI) | Pages | Intro Words | Lit Review Placement | Core Architecture & Pedagogical Devices | Theory / Algo / Visual Mix | Directly Transferable Lessons for Our Paper |
|---:|---|---:|---:|---|---|---|---|
| **1** | **Hong & Nelson (2006)**, *OR* 54(1):115–129 (`10.1287/opre.1050.0237`) | 15 | 560 | Short Sec. 2 (`Background`) | 1. Intro $\to$ 2. Background $\to$ 3–5. COMPASS variants & sampling $\to$ 6. Numerical Exp (incl. **6.4 Illustrative Example**) $\to$ 7. Conclusions | 3 Thm, 2 Lem, 6 Assump, 3 Alg, 9 Fig, 2 Tab | Tight Background; dedicated diagnostic experiments (`Local Convergence`, `Adaptiveness`, `Illustrative Example`). |
| **2** | **Hu, Fu & Marcus (2007)**, *OR* 55(3):549–568 (`10.1287/opre.1060.0367`) | 24 | 1,335 | Integrated in Sec. 1 | 1. Intro $\to$ 2. Concept $\to$ 3. Exact version + convergence $\to$ 4. Alternative view $\to$ 5. MC version + convergence $\to$ 6. Numerical Examples $\to$ 7. Conclusions | 3 Thm, 7 Lem, 4 Cor, 1 Ex, 2 Fig, 2 Tab | **Two-layer ideal-vs-practical presentation** (exact conditional model first, then stochastic/adaptive implementation). |
| **3** | **Bertsimas, Nohadani & Teo (2010)**, *OR* 58(1):161–178 (`10.1287/opre.1090.0715`) | 18 | 195 | Integrated in Sec. 1 | 1. Intro $\to$ 2. Problem + Geometry + Descent + Practical Impl $\to$ 3. Neighborhood search $\to$ 4. Synthetic $\to$ 5. Real Application $\to$ 6. Generalization $\to$ 7. Conclusions | 4 Thm, 4 Prop, 1 Cor, 2 Alg, 13 Fig | Clean split: **Section 4 synthetic diagnostics** vs **Section 5 operational application**; geometric intuition before algorithm. |
| **4** | **Ankenman, Nelson & Staum (2010)**, *OR* 58(2):371–382 (`10.1287/opre.1090.0754`) — **Nearest Neighbor #1** | 12 | 768 | Integrated in Sec. 1 | 1. Intro $\to$ 2. Metamodel (**2.1 Two-Point Problem**, **2.2 M/M/1 Queue**) $\to$ 3. Parameter Estimation (3.1 Intrinsic Var, 3.2 MLE, 3.3 Experiment Design) $\to$ 4. Illustration $\to$ 5. Conclusions (numbered future-work items) | 2 Thm, 1 Assump, 5 Fig, EC | **Gold-standard template:** Known-parameter metamodel BEFORE parameter estimation; **mini illustrative examples** right after model equations; crisp numbered future-work remarks in Sec. 5 (zero self-flagellation!). |
| **5** | **Salemi, Song, Nelson & Staum (2019)**, *OR* 67(1):250–266 (`10.1287/opre.2018.1778`) — **Nearest Neighbor #2** | 17 | 1,086 | Integrated in Sec. 1 | 1. Intro $\to$ 2. Framework (2.1 Precision Matrix, 2.2 GMRF Rep) $\to$ 3. Solution-Level Algorithm (3.1 Outline, 3.2 Conditional Dist & CEI, 3.3 Convergence) $\to$ 4. Multiresolution $\to$ 5. Numerical Experiments | 3 Thm, 7 Fig, 3 Tab, heavy EC (19 refs) | High-dimensional DOvS framing (`billions of alternatives` via spatial sharing); clean separation of **Framework (Sec 2)** $\to$ **Algorithm (Sec 3)** $\to$ **Experiments (Sec 5)**; authoritative prose. |
| **6** | **Lu, Rudi, Borgonovo & Rosasco (2020)**, *OR* (`10.1287/opre.2019.1860`) — **Uncited Nearest Neighbor!** | 17 | 760 | Concise Sec. 2 (`Overview`) | 1. Intro $\to$ 2. Concise Overview $\to$ 3. Methodology (3.1 Fast Kriging, 3.2 Comp. Analysis, 3.3 Theory) $\to$ 4. Numerical Exp (4.1–4.4 Simulators + **4.5 Further Question**) $\to$ 5. Conclusion | 2 Thm, 1 Alg, 2 Fig, 5 Tab, App A–E | **Directly relevant to our high-d kriging scaling!** Clean `Computational Analysis` + `Theoretical Analysis` + diagnostic `"Further Question"` subsection. **MUST CITE!** |
| **7** | **Wang, Clark, Liu & Frazier (2020)**, *OR* (`10.1287/opre.2019.1966`) — **Uncited Nearest Neighbor!** | 16 | 1,128 | Sec. 1 + Sec. 2 (`Problem & BG`) | 1. Intro (**1.1 Contributions**) $\to$ 2. Problem & BG (2.1 BGO, 2.2 GP, 2.3 q-EI) $\to$ 3. Algorithm (**3.1 Notation**, 3.2–3.4) $\to$ 4. Theory $\to$ 5. Numerical Results | 2 Thm, 1 Cor, 1 Alg, 5 Fig | **Explicit `1.1 Contributions` subsection** + **`3.1 Notation` block**! Clean separation of Algorithm (Sec 3) and Theoretical Analysis (Sec 4). **MUST CITE!** |
| **8** | **Parmentier (2021)**, *OR* (`10.1287/opre.2020.2094`) | 18 | 1,138 | Integrated in Sec. 1 + Sec. 3.1 | 1. Intro (**1.1 Context, 1.4 Challenges, 1.5 Contributions, 1.6 Organization**) $\to$ 2. Problem Families $\to$ 3. Methodology $\to$ 4–5. Instantiation $\to$ 6. Numerical Results | 3 Prop, 2 Alg, 3 Fig, 7 Tab | Crystal-clear Intro signposting (`Context` $\to$ `Challenges` $\to$ `Contributions` $\to$ `Organization`)—impossible for a referee to miss the innovation! |
| **9** | **Lam & Zhang (2024)**, *OR* (`10.1287/opre.2021.0307`) — **Uncited Recent OR!** | 15 | 1,251 | Integrated in Sec. 1 | 1. Intro $\to$ 2. Problem Setting & Estimators $\to$ 3. Challenges & Statistical Properties $\to$ 4. Construction $\to$ 5. Comparisons $\to$ 6. Numerical Results (**6.3 Summary and Recommendations**) $\to$ 7. Conclusion | 4 Thm, 3 Lem, 2 Cor, 2 Assump, 7 Fig, 2 Tab | **2024 *OR* black-box SO benchmark!** Notice **Sec. 6.3 `Summary and Recommendations`**—synthesizes managerial & methodological takeaways cleanly right after numerical experiments! **MUST CITE!** |
| **10** | **Zhang, Zheng & Lavaei (2023)**, *OR* (`10.1287/opre.2022.0030`) — **Uncited Recent OR!** | 22 | 1,229 | Integrated in Sec. 1 | 1. Intro (**1.1 Contributions**, **1.2 Notation**) $\to$ 2. Model & Framework $\to$ 3–4. Algorithms & Bounds $\to$ 5. Numerical Exp (5.1 Queue Staffing, 5.2–5.3, 5.4–5.5) $\to$ 6. Conclusion | 4 Thm, 5 Lem, 1 Cor, 5 Assump, 6 Alg, 4 Fig, 3 Tab | **2023 *OR* high-d DOvS + Queue Staffing!** Has explicit **`1.1 Contributions`** and **`1.2 Notation`**, proving finite-budget complexity over discrete spaces. **MUST CITE!** |
| **11** | **Baucells & Zorc (2024)**, *OR* (`10.1287/opre.2023.0150`) | 19 | 1,322 | Integrated in Sec. 1 | 1. Intro $\to$ 2. Setup (Sufficient Statistics) $\to$ 3. Structural Properties (**3.2 Proof Sketch**, **3.3 Illustrative Example**) $\to$ 4–5. Index Policy & Special Cases $\to$ 6. Discussion | 6 Thm, 5 Lem, 2 Prop, 1 Cor, 3 Ex, 5 Fig, 3 Tab | **2024 *OR* Gaussian learning benchmark!** Shows how a concise **Illustrative Example** + **Sketch of Proof** builds deep reader intuition. |

### 4.2 Comparison with Tan's Reference Word Manuscript (`Paper submission/extracted_text.txt`)
Tan's mature Word draft follows a clean 6-section applied-OR flow:
- `Sec 1`: `1.1 Background and motivation` $\to$ `1.2 Method overview and our contribution` (bulleted, crisp, forward-looking)
- `Sec 2`: Tight 2-stream `Literature review` (`2.1 Stochastic SO methods`, `2.2 KG policy`)
- `Sec 3`: Problem & Bayesian optimization framework (`3.1 Problem`, `3.2 BO framework`, `3.3 Surrogate`)
- `Sec 4`: Structured heteroscedastic variance & sequential sampling (`4.1–4.4`)
- `Sec 5`: Numerical experiments (`5.1 Synthetic test problems`, `5.2 Real operational case study`)
- `Sec 6`: Conclusion

### 4.3 Transferable *OR*-Aligned Blueprint for Our Manuscript
Synthesizing **Ankenman et al. (2010)**, **Salemi et al. (2019)**, **Wang et al. (2020)**, **Zhang, Zheng & Lavaei (2023)**, **Lam & Zhang (2024)**, and **Tan's Word manuscript** yields an unmistakable *OR*-winning structure:
1. **Abstract (~180–200 words):** Lead with operational stakes $\to$ fundamental statistical tension (epistemic vs. intrinsic uncertainty under discrete chance constraints) $\to$ core modeling innovation (`S-HetMOO`) $\to$ analytical & empirical breakthroughs (positive, balanced, **NEVER ending on `"limits"`**!).
2. **Section 1. Introduction (~1,050–1,250 words, zero equations):**
   - Opening 3 paragraphs: Operational motivation (healthcare staffing, microgrid energy, transportation) $\to$ Two-uncertainty structural challenge (why homoscedastic pooling & unreplicated residual fitting fail) $\to$ Method overview (`S-HetMOO`).
   - **`1.1. Main Contributions`** (explicit subsection, mirroring `Wang et al. 2020`, `Parmentier 2021`, `Zhang et al. 2023`, and Tan's `1.2`): 3–4 punchy, bold-lead numbered contributions (Modeling/Statistical, Algorithmic/Allocation, Analytical, Empirical/Managerial).
   - Roadmap paragraph.
3. **Section 2. Related Literature and Positioning (tightened, lineage-driven, ~1,100 words + Table 1):**
   - Organized cleanly along **three evolutionary research lineages** (with explicit positioning of our paper at their intersection):
     1. *Large-Scale Discrete Optimization via Simulation & Ranking-and-Selection* (COMPASS $\to$ GMRF-DOvS $\to$ Stochastic Localization `Zhang et al. 2023` $\to$ Large-Scale SO surveys `Fan et al. 2025` & `Eckman et al. 2023`; multi-objective R&S `Lee 2010`, `Applegate 2020`, `Cooper & Hunter 2020`, `Rojas Gonzalez 2025`).
     2. *Stochastic Kriging, High-Dimensional Heteroscedastic Metamodeling, and Replication* (`Ankenman 2010` $\to$ `Binois 2018, 2019` $\to$ `Lu et al. 2020` Faster Kriging for high-$d$ simulators $\to$ `Rojas-Gonzalez et al. 2020` $\to$ `Gu et al. 2024` & `Tay & Osorio 2024` heteroscedastic/high-$d$ transportation SO $\to$ `Lam & Zhang 2024` black-box SO).
     3. *Constrained Multi-Objective Bayesian Optimization & Information-Value Acquisition* (`Knowles 2006`, `Emmerich 2011`, `Wang et al. 2020` Parallel BGO, `Daulton 2021, 2022, 2024 HVKG`, `Eriksson 2021`, `Ament 2023`, `Buckingham et al. 2024`, `Negoescu 2011`, `Zheng 2019, 2022`).
   - **Remove or demote unpublished `Anonymous (2023)`** from a primary row of Table 1! Anchor the linear-belief KG / variance-sharing lineage primarily on **published** works (`Negoescu et al. 2011`, `Chen et al. 2019`, `Zheng et al. 2022`, `Gu et al. 2024`), mentioning any prior working-paper VEPM variant strictly in a concise methodological note if retained as a comparator.
4. **Section 3. Problem Formulation and Known-Parameter Surrogate Model (Ankenman 2010 Layer 1):**
   - `3.1` Problem Formulation, Exact Chance-Constraint Reformulation (`Lemma 1`, **with proof in EC!**), and Core Notation Summary.
   - `3.2` Public Structural Dictionaries and Known-Parameter Universal-Kriging Belief (`Lemma 2`).
   - `3.3` Dual-Uncertainty Quadrature Feasibility Model + **Brief Pedagogical Illustrative Example** (showing concretely on a clean 2-regime or 5-point example why ignoring $\hat v_{\eta,3}(x)$ or using $r=1$ residuals misclassifies physical feasibility!).
5. **Section 4. Estimation, Sequential Allocation, and Analytical Properties (Ankenman 2010 Layer 2):**
   - `4.1` Stage 1: Split-Plot Leverage Initialization (`Lemma 3` + `Proposition 1` $r_0^\star=3$ with exact integer-budget illustration).
   - `4.2` Pure-Error-Anchored Sparse Log-Variance Learning & Post-Pooling Total-SSE Conservation (`Lemma 4` noncentral $\chi^2_1$ bias + `Proposition 2` exact post-pooling & $\mathcal S\to\mathcal R$ null + `Theorem 1` sparse concentration).
   - `4.3` Empirical Tail Calibration, Conservative Hybrid Safeguard, and Binomial Screening (`Proposition 3` — **kept 1-to-1 with EC Proposition B.3!**).
   - `4.4` Coordinated Explore-versus-Replicate Search, Demand-Driven Confirmation, and Performance Decomposition (`Proposition 4` UK rank-1 update + **1 concise high-level Algorithm 1 Overview Box in Main** referencing EC Algorithms A.1–A.4 + `Theorem 2` tightened HV loss decomposition).
6. **Section 5. Numerical Experiments:**
   - `5.1` Controlled Synthetic Benchmarks, Mechanism Ablations, and Sensitivity (include **complete 9-method Table 2** with readable names & significance markers, improved Fig. 1–3!).
   - `5.2` Operational Case Studies: `ED-Staff-24` and `Microgrid-BESS-24` (positive, insightful analysis of frontier quality, reliability distributions, and independent validation burden).
   - **`5.3` Summary of Insights and Practical Guidelines** (mirroring `Lam & Zhang 2024` Sec. 6.3!): distill 3–4 actionable operational & algorithmic takeaways (when structured dictionaries excel, when point-mass clamping favors conservative variance floors, and how quality–risk–validation cost interact).
7. **Section 6. Conclusion and Future Research:**
   - Concise synthesis of contributions + **one clean, bounded paragraph** stating scope boundaries and numbered future research directions (mirroring `Ankenman 2010` Sec. 5!).

### 4.4 High-Priority Missing Citations Verified Directly from `E:\从Dell移动到X1\OR-JOC文献`

| Citation to Add | Venue & Verified DOI | Why Essential for Positioning |
|---|---|---|
| **Lu, Rudi, Borgonovo & Rosasco (2020)**, *Faster Kriging: Facing High-Dimensional Simulators* | *Operations Research* (`10.1287/opre.2019.1860`) | Directly addresses high-dimensional simulation kriging scalability in *OR*. |
| **Wang, Clark, Liu & Frazier (2020)**, *Parallel Bayesian Global Optimization of Expensive Functions* | *Operations Research* (`10.1287/opre.2019.1966`) | Key *OR* Bayesian global optimization & multipoint EI foundation. |
| **Zhang, Zheng & Lavaei (2023)**, *Stochastic Localization Methods for Convex Discrete Optimization via Simulation* | *Operations Research* (`10.1287/opre.2022.0030`) | Recent *OR* high-dimensional DOvS paper with queue staffing application! |
| **Lam & Zhang (2024)**, *Distributionally Constrained Black-Box Stochastic Gradient Estimation and Optimization* | *Operations Research* (`10.1287/opre.2021.0307`) | Recent 2024 *OR* black-box simulation optimization reference. |
| **Gu, Li, Saberi & Liu (2024)**, *Simulation-Based Robust and Adaptive Optimization Method for Heteroscedastic Transportation Problems* | *Transportation Science* (`10.1287/trsc.2023.0485`) | **Direct 2024 INFORMS neighbor** on heteroscedastic simulation-based optimization! |
| **Tay & Osorio (2024)**, *A Sampling Strategy for High-Dimensional, Simulation-Based Transportation Optimization Problems* | *Transportation Science* (`10.1287/trsc.2023.0110`) | **Direct 2024 INFORMS neighbor** on high-dimensional simulation optimization sampling! |
| **Cooper & Hunter (2020)**, *PyMOSO: Software for Multiobjective Simulation Optimization with R-PERLE and R-MinRLE* | *INFORMS Journal on Computing* (`10.1287/ijoc.2019.0902`) | Direct INFORMS multi-objective discrete SO benchmark/software. |
| **Eckman, Henderson & Shashaani (2023a,b)**, *Diagnostic Tools...* & *SimOpt: A Testbed...* | *INFORMS Journal on Computing* (`10.1287/ijoc.2022.1261`, `10.1287/ijoc.2023.1273`) | Standard INFORMS methodological framework for evaluating & comparing SO algorithms. |
| **Fan, Hong, Jiang & Luo (2025)**, *Review of Large-Scale Simulation Optimization* | *J. Operations Research Society of China* (`10.1007/s40305-025-00599-8`) | Authoritative 2025 review of large-scale SO framing our $d \le 50$ regime. |
| **Daulton, Balandat & Bakshy (2024)**, *Hypervolume Knowledge Gradient* & **Buckingham, Rojas Gonzalez & Branke (2024)**, *KG for MOBO with Decoupled Evaluations* | NeurIPS / ArXiv (verify published venue before citing!) | Recent lookahead MOBO knowledge-gradient advances bridging KG and HV. |

---

## 5. Complete 12-Point Forensic Audit of `8b40d06` (`paper/or_v9_20261128/`)

### Item 1: Mathematical Symbols — Exact Inventory, First-Use Definitions, & Collision Remediation
- `OR-v9` lists `66` manually curated symbol groups in `Symbol_Formula_Acronym_Audit_ORv9_20261128.md`, **but automated + manual parsing reveals 12 real symbol collisions/overloads and 1 undefined symbol STILL present across Main & EC**:

| Colliding Symbol | Current Overloaded Meanings (Exact Locations) | Recommended Bijective Disambiguation (1 Symbol = 1 Meaning) |
|---|---|---|
| **$h$** (4×) | (1) $h_k(x), h_v(x)$ trend vectors (`main:L135`, `ec_a:L91`); (2) $h(P_i), h_i$ normalized binary entropy (`main:L342`, `ec_a:L158`); (3) $h$ density neighborhood radius (`ec_b:L310`); (4) $h \in \{1,\ldots,24\}$ hour index (`main:L125,L143`, `ec_c:L51`). | Reserve $h_k(x), h_v(x)$ for trend/feature vectors; use **$\mathcal{H}_2(P_i)$** for normalized binary entropy; **$\varrho_q$** for DKW neighborhood radius; **$t_h$ or $\iota \in \{1,\ldots,24\}$** (or explicit hour index $\tau_{\mathrm{hr}}$—no, $\tau$ is threshold—use **$s \in \{1,\ldots,24\}$** or **$\mathfrak{h}$**) for operating hour! |
| **$w / W$** (5×) | (1) $w, w_i, w_{k,i}$ log-variance targets (`ec_a:L39`, `ec_b:L17,L45,L217`); (2) $w_g, W_g^{\mathrm{GH}}$ Gauss-Hermite weights (`main:L149`, `ec_a:L125`); (3) $w, w_{\mathrm{hyb},i}, w_{\mathrm{obj},i}, w_{\mathrm{tie}}$ blend weights (`main:L290,L309`, `ec_a:L233,L280`, `ec_b:L314`); (4) $W, W_{90}$ physical waiting delay (`main:L95`, `main:L125`). | Reserve **$v_{k,i}^{\log}$ or $y_{v,k,i}$** (or **$L_{k,i}$**) for log-variance targets; **$w_{\mathrm{hyb},i}, w_{\mathrm{obj},i}, w_{\mathrm{q}}$** strictly for blend weights; **$\omega_g^{\mathrm{GH}}$** for GH weights (freeing $\varpi_{k,i}$ for inverse-trigamma weights); **$W_{90}$** strictly for waiting delay. |
| **$b$** (5×) | (1) $b_\nu=4/\nu$ sub-exponential scale (`ec_b:L28`); (2) $b(\delta_{\mathrm{nc}})$ noncentral bias (`main:L224`); (3) $b_i$ log-var info gain (`ec_a:L152`); (4) $b_{\mathrm{rep}}(n_i)$ Stage-3 bonus (`ec_a:L250`); (5) $b\in\{1,\ldots,4\}$ TR index (`ec_a:L113`). | Use **$\beta_{\mathrm{sub},\nu}$** (or $c_{\mathrm{sub},\nu}$) for sub-exponential scale; **$B_{\mathrm{nc}}(\delta_{\mathrm{nc}})$** for noncentral bias; **$u_{\eta,i}$** (paired with **$u_{\mu,i}$** replacing $a_i$!) for relative info reductions; **$\phi_{\mathrm{rep}}(n_i)$** for Stage-3 bonus; **$j_{\mathrm{TR}} \in \{1,\ldots,R_{\mathrm{TR}}\}$** for TR index. |
| **$r$** (4×) | (1) $r, r_0, r_0^\star$ replication counts (`main:L177–198`); (2) $r_k(x)$ UK trend residual vector (`main:L139`); (3) $r_{\mathrm{TR},b}$ TR radius (`ec_a:L113`); (4) $r\in\{1,\ldots,20\}$ macroreplication index (`ec_c_tables:L16`). | Reserve **$r, r_0, r_0^\star$** strictly for replication count; use **$\tilde h_k(x)$** (or **$u_k(x)$**) for UK trend residual vector; **$\rho_{\mathrm{TR},b}$** (wait—$\rho$ is shrinkage—use **$\Delta_{\mathrm{TR},j}$** or **$L_{\mathrm{TR},j}$**) for TR radius; **$s \in \{1,\ldots,S_{\mathrm{rep}}\}$** (or **$\omega \in \{1,\ldots,20\}$**) for macroreplication index! |
| **$\ell$** (4×) | (1) $\ell_k$ kernel lengthscale (`main:L111`); (2) $\ell_{\mathrm{lev},t}$ leverage score (`main:L177`); (3) $\ell_i = \log \widehat P_{\mathrm{hyb}}$ (`ec_a:L194`); (4) summation/degree index $\ell$. | Reserve **$\ell_k$** strictly for kernel lengthscale; use **$\tau_{\mathrm{lev}}$**? No, use **$\lambda_{\mathrm{lev},t}(x)$** or **$\mathrm{lev}_t(x)$** for leverage score; **$\log \widehat P_{\mathrm{hyb}}(x_i)$** written directly in Eq. `ec:eq:empty_return`; index **$m'$ or $a$** for summation/degree! |
| **$q$** (5×) | (1) $q(x), \hat q_{1-\alpha}$ constraint quantile; (2) $q_{\max}=12$ max finalists; (3) $q_{\mathrm{prior}}=0.15$; (4) $q$ integer quotient in $B_{\mathrm{pe}}=3q+s$ (`ec_b:L65`); (5) batch size `q`. | Reserve **$q(x), \hat q_{1-\alpha}$** strictly for standardized quantile; use **$K_{\mathrm{fin}}=12$** for finalist cap; **$\alpha_{\mathrm{prior}}=0.15$** for lower-quantile level; **$m_3$** for $\lfloor B_{\mathrm{pe}}/3 \rfloor$! |
| **$M$** (3×) | (1) $M_k = H_k^\top K_k^{-1} H_k + \Lambda_k$ (`main:L128`); (2) $M_{\mathrm{pool}}$ pooled variance (`ec_b:L116`); (3) $M_r = \max \hat p_r(x)$ (`ec_c_tables:L18`). | Reserve **$M_k$** for trend precision; use **$\bar v_{\mathrm{pool}}$** in EC B.2 proof; **$p_{\max}^{(s)}$** for run-maximum exceedance! |
| **$P / p$** (5×) | $P_{j,\ell}$ polynomials vs $\widehat P_{\mathrm{feas}}$ vs $\mathcal P^*$ vs $P_{\mathrm{grid},h}$ vs $p(x), p_k, p_v, p_{\mathrm{veto}}, p_1$. | Use **$\pi_{j,d'}$** or **$\Phi_{j,a}$**? Better: **$\psi_{j,a}$** clashes with digamma; use **$\phi_{j,a}$** (since dictionary is $\varphi_v, \varphi_\mu$) for orthonormal polynomials, **$E_{\mathrm{grid}}$** (or **$G_{\mathrm{grid}}$**) for feeder import power, and **$d_k, d_v, d_\mu$** for feature counts (freeing $p$ strictly for probabilities & $p$-values!). |
| **$\eta_w$** (2×) | $\eta_k(x)=\log\sigma_k^2(x)$ vs $\eta_w \in \{0, 0.35\}$ Stage-2 weight (`ec_a:L159`). | Rename Stage-2 weight $\eta_w \to$ **$\gamma_{\mathrm{var}}$**! |
| **$z$** (5×) | $z_{1-\alpha}$ Gaussian quantile; $z_k(x)$ active subspace; $\hat z_i$ projected direction; $z=(r-1)/2$; $z_i$ perturbed residuals. | Reserve **$z_{1-\alpha}$** for Gaussian quantile; **$\tilde x_k(x)$** or **$\zeta_k(x)$** (no, $\zeta_g$ is GH node—use **$u_{\mathrm{sub}}(x)$**) for active subspace; **$\hat d_{v,i}$** for projected variance direction; **$y=(r-1)/2$** in integral proof; **$\tilde\varepsilon_i$** for perturbed residuals! |
| **$g, \kappa, \delta, \mathcal E$** | $g(\cdot)$ transform vs index $g=1..7$ vs Lasso dummy $g$ vs $g_0(v)$; $\mathcal E_i$ indicator vs $\mathcal E$ set; $d_1, d_2$ F-test dfs vs dimension $d$ and noise diagonal $d_i$. | Clean one-to-one renaming + explicitly define **$\pi_{\mathrm{rel},j}$** (currently undefined in `ec_appendix_a:L70`!). |
| **Main$\to$EC Redundancy** | EC Appendix A & B re-declare ~25 symbols already declared in Main (`\mathcal X, \tau, \alpha, \nu_i, \eta_k, \widehat P_{\mathrm{feas}}`, etc.). | Add one concise preamble sentence in EC Appendix A & B: *"All notation defined in the Main Manuscript carries over unchanged; Table EC.1 lists only EC-specific symbols."* |

### Item 2: Mathematical Formulas — Exact Inventory, Duplication, & Meaning
- **Total displayed blocks in `8b40d06`:** `98` (`31` in Main, `0` in Intro, `67` in EC).
- **Duplication defect:** **19 displayed blocks** are repeated verbatim (or near-verbatim) across Main, EC Appendix A, and EC Appendix B (e.g., $\delta_{\mathrm{post},k}$ appears 3 times: `main:L242`, `ec_a:L82`, `ec_b:L96`; hybrid assessment appears in `main:L295-297` and `ec_a:L215-221`; GH quadrature appears in `main:L156` and `ec_a:L129`; all 8 Lemmas/Props/Theorems are restated in full in EC B instead of using concise *"Proof of Main Proposition X"* headers!).
- **Remediation:** Eliminate verbatim formula re-displays in EC Appendix A & B by cross-referencing Main Equation numbers (`Main Eq. (3.5)`, etc.), reserving EC displays strictly for **new** implementation formulas (e.g., exact numerical floors/clipping, exact $\pi_{\mathrm{rel},j}$) and proof-intermediate algebra. Fix the comma typo at `main_sec1_to_4.tex:L321` (`\exp\{-n D_{\mathrm{KL}}(\dots)\},` $\to$ `.`).

### Item 3: Acronyms — Exact Inventory & Unregistered/Unexpanded Audit
- `8b40d06` tracks `50` acronyms in `Symbol_Formula_Acronym_Audit_ORv9_20261128.md`, **but audit reveals:**
  1. **Unexpanded acronyms in Main/EC:** **`POSLS-KG`** (appears **62 times**, NEVER expanded anywhere!), **`HVI`** (`ec_appendix_c_specs.tex:L67`, never expanded!), **`SP15`** (`ec_appendix_c_specs.tex:L47`, never expanded as California ISO South-of-Path-15 hub!), **`NoRep-NoOCBA`** (`fig3_ablation_sensitivity.png` & `ec_appendix_c_tables.tex:L32`), **`NoTailCal`** & **`NoHet`** (`ec_appendix_c_tables.tex:L32`), **`MW`/`MWh`** (standard units, OK, or expand once as megawatts/megawatt-hours).
  2. **Inaccurate registry flags:** Registry claims `TR` is `"Main: unused"` (false: used at `main_sec1_to_4.tex:L332`), claims `OCBA` is `"EC: unused"` (false: used in EC A & C), omits `R&S` (used in Main Sec 2.1 & Table 1), and omits named algorithm acronyms (`COMPASS`, `MO-COMPASS`, `MO-SCORE`, `TSSO`, `eTSSO`, `ParEGO`, `TuRBO`, `SCBO`, `MORBO`, `SAASBO`, `CASMOPOLITAN`).
  3. **Inconsistent naming:** `California ISO` (Fig. 5 caption) vs `CAISO` (text); `Microgrid-24` (`ec_allocation.tex:L45`) vs `Microgrid-BESS-24` (everywhere else).

### Item 4: Clarity & Prominence of Innovations in the Introduction
- Current Section 1 (`main_sec1_to_4.tex:L1–21`) is readable (~690 words) and zero-equation, **but:**
  - Contributions are buried in 3 dense prose paragraphs (Lines 15–19) without a dedicated `1.1. Main Contributions` subsection or bulleted visual hooks (unlike `Wang et al. 2020`, `Parmentier 2021`, `Zhang et al. 2023`, and Tan's Word draft).
  - The fundamental novelty—why *pure-error-anchored structured variance learning + post-pooling Total-SSE conservation + coordinated exploration/replication/confirmation* solves a genuinely distinct operational problem from GMRF-DOvS, homoscedastic MOBO, and unstructured hetGP—should be stated upfront with sharper contrast and zero defensive hedging.

### Item 5: Mathematical Derivations, Lemmas, Theorems, Proofs & Main$\leftrightarrow$EC Cross-References
**Five concrete mathematical/structural gaps verified in `main_sec1_to_4.tex` & `ec_appendix_b_proofs.tex`:**
1. **Missing Proof of Main Lemma 1 (`lem:chance_reform`):** Main Lemma 1 (Chance-constraint reformulation with generalized quantile $q(x)$ accommodating point-mass atoms + event-preserving monotone map $g$) has **NO proof anywhere in Main or EC Appendix B**! (Must add a clean 5-line proof in EC Appendix B using right-continuity of the CDF!).
2. **Broken Main$\leftrightarrow$EC Numbering & Ordering:**
   - `Main Lemma 1` $\to$ missing in EC!
   - `Main Lemma 2` $\to$ `EC Lemma B.1` (shifted!)
   - `Main Lemma 3` $\to$ `EC Lemma B.2` (shifted!)
   - `Main Prop 3` (margin error + CS bound + binomial veto) $\to$ **split into `EC Prop B.4` and `EC Prop B.5`**, while `Main Prop 4` (UK rank-1) sits **in between them as `EC Prop B.3`**!
   - `EC Lemma B.3` (DKW quantile reference bound) is **never referenced anywhere in Main**!
   - **Fix:** Align Main and EC Appendix B strictly 1-to-1 in identical order (e.g., *Proof of Lemma 1*, *Proof of Lemma 2*, ..., *Proof of Proposition 4*, *Proof of Theorem 2*, plus explicitly cite the auxiliary DKW Lemma in Main Section 4.3!).
3. **Tighten Main Theorem 2 / EC Theorem B.2 (`thm:hv_decomp`):**
   - Explicitly state (i) $(R_1, R_2)$ is the HV reference point, and (ii) both true objectives $\mu_{1:2}(x)$ and surrogate means $\hat\mu_{1:2}(x)$ on $\mathcal{U}_{\mathrm{vis}}$ lie in $[L_1, R_1]\times[L_2, R_2]$ (which ensures the $-\epsilon_1\epsilon_2$ corner term has the favorable negative sign!).
   - Expand the one-line assertion of $L_{\mathrm{HV}}=(R_2-L_2)\epsilon_1+(R_1-L_1)\epsilon_2$ into a rigorous 4-line boundary-slice / dominated-region proof.
4. **Clarify DKW Lemma (`ec:lem:quantile`):** Explicitly state that $F$ is continuously differentiable with density $f(u) \ge f_{\min} > 0$ on $[q-h, q+h]$, and write out the 2-line upper/lower endpoint verification at $q \pm a_\delta/f_{\min} \in (q-h, q+h)$.
5. **Clarify Auxiliary Lasso Intercept (`ec:thm:sparse`):** State explicitly whether $\varphi_v(x)$ includes the constant column (or centered targets eliminate intercept) so the reader sees clearly how the reference model relates to Algorithm A.2's unpenalized intercept.

### Item 6: Code-to-Math / Pseudocode / Experiment Consistency & Lean 4 Verification
- **Two verified code-to-EC discrepancies in `ec_appendix_a_algorithms.tex`:**
  1. `ec_appendix_a_algorithms.tex:L45` states singleton LOO squared residuals $e_{-j,k}^2$ are *"floored at $0.05\,\mathrm{median}_{l\in\mathcal S}(e_{-l,k}^2)$"*. **Actual code (`s_hetmoo/surrogate.py:L506–507`)** computes `med_sq = median(sq_raw) / 0.4549364` (chi-squared median scaling!) and **shrinkage moderation** `(sq_raw + 0.05 * med_sq) / 1.05`, NOT hard flooring!
  2. `ec_appendix_a_algorithms.tex:L66` writes the singleton epistemic filter condition using in-sample posterior variance $\hat v_{\mu,k}(x_j) \le \kappa_{\mathrm{epi}} \max(\dots)$. **Actual code (`s_hetmoo/surrogate.py:L692`)** computes **LOO epistemic variance** `v_epi = max(std_loo**2 - sig2_prev / n_arr, 0.0)`, NOT in-sample $\hat v_{\mu,k}(x_j)$!
  3. `ec_appendix_a_algorithms.tex:L70` leaves $\pi_{\mathrm{rel},j}$ undefined; actual code (`surrogate.py:L703–706`) sets $\pi_{\mathrm{rel},j} = s_{\max,k,j}^2 / (s_{\max,k,j}^2 + v_{\mathrm{epi},k,j})$ and scales $e_{-j,k}^2$ by $\sqrt{\pi_{\mathrm{rel},j}}$ before `0.20` geometric moderation!
- **Lean 4 & SymPy Verification (`S_HetMOO_Proofs.lean`, `verify_symbolic_proofs.py`):**
  - Verified all 6 Lean 4 rational scalar cores compile with zero `sorry` and zero extra axioms (`uk_rank1_sherman_morrison_identity`, `total_sse_scaling_conservation`, `cauchy_schwarz_amgm_blend_bound`, `one_sided_hybrid_monotonicity`, `chance_margin_error_decomposition`, `convex_pooling_bounds`), and SymPy/NumPy verifies 25 random $8\times 8$ SPD matrix checks (`err < 6e-13`).
  - **Upgrade opportunity (Lean 4):** Also formalize the **2D HV perturbation upper bound algebraic inequality** (`(R1-L1)*(R2-L2) - (R1-L1-e1)*(R2-L2-e2) <= (R2-L2)*e1 + (R1-L1)*e2` for $e_1, e_2 \ge 0$) and the **integer budget $r_0^\star=3$ inequality** ($\lfloor B/2 \rfloor < 3\lfloor B/3 \rfloor$ for $B=3q+s, q\ge 1, s\in\{0,1,2\}$) in Lean 4, and update Lean header comments to match the unified Main$\leftrightarrow$EC numbering!

### Item 7: Bibliography Audit (Entry-by-Entry Accuracy, DOIs, Claim Support, & Missing Literature)
- **Bijection:** `62/62` Main entries cited 1-to-1; `15/15` EC entries cited 1-to-1 (zero uncited or missing keys).
- **Verified Gaps & Issues:**
  1. **ZERO DOIs (`0/62` Main, `0/15` EC):** Add verified DOIs (or URLs for NeurIPS/ICML/UAI/AISTATS proceedings) for every single entry!
  2. **Incomplete bibliographic metadata:** `Ament2023` (*NeurIPS 36*) lacks page/article range (`pp. 20577–20612`); check every NeurIPS/UAI/ICML/AISTATS entry for complete page ranges.
  3. **`Anonymous2023Working` (`bibliography_or_v8.tex:L17`):** Citing an unpublished, author-blinded working manuscript as a major row in Table 1 and as a named baseline (`POSLS-KG (VEPM)`) invites referee skepticism. Ground the linear-belief KG / variance-sharing baseline narrative in published `Negoescu et al. (2011)` + `Zheng et al. (2022)` + `Chen et al. (2019)`, and clarify the VEPM partition benchmark cleanly without over-relying on an unpublished manuscript.
  4. **Missing nearest-neighbor citations:** Add the 10 high-priority *OR* / INFORMS / SO papers verified in Section 4.4 (`Lu et al. 2020`, `Wang et al. 2020`, `Zhang et al. 2023`, `Lam & Zhang 2024`, `Gu et al. 2024`, `Tay & Osorio 2024`, `Cooper & Hunter 2020`, `Eckman et al. 2023a,b`, `Fan et al. 2025`, `Daulton et al. 2024`).
  5. **Claim-support spot check:** Existing 62 entries accurately reflect their source papers (e.g., `Binois 2018/2019`, `Ankenman 2010`, `Salemi 2019`, `Lei 2018`, `Smyth 2004`, `Chen & Chen 2008`, `Cohen & Migliorati 2017`, `Green et al. 2006/2007`); one minor polish: explicitly verify the `Rojas Gonzalez, Branke & Van Nieuwenhuyse (2025)` EJOR vol/issue/pages `322(2), 599–614` + DOI during bibliography verification stage.

### Item 8: Scrubbing Internal Vocabulary, Engineering Slang, & Verification-Log Phrasing
Verified hits across `paper/or_v9_20261128/` that should be replaced with crisp *Operations Research* terminology:

| Internal / Engineering Term (`8b40d06` Count) | Where Found | Clean *OR* Publication Replacement |
|---|---|---|
| `veto` / `vetoed` (4 Main, 15 EC) | Main Sec 1, 4.3, 4.4; EC A, B | *binomial exceedance screen / statistical exclusion criterion* |
| `singleton` (8 Main, 13 EC) | Main Sec 4.2, 4.4; EC A, B | *unreplicated design ($n_i=1$)* / *single-replication observation* |
| `rescreen` / `rescreening` (2 Main, 4 EC) | Main Sec 4.4; EC A | *periodic model-support refresh / feature re-selection* |
| `three-pass` (2 Main, 3 EC) | Main Sec 4; EC A | *synchronized mean–variance update* |
| `plug-in` / `GaussPlugin` (7 Main, 3 EC) | Main Sec 5, Fig 3, Tab 4; EC A, C | *Gaussian-quantile variant* (`S-HetMOO (Gaussian quantile)`) |
| `R1-ZeroRep` (11 Main, 7 EC) | Main Sec 5, Fig 1–5, Tab 2, 4; EC C | *Unreplicated variant* (`Unrep-HetMOO` or `S-HetMOO (r=1)`) |
| `Pooled-S-MOO` (6 Main, 6 EC) | Main Sec 5, Fig 1–5, Tab 2, 4; EC C | *Homoscedastic variant* (`Hom-S-MOO` or `S-HetMOO (pooled)`) |
| `NoRep-NoOCBA`, `NoTailCal`, `NoHet` | Fig. 3(a), EC C.2 (`L32`) | Descriptive labels matching Main Table 3 (*No adaptive/Stage-3 rep.*, *Gaussian quantile*, *Pooled variance*) |
| `7,000 executed ... plus 160 ablation records ... 12,172,000 physical simulation calls` | `ec_appendix_c_tables.tex:L4` | Remove internal execution-ledger accounting completely; state cleanly *"All experiments use 20 paired macroreplications across budgets $N\in\{300,500,800\}$."* |
| `Descriptive Optimization Wall-Clock Time` | Fig. 2(b) x-axis, Main `L83, L95` | *Optimization Wall-Clock Time (s, log scale)* (put heterogeneous-node note concisely once in the text/footnote, not in the axis label!) |
| `clipping`, `floor`, `fallback`, `midpoint`, `nugget`, `shaved` | Main & EC | *truncation / lower bound / default selection rule / mid-stage refresh / regularization ridge / peak-shaved* |
| `Auxiliary formal and symbolic verification scripts` | Main `L177` | Keep brief & natural in Code Availability statement (do not oversell or over-apologize). |

### Item 9: Over-Defensiveness & Self-Undermining Tone Audit
Following several defensive audit cycles, `8b40d06` over-corrected into **habitual apologetic hedging** (`14` explicit defensive hits in Main, `4` in EC):
1. **Abstract (`S_HetMOO_Operations_Research_Manuscript.tex:L39`):** Ends with *"...while identifying the costs of confirmation and the limits of the resulting recommendations."* — **Never end an *OR* Abstract on `"limits"`!** End on the operational/methodological takeaway.
2. **Main Sec. 3.3 (`main_sec1_to_4.tex:L162`):** *"The factorization is a working approximation even when the physical output channels are correlated."* $\to$ Reframe positively: *"The factorized posterior yields a tractable seven-point quadrature rule that integrates both mean and log-variance uncertainty."* (Scope note on cross-channel correlation belongs once in a short Remark or Conclusion!)
3. **Main Sec. 4.2 (`main_sec1_to_4.tex:L248`):** *"Local prediction accuracy remains an empirical question."* $\to$ **Delete!** Every estimator's finite-sample accuracy is evaluated empirically in Section 5; stating this mid-algorithm sounds unconfident.
4. **Main Sec. 4.3 (`main_sec1_to_4.tex:L286`):** Repeats the *conformal-guarantee disclaimer* already stated in Sec. 2.3 (`L50`). State once cleanly, not twice!
5. **Main Sec. 4.4 (`main_sec1_to_4.tex:L371`):** *"Its sufficient admission condition is a reference model for understanding these losses."* $\to$ Replace with active analytical framing explaining *what* Theorem 2 reveals (exact trade-off between boundary buffer, interior discovery, selection, and objective error!).
6. **Main Sec. 5 (`S_HetMOO_Operations_Research_Manuscript.tex:L87,89,91,127,129,145,147,149`):** Uses `"not significant"` / `"non-significant"` **10 times in Main Section 5 alone** (and 4 more times in EC C.2), often structuring entire paragraphs around where `S-HetMOO` did *not* achieve significance rather than foregrounding what mechanism was discovered! **Fix:** Report exact adjusted $p$-values transparently in tables (never hide non-significance!), while organizing the **prose** around **positive findings, structural mechanisms, and comparative trade-offs**, confining limits cleanly to a single concise paragraph in Section 6 (Conclusion)!

### Item 10: Main vs. EC Content Allocation, Reader Flow, & Empirical Sufficiency
- **Main (31p) vs. EC (31p) Allocation:**
  - *Strengths:* Main stays comfortably within *OR*'s ~32-page limit; EC holds full tables and proofs.
  - *Weaknesses:*
    1. **Main lacks a clean Algorithm 1 Overview Box**: Readers must jump immediately to EC Appendix A just to see the 3-stage loop structure. Adding a crisp 15-line **Algorithm 1 (Overview of `S-HetMOO`)** box in Main Section 4 dramatically improves self-contained readability (mirroring `Lu et al. 2020`, `Wang et al. 2020`, `Zhang et al. 2023`)!
    2. **Main lacks a Pedagogical Illustrative Example** (mirroring `Ankenman 2010` Sec. 2.1–2.2 & `Baucells & Zorc 2024` Sec. 3.3).
    3. **EC Appendix B duplicates 100% of Main Lemma/Prop/Theorem statements out of order**, inflating EC by ~5 pages while breaking 1-to-1 lookup.
    4. **Main Table 2 drops `MORBO-c`** and uses opaque `P1–P10` row labels, forcing readers to cross-check EC Table C.1 & C.3 simultaneously.
- **Empirical Sufficiency Assessment:**
  - Across **10 synthetics ($d=5..50$) + 2 real-scale 24D operational simulators + 24 ablations/sensitivities + 3 budgets + 20 paired seeds**, the *breadth* of experimentation is already *Operations Research*-grade (even stronger if we also summarize the **IGD** confirmation from `metric_budget_20261128` cleanly!).
  - The **ONLY empirical insufficiency** is **not breadth, but mechanism alignment on the 24D operational cases & `R1-ZeroRep` comparison**: specifically, under `8b40d06`, Stage-2 adaptive replication barely activates (`0.20–1.55` calls) on the two flagship operational cases, and `S-HetMOO` trails `R1-ZeroRep` on `ED-Staff-24` CVR and `Pooled-S-MOO` on `Microgrid-BESS-24` HV/CVR. Fixing Defects D1–D2 + censoring-aware variance regularization (Track A below) directly resolves this empirical gap!

### Item 11: Strict Visual & Numerical Audit of EVERY Figure & Table (Direct PNG Inspection)
We visually inspected all five figures (`fig1..fig5.png`) and key rendered manuscript pages (`qa/main-01.png`, `main-28..31.png`):

| Figure / Table | Verified Visual, Numerical, or Notational Defects | Concrete Fix |
|---|---|---|
| **Figure 1** (`fig1_scaling_synthetic.png`) | Omits `HD-Spectral-30` and `Het-RZDT1` (two flagship wins) while showing 5 panels where `S-HetMOO` sits mid-pack or bottom (`Homo-Null-20`, `HD-Nonlin-20`, `HD-Skewed-20`, `HD-Sparse-20`, `Het-RZDT2`). Top row omits budget numbers (acceptable if clearly shared). | Select a **balanced 6-panel regime matrix** covering all core mechanisms: `Het-RZDT1` (5D smooth het), `Het-RZDT2` (disconnected 2-branch), `HD-Sparse-50` (50D misaligned), `HD-Nonlin-20` (non-poly kink), `HD-Spectral-30` (ordered DCT win), `Homo-Null-20` (homoscedastic control) — or show all 8 core regimes cleanly in a $2\times 4$ panel! |
| **Figure 2** (`fig2_mechanism_diagnostics.png`) | **(1) Unlabeled red vertical dotted line at `CVR = 5%` in panel (a)**—not in legend, not in plot annotation, not mentioned in caption! Also visually conflates `CVR` with $\alpha=5\%$. **(2)** Panel (b) x-axis uses internal defensive label `"Descriptive Optimization Wall-Clock Time"`. | Either label the reference line explicitly (e.g., `"5% CVR reference"`) and explain it in the caption, or remove it cleanly; rename x-axis to `"Mean Optimization Wall-Clock Time (s, log scale)"`; annotate the Pareto-optimal HV–CVR frontier visually! |
| **Figure 3** (`fig3_ablation_sensitivity.png`) | **(1)** Panel (a) y-axis uses undefined internal code labels **`NoRep-NoOCBA`** and **`GaussPlugin`** (mismatching Table 3's `"No adaptive or Stage-3 replication"`!). **(2)** Inconsistent Python banker's rounding (`92.25 -> 92.2%` vs `90.75 -> 90.8%`). **(3)** X-axis stretches to ~145 with ticks stopping at `100`. | Align panel (a) labels 100% with Table 3; use consistent half-up rounding (or 2 decimals); tighten x-axis range/annotation placement cleanly. |
| **Figure 4** (`fig4_ed24_operational.png`) | **(1)** Legend shows **plain colored lines with NO markers**, whereas panel (a) relies on markers to distinguish curves! **(2)** Panel (a) x-axis omits symbol `$\mu_1(x)$` (while y-axis shows `$\hat\mu_2^{\mathrm{OOS}}(x)$`), and one outlier point at `x=1.65` (beyond `hv_ref=1.55`!) wastes 25% of horizontal plot area. **(3)** Panel (b) x-axis writes `$1-\hat p_{\mathrm{OOS}}(x)$ (%)` (unit mismatch: $1-\hat p \in [0,1]$, ticks are `0..100`!). **(4)** Inset title uses hyphen `90-100%` instead of en-dash `90–100%`. | Add matching markers to legend; label x-axis `Normalized Daily Staffing Cost $\mu_1(x)$`; clip x-axis cleanly to `[1.04, 1.55]` (marking `hv_ref` boundary or noting the 1 point outside HV box); write `$100(1-\hat p_{\mathrm{OOS}}(x))$ (%)`; use en-dash `90–100%`. |
| **Figure 5** (`fig5_microgrid24_operational.png`) | **(1)** Titles say **`Holdout Plans`** / **`Holdout Reliability`** while axes & Fig. 4 say **`OOS`** (terminology inconsistency!). **(2)** Same missing-marker legend defect & `$1-\hat p_{\mathrm{OOS}}(x)$ (%)` unit mismatch as Fig. 4. | Unify terminology (`Out-of-Sample` / `OOS` across both Fig. 4 and Fig. 5); add matching markers to legend; fix percentage formula `$100(1-\hat p_{\mathrm{OOS}}(x))$ (%)`. |
| **Table 1** (`lit_position.tex`) | Features unpublished `Anonymous (2023)` as a full literature row; missing 2020–2025 *OR* / INFORMS streams (`Lu 2020`, `Zhang 2023`, `Gu 2024`, `Tay & Osorio 2024`). | Anchor all literature rows strictly on **published** peer-reviewed papers; expand coverage concisely to include 2020–2025 *OR* & INFORMS advances. |
| **Table 2** (`main_synthetic.tex`) | **(1) Drops `MORBO-c`** (only 8 of 9 policies shown!). **(2)** Opaque `P1–P10` labels without benchmark names. **(3)** No bolding of best HV/CVR or Holm-significance markers (`*`/`†`). | Include all 9 policies (compact `scriptsize` + `tabcolsep=1.8pt`), add concise benchmark names (`P1: Het-RZDT1` etc.), bold best values and mark Holm significance cleanly! |
| **Table 3 & Table 4** (`main_ablation.tex`, `main_engineering.tex`) | No bolding of best HV/CVR or Holm markers; Table 4 omits `All-Feas (%)` or `OOS Calls` summary column and mixes internal variant names (`GaussPlugin`, `R1-ZeroRep`, `Pooled-S-MOO`). | Add clean bolding + Holm-significance superscripts; unify human-readable variant names across Main, Figures, and EC. |
| **EC Tables** (`ec_allocation.tex`, `ec_components.tex`, etc.) | `ec_allocation.tex:L45` writes `Microgrid-24` instead of `Microgrid-BESS-24`; 1-decimal rounding causes row sums to drift by `0.1` (`585.4+24.7+80.0=690.1`); `ec_components.tex` uses internal slugs `NoRep-NoOCBA`, `NoTailCal`, `NoHet`. | Standardize benchmark & ablation labels; ensure rounded table totals reconcile cleanly; scrub internal slugs. |

### Item 12: Core Narrative Focus (Eliminating Dev/Intermediate Clutter)
Remove all traces of project-history/development artifacts from Main & EC:
- Delete the `"7,000 executed runs + 160 ablation records ... = 12,172,000 physical simulation calls"` accounting paragraph (`ec_appendix_c_tables.tex:L4`).
- Scrub all internal developmental variant slugs (`R1-ZeroRep`, `Pooled-S-MOO`, `GaussPlugin`, `NoRep-NoOCBA`, `NoTailCal`, `NoHet`) and replace with clean scientific ablation descriptors (*Homoscedastic*, *Unreplicated*, *Gaussian-quantile*, *No adaptive/terminal rep.*).
- Remove repetitive audit-defense prose (`"working approximation"`, `"local prediction accuracy remains an empirical question"`, `"this table does not attribute..."` verbose footnote, `"descriptive wall-clock time"`). Keep the entire paper tightly focused on **one unified finalized model, algorithm, analytical characterization, empirical evaluation, and managerial insight**.

---

## 6. Strategic Decision & Executable Stage-Gated Research Plan / Execution Pipeline

### 6.1 Strategic Choice: Track A (Recommended for *OR*) vs. Track B (Fastest Zero-Simulation Path)

Before editing `8b40d06` or launching any server task, please select between two 100% rigorous, zero-cheating tracks:

| Feature | **Track A: Principled `S-HetMOO` Algorithmic Upgrade + Full *OR* Overhaul (Recommended for *OR*)** | **Track B: Zero-Simulation Full *OR* Manuscript, Theory, Literature & Visual Overhaul** |
|---|---|---|
| **Core Action** | Fix the **3 genuine, code-verified defects inside `S-HetMOO` only** (D1: decoupled mean/variance subspaces + low-dim ARD mean GP; D2: correlated-feature-aware variance shrinkage + confirmed-front admission eliminating unconfirmed singleton leakage; D3: right-censoring-aware lower variance envelope + scale-invariant Stage-2 replication) $\to$ **re-run `S-HetMOO` (and matching ablations) on GPU/CPU cluster via `scheduleurm` while keeping ALL 6 external baselines & ALL 12 benchmarks 100% BIT-FOR-BIT UNCHANGED** $\to$ complete full 12-point *OR* manuscript overhaul. | Keep **100% of `8b40d06` code & experimental results unchanged** $\to$ execute complete 12-point *OR* structural, theoretical, bibliographic, notational, anti-overdefensive, and visual overhaul. |
| **Directly Solves `R1-ZeroRep` & `Pooled-S-MOO` Empirical Tension?** | **YES** (validated via an upfront fast **Stage-0 Pilot Gate** on 5 seeds $\times$ 4 stress cases BEFORE committing to any full 20-seed re-run!). | **No** (can only reframe honestly as a quality–risk–validation trade-off; tough *OR* referees may still question `ED-Staff-24` CVR `25.9%` vs `10.8%` and `Microgrid` `0.0114` vs `0.0150`). |
| **Zero-Cheating Compliance** | **100%:** Zero changes to external baselines, zero changes to benchmarks/seeds/budgets, single fixed parameter set across all 12 problems, full 20-seed paired recomputation logged cleanly. | **100%:** Zero changes to any numbers. |
| **Compute & Time Cost** | Pilot Gate (~15–25 min on remote cluster via `scheduleurm`); if Pilot passes, full `S-HetMOO` + internal ablations 20-seed run (~2–4 hr on cluster; **zero need to re-run the 6 external baselines**, saving ~80% compute!). | Zero cluster compute; pure local writing, Lean 4, figure regeneration, and LaTeX QA (~1 session). |

---

### 6.2 Detailed Stage-Gated Executable Research Plan & Execution Pipeline

#### Stage 0 (Track A Only — Fast Algorithmic Validation Gate, Zero Risk)
- **Goal:** Implement and test the 3 principled fixes *strictly inside `s_hetmoo/`* (100% single fixed parameter set across all problems; ZERO changes to `baselines/` or `benchmarks/` or `engineering_cases/`):
  1. **M1 (Decoupled Mean/Variance Subspaces + Compressed ARD Mean GP):** Separate `mean_active_dims` (from mean-trunk selection only) from `var_active_dims` (variance dictionary + trust-region perturbation), eliminating pure-variance noise `{5,6}` from the mean GP kernel; upgrade the compressed $\le 8$D residual Matérn-5/2 GP from scalar isotropic `ls` to fast **compressed-subspace ARD** ($\ell_{k,1},\ldots,\ell_{k,d_{\mathrm{sub}}}$, $d_{\mathrm{sub}} \le 8$, fitted via bounded L-BFGS-B on `rescreen=True` steps only!).
  2. **M2 (Principled Variance Shrinkage + Right-Censoring Envelope):** Replace over-conservative raw Bonferroni `p_raw * p_v` with effective-rank/BH-calibrated eBIC shrinkage so genuine 24D queueing heteroscedasticity on `ED-Staff-24` is preserved (`rho3` no longer collapses to `0.093`!) while `Homo-Null-20` stays strictly protected (`rho3 ~ 0`!). When right-censored zero-SSE anchors exceed a positive fraction (`Microgrid-BESS-24` droop clamping), apply a principled **censoring-aware lower variance envelope** so clamped $r_0=3$ anchors cannot pull predicted $\hat\sigma_3^2(x)$ aggressively below the pooled risk floor.
  3. **M3 (Scale-Normalized Stage-2 Replication + Confirmed-Front Integrity):** Normalize `decision_stake` relative to current frontier scale so Stage-2 adaptive replication genuinely activates on narrow-HV operational cases (`ED-Staff-24`, `Microgrid-BESS-24`, targeting ~3–8% of Stage-2 budget instead of `0.03%–0.25%`!), and tighten `_recommend_final_front` so unconfirmed $n_i=1$ singletons do not bypass Stage-3 confirmation on high-dimensional simulators (`max_finalists` scaled cleanly or stricter confirmed-front priority).
- **Execution:** Submit a bounded **5-seed Pilot** via `scheduleurm` on 5 diagnostic stress cases: `Homo-Null-20` (null-protection guard), `HD-Nonlin-20` (mean-misspecification guard), `HD-Sparse-20` (ARD subspace gain check), `ED-Staff-24`, and `Microgrid-BESS-24`.
- **Stage-0 Pass/Fail Gate (Stop Condition):**
  - `Homo-Null-20`: mean `rho3 <= 0.15` AND HV $\ge 94.5\%$ (no overfitting!).
  - `HD-Nonlin-20` & `HD-Sparse-20`: mean HV improves by $\ge +1.0$ pp while keeping CVR $\le 2.0\%$.
  - `ED-Staff-24` ($N=800$): strict CVR drops below `15%` (beating or matching `R1-ZeroRep`), strict HV $\ge 0.57$, and `s2_rep >= 10`.
  - `Microgrid-BESS-24` ($N=800$): strict HV $\ge 0.0145$ (matching/exceeding `Pooled-S-MOO`), CVR $\le 26\%$, and `s2_rep >= 8`.
  - **If Pilot FAILS any gate after at most 2 principled iterations:** STOP algorithmic edits cleanly and revert to **Track B** (zero endless tuning, zero overfitting!).

#### Stage 1 (Track A Only — Full 20-Seed Paired Recomputation via `scheduleurm`)
- **Goal:** Re-run **only** `S-HetMOO` (plus its matching internal ablations `Hom-S-MOO`, `Unrep-HetMOO`, `Gauss-Quantile`, and the 24 ablation/sensitivity configs) across all 12 problems $\times$ 3 budgets $\times$ 20 paired seeds via `scheduleurm`, merging seamlessly with the **100% untouched** 20-seed results of all 6 external baselines!
- **Verification Gate:**
  - 100% run completion (`20/20` seeds per cell, zero failed/missing items).
  - Recompute all paired Wilcoxon-Holm tables, OOS validation tables, budget allocation tables, and IGD cross-checks via deterministic aggregation script; pull only compact summary CSVs/JSONs locally (per `<RULE[scheduleurm.md]>`).

#### Stage 2 (Both Tracks — Unified Notation Bijection, Code-Math Alignment, & Proof/Lean 4 Upgrade)
- **Goal:** Achieve 100% zero-collision mathematical notation, 1-to-1 Main$\leftrightarrow$EC theorem alignment, zero proof gaps, and exact code-to-pseudocode faithfulness.
- **Concrete Actions:**
  1. Build a **Master Symbol Bijection Table** resolving all 12 verified collisions (`h`, `w/W`, `b`, `r`, `\ell`, `q`, `M`, `P/p`, `\eta_w`, `z`, `g/\kappa/\delta`, `\mathcal E`).
  2. Fix the **3 verified code-to-EC discrepancies** in `ec_appendix_a_algorithms.tex` (`L45` `/0.4549364` shrinkage moderation, `L66` LOO epistemic variance `v_epi`, `L70` explicit formula for $\pi_{\mathrm{rel},j}$) + sync any Track A updates.
  3. Re-index EC Appendix B strictly **1-to-1 with Main** (`Lemma 1..4`, `Proposition 1..4`, `Theorem 1..2`), **add the missing proof of Main Lemma 1**, integrate the orphaned DKW Lemma into Main Section 4.3, tighten Main Theorem 2's bounded-box & $L_{\mathrm{HV}}$ proof, and eliminate all 19 verbatim duplicated displays between Main and EC.
  4. Extend `S_HetMOO_Proofs.lean` with machine-checked proofs of the **2D HV perturbation algebraic bound** and **integer $r_0^\star=3$ inequality**, re-run `lean` + `verify_symbolic_proofs.py`.
- **Verification Gate:** Automated AST/LaTeX symbol parser confirms **0 symbol collisions**, **0 undefined symbols**, **0 verbatim Main/EC formula duplicates**, **1-to-1 Main$\leftrightarrow$EC theorem numbering**, **0 Lean `sorry`/extra axioms**, and **100% code-to-EC line audit pass**.

#### Stage 3 (Both Tracks — *OR*-Aligned Bibliography Upgrade & DOI Verification)
- **Goal:** Upgrade references to full *Operations Research* standard with 100% verified metadata and DOIs.
- **Concrete Actions:**
  1. Add the **10 verified high-priority citations** from `E:\从Dell移动到X1\OR-JOC文献` (`Lu et al. 2020 OR`, `Wang et al. 2020 OR`, `Zhang et al. 2023 OR`, `Lam & Zhang 2024 OR`, `Gu et al. 2024 TransSci`, `Tay & Osorio 2024 TransSci`, `Cooper & Hunter 2020 IJOC`, `Eckman et al. 2023a,b IJOC`, `Fan et al. 2025 JORSC`; verify publication details of `Daulton et al. 2024 HVKG` before including).
  2. Verify every single entry (authors, title, year, journal, volume/issue/pages, **DOI**) across Main and EC bibliographies; complete missing pages (e.g., `Ament2023`); cleanly handle `Anonymous2023Working` without elevating an unpublished working paper into Table 1's main lineage.
  3. Verify claim-support fidelity for every in-text citation against the original PDFs.
- **Verification Gate:** `100%` Main & EC `\cite` $\leftrightarrow$ `\bibitem` bijection; `100%` DOI/proceedings-URL coverage; zero unverified metadata.

#### Stage 4 (Both Tracks — Full *OR*-Aligned Structural Rewrite, Anti-Overdefensiveness, & Jargon Scrub)
- **Goal:** Re-architect Main Manuscript (`paper/or_v10_...`) and EC to mirror the 11 published *OR* articles + Tan's Word manuscript.
- **Concrete Actions:**
  1. Rewrite **Abstract** (ending on scientific/operational impact, zero `"limits"` closing), **Section 1** (with explicit **`1.1. Main Contributions`** subsection and zero equations), and **Section 2** (3-stream lineage synthesis incorporating all new 2020–2025 *OR*/INFORMS papers + upgraded Table 1).
  2. Add a concise **Pedagogical Illustrative Example** in Section 3.3/4.1 and a clean **Algorithm 1 Overview Box** in Section 4.4.
  3. Rewrite **Section 5** around positive discoveries, mechanistic insights, and an *OR*-style **Section 5.3 Summary of Insights and Practical Guidelines** (mirroring `Lam & Zhang 2024` Sec. 6.3), reporting exact Holm $p$-values cleanly in tables while removing the 14+ repetitive apologetic hedges.
  4. Rewrite **Section 6 (Conclusion)** with one clean, disciplined limitations & future-research paragraph (mirroring `Ankenman 2010` Sec. 5).
  5. Execute full **Item 8 & Item 12 scrub**: eliminate all internal slugs (`R1-ZeroRep`, `Pooled-S-MOO`, `GaussPlugin`, `NoRep-NoOCBA`, `NoTailCal`, `NoHet`), engineering slang (`veto`, `singleton`, `rescreen`, `three-pass`, `guard`), and the EC C.2 execution-ledger paragraph (`7,000 + 160 = 12,172,000`).
- **Verification Gate:** Automated jargon/hedging scanner returns **0 internal slugs**, **0 execution-ledger artifacts**, **0 defensive disclaimers outside dedicated scope/limitation remarks**, and Main stays $\le 32$ total pages (non-ref $\le 28$p).

#### Stage 5 (Both Tracks — Publication-Grade Figures & Tables Regeneration + Visual QA)
- **Goal:** Fix every verified visual, numerical, and notational defect across all 5 Figures and all Main & EC Tables.
- **Concrete Actions:**
  1. Regenerate **Fig. 1** (balanced 6- or 8-panel regime showcase including `HD-Spectral-30` & `Het-RZDT1`), **Fig. 2** (explicitly label or remove red `CVR=5%` line; clean `"Mean Optimization Wall-Clock Time"` x-axis), **Fig. 3** (human-readable labels matching Table 3, consistent half-up rounding), **Fig. 4 & Fig. 5** (matching legend markers, unified `OOS` titles, `$100(1-\hat p_{\mathrm{OOS}}(x))$ (%)` unit fix, `$\mu_1(x)$` x-axis label & `[1.04, 1.55]` clip on Fig. 4(a), en-dash `90–100%`).
  2. Upgrade **Table 2** (restore `MORBO-c`, readable benchmark names, bold best HV/CVR, Holm markers), **Table 3 & Table 4** (bolding, Holm markers, unified descriptors), and fix `ec_allocation.tex` (`Microgrid-BESS-24` & reconciled totals).
- **Verification Gate:** Visual inspection via `read_file` of **every single regenerated PNG figure** and **every rendered PDF page** of Main & EC (zero overlapping labels, zero clipped margins, 100% number match to merged CSVs).

#### Stage 6 (Both Tracks — Final Automated Audit, Traceable Revision Report, & Clean Local Commit)
- **Goal:** Run an upgraded, truly semantic **12-Point Verification Script** (checking true symbol collisions, true acronym expansions across text + tables + figures, exact CSV-to-LaTeX numeric parity, Lean 4 + SymPy checks, `pdflatex` 0-error/0-warning build), generate a complete traceable `Revision_Report_8b40d06_to_ORv10.md` + upgraded `Symbol_Formula_Acronym_Audit_ORv10.md`, and make a clean local Git commit once approved.
