# FH-HetKG v6 | One probe, then price the remaining capacity

**Tier-W • Stage-2C development review • 27 December 2026**

**Decision — develop one v6 flagship, keep confirmation sealed.** Retain the eight-call integer portfolio, allow a single observed probe to change the duration of the first funded job, and use the exact *remaining* capacity values of all other jobs. Apply that rule to both new and previously observed sites. Select one observation law before the probe, keep it fixed during the job, and measure the alternative law on the identical data stream. Remove the unconditional fresh-only rule I recommended for the v5 experiment. Its predicted starvation risk materialized.

The central paper result should be a computable value of one adaptive decision within a hard budget, including an upper bound on what was discarded in screening. The pilots support testing that result. They do not establish global adaptive optimality or simultaneous gate passage.

## 1. Evidence and limits

I checked [d6aa563](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/d6aa563304d7344c92e32d86f0adbdd9a0b8422d) against [build 9303d08](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/9303d08). Only six dossier and summary files changed. The three attachments match the pinned files byte for byte. Recomputing the six-file source binding from the [manifest](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/SOURCE_MANIFEST_SHA256.json) gives `06ab7f632f494a7fee4709445b6c4915e2b8a55e8315359ff4ec4733f82eae2b`.

The [certificate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/hpc_summary/MERGE_CERT_v5_dev.json) reports 705 new records, 510 frozen comparators, and 45 plus 56 valid receipts. I checked 141 new items per development seed, 243 populated method-cells and all 226 paired contrasts against the [summary](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/hpc_summary/v5_dev_summary.csv) and [paired CSV](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/hpc_summary/v5_dev_vs_fh_hetkg.csv). The [merge code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/analyze_v5_dev_on_hpc.py#L45-L66) checks the histograms. The earlier [independent audit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/workflow/03_diagnosis/batch_006_fh_hetkg_v5_route_a_and_b/02_codex_audit.md) and private per-seed autopsy are evidence supplied by the project. I did not re-merge private JSONL shards or rerun the full pytest suite. The targeted local replays below are new diagnostics on the v5 code. No v6 performance result is being reported.

| Test | Finding |
|---|---|
| G1 | 12/22 failures, 10 passes. ED Stop 800 beats parent HV and utility, yet its .616104 HV is below BoTorch .617603. Stop 300 has **lower** utility than Full, .04489 versus .07429. |
| G2 | 90.5478%, 97.3459%, 98.9570%. The first misses SAASBO's 93.0591%. The last rounds to 99.0% but is below an exact .99 threshold. |
| G3 | 9/73 inversions, 5 Gauss, 3 FixedStage, 1 Hom. Six strict Gauss wins out of eight. Null 500 fails both the .01 gap and .01 CVR conditions. |
| Additional targets | Six operational HV and utility wins over Hom. The v4 paired results actually give **1/6** because Full already beat Hom on Microgrid 300. Nonlin 300 CVR is .021053, Nonlin 500 is zero. |
| G4 | Full 77.1672 s, Stop 84.4805 s, Cut 103.0801 s. All are pooled B=800 means. The historical gate passes. The v6 engineering target is stricter. |
| G5 | Receipt evidence complete. The [gate report](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/hpc_summary/V5_DEV_GATE_REPORT.md) explicitly records PENDING. No confirmation sign-off. |

### Two repairs that cannot suffice by themselves

**Microgrid.** All three budgets have identical counts of terminal fallback for Full and Stop, respectively 4/5, 4/5 and 3/5. At 800, Stop increased mean sequential repeats from 27.2 to 96.4 and worsened CVR from .48333 to .60. Allowing in-box repeats is a credible remedy for one failure mode. It does not solve calibration on its own.

There is a sharper lower bound. Full's five CVRs sum to approximately 2.41667. By the [dossier](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/05_plan_fidelity_and_integrity_audit.md), fallback seed 103 returned positive strictly feasible HV. The fallback is a singleton, so its CVR was zero. The other two fallbacks can contribute at most two. **Even eliminating all fallback violations leaves mean CVR at least .08333**, holding the two nonfallback outcomes fixed. G1 needs strictly below the parent's .04. The three replacement runs also need mean HV of about .02319 and mean utility above .01549, using the rounded dossier values and the certified-utility sum of the other two. Improvements on already-admitted fronts are necessary.

**Spectral.** Replacing only the 2.166 seed-102 error by zero leaves $(5\times .79440161-2.166)/5=.36120$. The four other reported errors average roughly .452. Gauss locks DCT 5/5 yet delivers .634713. Cut achieves .325736 at 500, but .396016 at 300. Neither a better lock alone nor automatic Gaussian selection can explain all of the gap.

Other useful sensitivities, conditional on the other four outcomes remaining fixed, are ED seed 103 HV of at least .59505 at 300 to match the parent and above .59913 at 800 to beat BoTorch. RZDT2 seed 102 would need about .70157 to beat SAASBO, .79861 for a .95 mean and .99861 for .99, using the dossier's rounded .576. Keep seed-specific thresholds out of the policy.

## 2. Local starvation replays and a scheduler defect

I re-executed the pinned Full optimizer at B=800 in a separate local copy using only the four development cases below. At each empty-front decision I passively rescored the same proposal pool over $1,\ldots,h$ and compared it with all physically in-box incumbents using the published v5 gains and a dense portfolio. I returned the original action without modifying its data or random streams. No operational OOS simulation was run. The counterfactual numbers measure available alternatives on visited histories, not how a policy would perform after taking them.

| Local trajectory | First eligible | Empty portfolio reviews | With in-box site | No in-box site | Reviews funding a repeat in the counterfactual DP | Terminal eligible count |
|---|---:|---:|---:|---:|---:|---:|
| ED 103 | 411 | 389 | 389 | 0 | 202 | 116 |
| Microgrid 101 | 54 | 735 | 96 | **639** | 23 | 0 |
| Microgrid 103 | never | 741 | **636** | 105 | 100 | 0 |
| Microgrid 104 | 276 | 261 | 261 | 0 | 58 | 118 |

ED 103 had 26 in-box designs at the first decision but a maximum in-box $\pi$ near $9\times10^{-6}$. At the first review in Microgrid 101 and 103 there were 20 and 30 in-box designs, respectively. Microgrid 103's maximum in-box $\pi$ over all empty reviews was only .1105. The example $\pi=.65$ illustrates the mechanism but misses how deep the local problem can be. Positive predicted gains did not imply reliable feasibility. On Microgrid 101 a physically eligible design even appeared and then disappeared. Record entry **and exit**. The analyzer averages first eligibility only over nonmissing values. Its terminal no-eligible count is a separate quantity.

**Reproduction limit.** Local Microgrid 104 ended with 131 total repeats and 118 eligible sites, whereas the dossier reports 6 and 0. Local ED 103 first eligibility at 411 and Microgrid 101/103 terminal starvation agree with the dossier. The local trajectories did not universally reproduce the HPC trajectories. The source binding matches. I cannot attribute divergence to a specific dependency or floating-point difference without synchronized action traces. The certified panel remains authoritative. Log Python, NumPy, SciPy, BLAS, CPU, initial ordered sites, action hashes, active state and top competing scores at each review. Compare the first divergent step before drawing causal conclusions. My local environment used Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0 with single-threaded BLAS.

### Three independent ways a valuable job can disappear

1. [Opening curves and dispatch](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/allocation_v5.py#L182-L221) and [the early return](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/allocation_v5.py#L380-L403) separately truncate empty-front opportunities. Remove both conditions for the flagship. My unit probe with a .65 in-box incumbent gives a one-draw repeat gain .0311245 and an eight-draw gain .0581287, while v5 takes an opening worth .000000564.
2. [Execution priority](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/allocation_v5.py#L279-L293) removes every funded repeat from the first-action choice whenever any opening is funded. A seven-call incumbent worth one and an opening worth $10^{-6}$ at any duration produce portfolio value 1.000001, LP gap zero and the **opening** as first action. Replenishment can repeatedly defer the valuable verification. A zero static LP gap cannot detect a bad order. Price both classes symmetrically. On exact ties use largest full-capacity deletion loss and then a fixed site key.
3. [Stop](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/allocation_v5.py#L321-L377) uses a three-node tree of **constraint-margin innovations**. Its objective area is an unconditional duration average. It cannot abandon because a first objective realization was bad. With $q=-.9159747417$, unit area and $\rho_t=.5\sqrt{t/3}$, its tree index is zero. The analytic three-draw option is .000249245, so a feasible fixed-block rate is .000083082. Rare-event discretization can erase useful jobs. Stop also changes screening, polishing, the 48/24 shortlist, the empty-state rule and duration. The panel cannot identify the horizon as the sole cause of the island loss.

The prior code audit also found 519 incumbent repetitions versus 34 additional within-opening draws in RZDT2 800 seed 100. Early abandonment only on openings would leave the principal source of repeated observations untouched.

## 3. Physical-reference discovery and certification

Use $f_k=\hat f_k^{\rm raw}/r_k^{\rm phys}$ and the corresponding squared scaling for variances. In the optimizer the reference is always $(1,1)$, including when there are no reports. Let $\pi=P(p_{\rm exc}\le\alpha\mid\mathcal D)$, $c=1-\beta=.75$, and $q=\Phi^{-1}(\pi)$. Separate $\mathcal I=\{i:f_{i1}<1,f_{i2}<1\}$ from $\mathcal A=\mathcal I\cap\{i:\pi_i\ge c\}$. The policy need only inspect physical quantities. No problem ID, time-series truth, out-of-sample reference or seeded exception enters.

### Exact local reward in the specified experiment

For a new or existing site let $L_j$ denote attainable local terminal utility, with competitors frozen. Its pre-action value is zero for an unobserved design and equals the current attainable value for an observed design. Define $G_{jb}=E[L_{jb}]-L_{j0}$ with $G_{j0}=0$. When $\mathcal A$ is empty every current term vanishes. For the independent Gaussian projection with frozen single-draw noise $\nu_k$, mean uncertainty $V_k$, and a scalar feasibility signal resolving fraction $\rho_b^2$, use

$$
s_{kb}=\frac{V_k}{\sqrt{V_k+\nu_k/b}},\qquad
A_{jb}=\prod_{k=1}^2\left[(1-f_k)\Phi(t_k)+s_{kb}\phi(t_k)\right],\qquad
t_k=(1-f_k)/s_{kb}.
$$

The deterministic factor is $(1-f_k)_+$. Define
$$
M(q,\rho)=\mathbb E\frac{\left[\Phi((q+\rho Z)/\sqrt{1-\rho^2})-c\right]_+}{\beta}
=\frac{\Phi_2(t,q;\rho)-c\Phi(t)}{\beta},\quad
t=\frac{q-\sqrt{1-\rho^2}\Phi^{-1}(c)}{\rho}.
$$
Use $M(q,0)=(\pi-c)_+/\beta$ and $M(q,1)=\pi$. For empty-front decisions $G_{jb}=A_{jb}M(q,\rho_b)$. Current area and expected future area are different. A design at $(1.02,.8)$ has zero current area. My deterministic test with $V_1=.04,\nu_1=1$ gives **.00152781** expected one-draw physical area. With $V_1=0$ it is exactly zero. No box enlargement occurs.

For a nonempty front, use the usual physical strip EHVI against the fixed other sites and subtract the same-law current isolated payoff. For an incumbent remove self exactly, including the uncovered rectangle. Earnings for overlapped regions and GP spillovers are approximate unless the jobs have disjoint rewards. The product formula requires the independent projected experiment. In [Microgrid](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L104-L195), the three responses share the random day and dispatch. Test their prequential residual dependence. Under dependence the exact local formula integrates the product over one common outcome, $E[(1-f_1^+)_+(1-f_2^+)_+(\pi^+-c)_+/\beta]$. Do not claim that the factorization is a physical law.

### The two empty-front cases

**If $\mathcal I$ is nonempty**, allow every in-box incumbent including those below .75 to compete at all durations with fresh sites. Admission remains a report decision. Screening out a .65 site before it can acquire information would reproduce the earlier defect.

**If $\mathcal I$ is empty**, rank the same prospective physical gains. Allow an outside incumbent only through actual projected entry into the physical box. A deterministic blocker has zero isolated gain. The same rule also applies to uncertain outside contenders when $\mathcal I$ is nonempty. A blanket ban on all outside incumbents is a legitimate comparison arm, but it sacrifices physical entry options.

Use the existing 640 candidates and signed two-frame polish. Replace the padded parent logic in [the optimizer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/optimizer_v5.py#L197-L252) on empty sets with parents ranked by the prospective gains above, keeping objective extremes, global fill and the remote reserves. When physical entry is very rare, rank the leading parents by
$$
\max_{1\le b\le h}\left[\sum_k\log\Phi(t_k)+
\log\Phi\left(\frac{q-\sqrt{1-\rho_b^2}\Phi^{-1}(c)}{\rho_b}\right)\right].
$$
This is a proposal score for simultaneous entry in the independent projection. The zero-resolution limit is the deterministic admission test. It can move several coordinates toward the actual corner. It is never added to utility. Use the limiting deterministic inequalities at zero objective variance. Keep all proposals on the original lattice.

The current code exponentiates logs of factors already computed in floating point. That cannot recover underflow. For $t<0$ compute the positive-part factor as $s\phi(t)[1-\exp(\log(-t)+\log\Phi(t)-\log\phi(t))]$ using `log_ndtr` and `expm1`, with a Mills-series fallback for extreme magnitudes. Evaluate tiny $M$ by a positive one-dimensional integral over the admission tail rather than subtracting nearly equal CDFs. Apply one common log shift to all gains and durations before the capacity DP and undo it in logs of values and prices. Different per-site shifts change the optimum. Only when all attainable gains are zero, choose a fresh point minimizing the existing normalized expected admissibility shortfall with a stable tie rule. At lattice exhaustion allow repeats and stop asking the pool generator for more distinct points than remain.

This removes the structural action prohibition. It cannot guarantee a certificate in eight draws. A no-information experiment with every admissible probability below .75 is a counterexample. Use empirical evaluation to judge sufficiency.

## 4. The flagship allocator and its theorem

### 4.1 Use exactly one adaptive job per review

At a review set $h=\min(8,\text{number of payable calls through the last step before the next audit, lock or terminal boundary})$. Do not cross an interruption. Let $j$ run over all candidate jobs, both openings and repeats. Each job may be chosen at most once, at a total duration $0,\ldots,h$. All payoffs are measured relative to pre-probe utility. Zero means no purchase.

Let $F_{-j}(c)$ denote the optimal frozen integer value from all other jobs with capacity $c$. For ordinary fixed curves use the familiar multiple-choice knapsack recurrence
$$
F_i(c)=\max_{0\le b\le c}\{F_{i-1}(c-b)+G_{ib}\},\quad F_0(c)=0.
$$
Compute forward and backward tables once. With $P_{j-1}$ and $S_{j+1}$ denoting prefix and suffix values, every required deletion curve is
$$
F_{-j}(c)=\max_{0\le k\le c}\{P_{j-1}(k)+S_{j+1}(c-k)\}.
$$
The v5 scalar deletion loss at $h$ is insufficient. Retain capacities $0,\ldots,h$.

Suppose paying one draw at $j$ reveals $Z$, a statistic of the first actual observation. For $b=1,\ldots,h$ put $g_{jb}(Z)=E[L_{jb}\mid Z]-L_{j0}$. This is **total conditional gain** from a job of total duration $b$. In particular $b=1$ means stop with the value already earned. Require $\mathbb E g_{jb}=G_{jb}$. The proposed controller is

$$
\boxed{Q_j(h)=E_Z\max_{1\le b\le h}\{g_{jb}(Z)+F_{-j}(h-b)\}.}
$$

Choose the best first job across **both classes**, retaining the zero-action alternative, and reserve at most $h$ calls. After its first observation, execute the chosen $b^*(Z)-1$ remaining calls without another abandonment. Return the remaining capacity and review afresh. Break equal conditional values toward smaller $b$. At an initial tie, use the greatest static deletion loss and a stable site key. Do not let an $\epsilon$-valued opening preempt a much more consequential verification by class alone.

The exact stop/finish comparison for fixed $b$ is
$$
g_{jb}(Z)-g_{j1}(Z)>
\underbrace{F_{-j}(h-1)-F_{-j}(h-b)}_{\text{value of displaced alternatives after the probe}}.
$$
The cost of the first draw is sunk. The full-budget dual slope times $b-1$ is not the integer displacement in general. It is correct only where the relevant residual value is affine with that slope. For instance an outside job paying one only at cost two has residual values $(0,0,1)$. At residual capacity two the first lost draw costs one and the next costs zero. No constant price captures both.

### 4.2 Theorem 3 extension

**Assumptions.** The portfolio is finite, each duration is integer and bounded, and gains are additive or defined by a frozen separable approximation. Conditional on the probe, the expected gains and feasibility of all outside jobs remain fixed. No other portfolio job is contingent. Only the probe's duration and the choice of outside fixed jobs are contingent. This is exact for that class of plans. Actual HV rectangles can overlap, and a shared GP can change other sites. In such cases state that the planner uses a separable approximation.

**Claim.** In this experiment the optimum over all initial jobs, followed by one duration and outside-portfolio decision, is $Q^*=\max(0,\max_j Q_j)$. It satisfies $Q^*\ge F(h)$. It also weakly dominates first fixing a maximum planned duration $b$ and allowing only the choices $\{1,b\}$ after observation.

**Proof.** Condition on the first job and observation. For fixed $b$ the best remaining portfolio is exactly $F_{-j}(h-b)$. Maximizing over $b$ and integrating gives the expression above. For any nonempty static optimum, choose one of its funded jobs as first and ignore the signal. Its expected value is the static optimum, and the adaptive optimum can only improve on that feasible plan. Restricting the conditional maximization to $\{1,b\}$ can only reduce the value. A zero optimum is covered by no purchase. These comparisons need the tower identity, including an unchanged baseline. Averaging different hidden models' separate maximizers would invalidate the information set.

**What the LP certifies.** Given $j,Z$, subtract $g_{j1}(Z)$ and use capacity $h-1$. Add a continuation row $D_{jk}=g_{j,1+k}(Z)-g_{j1}(Z)$, $k=0,\ldots,h-1$, to the ordinary outside table. The continuation row has a free zero option. Its dual upper value including the first observation is
$$
U_j(Z)=g_{j1}(Z)+\min_{\lambda\ge0}\left\{\lambda(h-1)
+\max_k(D_{jk}-\lambda k)+\sum_{i\ne j}\max_{0\le b\le h-1}(G_{ib}-\lambda b)\right\}.
$$
The branch LP has one shared resource constraint and one simplex per job. At an extreme point at most one job can have split mass, with at most two positive alternatives. Dropping it to the free option gives a feasible integer plan, so the gap is bounded by the largest branch row range $R_j(Z)$. Therefore
$$
0\le \max(0,\max_j E U_j)-Q^*\le\max_j E R_j.
$$
A cheaper certificate computes upper tables for the **outside** LP at each leftover capacity, substitutes them for $F_{-j}$ inside the same maximum, and uses the largest outside row range as the gap bound. Only compute full certificates for shortlisted or audit states. If screening is inexact include the omitted-job error.

**Counterexample to reusing the old dual.** With $h=3$, job A yields one only after three calls and only in the good half of scenarios, identified by its first observation. In the other half it earns zero. Job B earns .4 at two or three calls. Fixed curves are $(0,0,0,.5)$ and $(0,0,.4,.4)$. The static optimum is .5 and its LP optimum $17/30$. Probe A, finish on good news, and use B on bad news. The value is .7, exceeding the static LP upper value while using exactly three calls in both branches. Replacing random duration by its expectation would solve a different problem. The companion script exhausts small tables and verifies the conditional LP bounds.

**Scope of deferral.** For an order-invariant paired experiment with a common feasible action product and common terminal information, $D=V_{ER}-V_0\ge0$, $I=V_{RE}-V_0\ge0$ and $V_{ER}-V_{RE}=D-I$. This identity is unchanged. An adaptive portfolio with different sets of openings and verifications is a different order comparison. Do not equate its best-open minus best-repeat score to $D-I$ without establishing the common action product. On matched experiments, if both estimated order values have error at most $\epsilon$, certify the sign only for a difference exceeding $2\epsilon$ in magnitude. Include approximation, screening and numerical errors in that budget. The empirical ordering of Portfolio versus Stop cannot prove this theorem or the sign.

The controller re-solves after each delivered job. The theorem covers its **one-review plan**. Replenishing the set of alternatives and re-estimating the GP means the complete closed-loop policy does not realize the entire frozen plan. To test the effect of this approximation, execute the recorded residual portfolio unchanged on tiny enumerated problems and compare with closed-loop replanning.

### 4.3 Practical conditional values without an eight-level tree

Under the frozen v5 projection let $s_{kb}^2$ be the variance of the updated objective mean and $r_b=\rho_b^2$ the resolved fraction of a unit-variance latent feasibility margin. Require $0\le r_1\le\cdots\le r_h\le1$. A negative increment beyond floating-point tolerance is a failed forecast diagnostic. For a standard normal first innovation vector $(Z_1,Z_2,Z_g)$ use
$$
m_{k1}=f_k+s_{k1}Z_k,\quad s_{k,b\mid1}=\sqrt{s_{kb}^2-s_{k1}^2},\quad
q_1=\frac{q+\sqrt{r_1}Z_g}{\sqrt{1-r_1}},\quad
\rho_{b\mid1}=\sqrt{\frac{r_b-r_1}{1-r_1}}.
$$
Use the deterministic admission indicator if $r_1=1$. Then
$$
g_{jb}(Z)=\operatorname{EHVI}_{-j}(m_1,s_{b\mid1})\,M(q_1,\rho_{b\mid1})-L_{j0}.
$$
The bivariate-normal option and objective strips integrate **all** remaining observations at once. The construction uses independent posterior-mean innovations with the stated cumulative variances. It captures both bad objective realizations and bad constraint news. For repeats the baseline is removed once only. The scalar tower property is numerically tested in the companion script.

**Signal actually observed.** Under the fixed Gaussian objective experiment use $Z_k=(Y_k-f_k)/\sqrt{V_k+\nu_k}$ in matched reference units. For the constraint set $Z_g=\Phi^{-1}(F_{S,-}(S(Y_3)))$, where a larger $S$ is more favorable. A lean monotone approximation uses $S=-Y_3$ and hence $Z_g=\Phi^{-1}(1-F_{3,-}(Y_3))$ for a continuous predictive CDF. For a modeled atom, randomize uniformly within its probability interval using a separate controller stream. A preferable diagnostic uses the signed change of the actual linearized feasibility margin as $S$ to capture nonmonotone scale news. Use one mapping in both planning and delivery, fixed before observing $Y$. A monotone transform enforces neither a correct GP update nor independence across outputs. Compare the implied $q_1$ with the realized posterior score and test their innovations and cross-correlations on saved prefixes. If the mapping is materially wrong, use the actual local common-outcome update for shortlisted jobs and state that the resulting tree is the working experiment. Never re-fit the tail model or outside prices halfway through an already priced decision.

**Preserve rare fixed-duration value.** Let $W_b=g_{jb}+F_{-j}(h-b)$, $\bar W_b=G_{jb}+F_{-j}(h-b)$ and $b_0=\arg\max_b\bar W_b$. Evaluate
$$
Q_j=\bar W_{b_0}+E[\max_b W_b-W_{b_0}].
$$
Use the analytic static value and positive quadrature only on the nonnegative flexibility increment. A missed tail node then cannot erase the analytic eight-draw baseline. This is a control variate, not a rigorous upper or lower quadrature error bound. Use three positive nodes per coordinate initially, reuse the nine objective-area combinations and three margin calculations, and test convergence with a higher-order reference on fixed states. Near the event kink split the integration or refine the best competitors. Do not replace a nonzero analytic option by a zero quadrature result.

**Screening and complexity.** For the outside values, keeping the top $h+1$ distinct jobs at each duration suffices for every single deletion and capacity up to $h$, by an exchange argument. For a fixed cost, a feasible plan uses at most $h$ jobs, so a discarded job has a no-worse unused replacement after one deletion. This does **not** justify screening the first probes the same way. For conditionally nondecreasing expected gains $g_{jb}(Z)\le g_{jh}(Z)$,
$$
Q_j\le F_{-j}(h-1)+G_{jh}.
$$
The condition holds in the independent martingale projection with frozen, separately convex area and option factors, by sequential Jensen inequalities. More generally replace $G_{jh}$ by an integrable upper envelope, e.g. $\sum_b E[(g_{jb})_+]$ when available. For a conservative always-valid local alternative bound the positive local terminal value by its perfect-information envelope under the specified experiment. Do not apply the monotone bound to arbitrary approximate updates without checking its premise.

Process first probes in descending upper bound. Skip a probe only when its bound is below a **valid lower bound** for the best plan. The analytic static optimum is one such lower bound. A raw quadrature estimate is not. For a time-limited shortlist report the maximum unexamined upper bound minus the certified lower bound, floored at zero. This simple test exposes when truncation matters. A cheap bounded competitor restricts first probes to the funded static jobs, at most eight, and uses the best response over all durations. It still weakly dominates the static plan within the frozen model. It can miss an unfunded high-information probe. This restriction is my recommended **first production implementation**. Log the omission bound, and use full pruning on saved states to test it.

With $M$ predicted designs, $K$ terminal shortlist, $J\le h(h+1)$ retained static jobs before any reserves, $L\le h$ funded probes and $p$ nodes per innovation, compute the static area curves in $O(MhK)$, forward/backward plus all deletion capacities in $O(Jh^2)$, and conditional work in $O(Lh(p^2K+p^3))$. A full three-node tree already has $3^8=6561$ leaves even for the margin alone. The one-probe computation uses at most $8\times8\times27=1728$ scalar branch-duration entries before reuse in a full eight-call review. Cache $F_{-j}$ and the observation model through the first draw. No second 640-candidate prediction pass is needed for the continuation decision.

**P0-01 invariant under recourse.** With known objectives and no updatable feasibility information at an incumbent, every conditional $g_{jb}=0$ including after the probe. Its forced-probe plan can retain $F_{-j}(h-1)$ solely from other jobs. Its *own* value and its flexibility gain are exactly zero. Do not mistake that outside value for positive repeat gain. For diminishing information, the positive-part reward is continuous and dominated by an integrable envelope on a bounded family of Gaussian scales. With finitely many durations, dominated convergence applies through the maximum. Use only the covariance reduction from updated directions. A frozen transverse residual can increase total predictive uncertainty but earns no resolution. Unit tests should distinguish the own-site option from the total plan value and verify the zero-information limit for both the conditional and unconditional curves.

**Numerical scope.** In a finite quadrature experiment, use the same weights in the static and conditional tables to obtain an exact discrete tower identity. In the continuous projection the analytic static control variate has the exact expectation above, but its finite-node estimate of flexibility need not equal the integral. If the absolute evaluation errors of retained probes are bounded by $e$, maximizing estimates loses at most $2e$ on that set. Add the omitted-probe bound separately. Higher-order agreement is a diagnostic unless independently certified. Never promote the quadrature estimate itself to a rigorous dual certificate.

### 4.4 Alternatives and execution accounting

| Mechanism | Meaning of the result | Disposition |
|---|---|---|
| Fixed block plus single dual-price check | Approximate displacement under fractional continuation | Keep as a cheap diagnostic. Nonconcave integer jobs can reverse the decision. |
| Fixed $b$ versus stop with exact outside table | Exact restricted two-action recourse | Good one-switch comparison. |
| First probe then any total duration $1,\ldots,h$ | Exact one-probe recourse for the declared first-job set and frozen alternatives | **Flagship.** It includes the fixed finish option and conditional resizing for essentially the same table cost. |
| Depth-eight independent stopping index | Exact for its own local tree and exogenous outside stream | An experiment for tiny problems. No shared finite-capacity theorem follows. |

Keep a sealed reservation and an executable conditional policy map. Record review ID, site, funded candidates, maximum reserved duration, realized branch, conditional committed duration, released capacity and delivered draws. Enforce $1\le b^*\le h$, actual draws $=b^*$, released $=h-b^*$, and no interrupt crossing. Audit sum of actual costs against $B$ and per-decision identities. The [current runner](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/runner_v5.py#L27-L43) and merge must distinguish reservations, commitments, releases and deliveries. Comparing the original maximum reservation with delivery would treat legal abandonment as an execution error. Equal histograms alone cannot establish equal actions.

## 5. One law, independently scored competitors

### 5.1 The current tail diagnostic cannot control the switch

[State creation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L559-L592), [CDF calculation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L707-L731) and [score accumulation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L851-L866) show that v5 compares a tilt forecast and a de-tilted version of **the same tilt-fitted location and scale**. The diagnostic uses plug-in tilt parameters. When the tail is disabled the two returned forecasts coincide. A naïve off switch can therefore become absorbing. Setting $a=\kappa=0$ while retaining a tilted covariance or tilted location estimate is also insufficient.

| Full, B=500 | Spectral | Homo-Null | Skewed |
|---|---:|---:|---:|
| Existing mean final $D_{\rm tail}$ | +1.186488 | +.040962 | +.042184 |

These are means, not counts of positive differences. The diagnostic shows its strongest apparent support among these rows on a Gaussian problem. Microgrid 800 is +1.55795 and ED 300 is −.07902. The sign of the old statistic cannot establish a distributional decision.

**Proposed switch.** Use two separately conditioned constraint forecasts, Gaussian $N$ and normalized joint tilt $T$. Maintain a common Gaussian pilot for the mean kernel and sparse variance geometry. Give each law its own site factors, coefficients and covariance. Keep Gaussian warm starts free of tilted coefficients. At every update compute the paired difference on the same new observation using estimates available strictly before that observation. Use one common prefix-standardized score grid with half the mass at the event threshold, as in v5,
$$
S(F,y)=\sum_l w_l\,[F(t_l)-{\bf1}_{y\le t_l}]^2,\qquad
D^{T-N}_t=\sum_{s\le t}[S(F^N_{s-},Y_s)-S(F^T_{s-},Y_s)].
$$
Its expected excess over truth is the weighted sum of squared CDF errors at those cuts. It is proper for the tested probabilities and bounded. It is neither an exact likelihood ratio nor a guarantee of post-selection calibration.

1. Keep the variance track separate. Select null or slab at rebuilds using two prequential Gaussian magnitude forecasts on the same data. For the tail contrast compare $N$ and $T$ on the **same** variance track chosen before the observation. A change of track requires replaying its stored scores or continuing the cumulative contrast of the two predictably switched experts. Choose the latter for the lean build.
2. A practical arrangement is two Gaussian constraint states and **one** joint tilted state on the current variance track, rebuilt from all sufficient statistics when that track changes. v5 fits two tilted states. This limits incremental cost. The inactive law must continue to predict and assimilate. Share geometry and numerical linear algebra where exact, never posterior state that has incorporated a different likelihood.
3. At the first post-initial review use Gaussian on a score tie. At subsequent scheduled rebuilds activate tilt iff $D^{T-N}>0$. Use the same selected law for $\pi$, physical variance, $J$, covariance, first-probe distribution, continuation and terminal prediction. Keep it frozen until the job ends. If Gaussian wins, use a genuinely two-coordinate state. If tilt wins, use its actual four-coordinate state and retained shrinkage. No branchwise maximization, feedback from the losing law, retrospective selection or problem-specific activation.
4. Use the sign rule on **new** paired scores as the first implementable test, with v5 prior shrinkage intact. Record switches and one-step paired score paths. Under a Gaussian truth, neither correct sign selection in finite samples nor strict domination of Gauss is guaranteed. If the two honest controllers return identical recommendations in a required strict comparison, record a failure. Do not degrade the ablation or alter the gate. Always-on joint tilt is the primary tail control.

**Forecast consistency.** [The trace event probability](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L995-L999) integrates location at plug-in scale and tilt. [Posterior admission](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L873-L901) integrates scale and log-slope jointly. They answer different questions, and their numerical approximations should use the same state. Conditional on $(h,\kappa)$, let $g$ have normal mean $m_g$ and variance $v_g$ from the conditional joint $(\mu,a)$. Then use
$$
p_{\rm exc}^{\rm pred}=E_{h,\kappa}\Phi(m_g/\sqrt{1+v_g}),\qquad
\pi=E_{h,\kappa}\Phi((z_\alpha-m_g)/\sqrt{v_g}).
$$
Use the deterministic comparison at zero variance. The first is a forecast of the next event. The second is the posterior probability that the violation probability is at most .05. For full-CDF scoring integrate the normalized side density with common positive quadrature, including tilt uncertainty, on observed points only. A gradient of the first formula is not a replacement for the second formula. Compare calibration of the consistent forecast and the v5 plug-in trace separately. The 1.85% predicted versus 6.44% observed figure is a [single 264-observation build diagnostic](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/workflow/03_diagnosis/batch_006_fh_hetkg_v5_route_a_and_b/codex_v5_build_report.md). Its causal attribution to rejected steps is untested.

### 5.2 P1-02 | Coherent joint sites, no partial rollback

[The current online update](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L622-L704) writes covariance before the line search, zeroes a rejected tilt increment and still updates location and cross terms. Its score mixes an unattenuated sign correction for magnitude and an attenuated sign derivative for tilt. The sign-only acceptance test can reject a useful joint direction. A posterior mean can remain unchanged while uncertainty legitimately decreases. The defect is the absence of a single accepted update rule coupling score, curvature and executable observation.

**Recommended minimal replacement.** Use one local Gaussian quadratic approximation to the **conditional** normalized tilt log likelihood of the actual measurement. Keep the nonlinear variational rebuild. With $s=2{\bf1}_{y>\tau}-1$, $z=(\mu-\tau)/\sigma$, $\sigma^2=e^{T(h)}$, $r=e^{\kappa/2}$, $g=z_\alpha+a+r(z-z_\alpha)$ and $m(t)=\phi(t)/\Phi(t)$, use
$$
\ell=\log f_N(y;\mu,\sigma^2)+\log\Phi(sg)-\log\Phi(sz),\quad
u=\nabla\ell=\nabla\log f_N+s\,m(sg)\nabla g-s\,m(sz)\nabla z.
$$
Here $\nabla z=(1/\sigma,-zT'(h)/2,0,0)$ and $\nabla g=r\nabla z+(0,0,1,r(z-z_\alpha)/2)$. Use the conditional Fisher $J=J_{\rm within}+m(g)m(-g)\nabla g\nabla g^\top$. The [existing within-side routine](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L213-L226) implements the moment terms in log-scale coordinates. Transform both the row and column by $T'(h)$. This aligns the full data score with its curvature. A sign outcome has already been used once. Do not independently multiply by another sign likelihood.

**Preserve P0-02 at every marginalization.** A conditional-on-location site and a location-integrated event are different experiments. In a marginalized event calculation retain the v5 identity, with $v=v_\mu/\sigma^2$ and $D=1+r^2v$,
$$
t=g/\sqrt D,\qquad \partial_a t=D^{-1/2},\qquad
\partial_\kappa t=\tfrac12 r(z-z_\alpha)/\sqrt D-\tfrac12 gr^2v/D^{3/2}.
$$
At the v4 witness $z=z_\alpha,a=0,r=1.7,v=.5625$ the probability is .15502792 and the log-slope derivative .31424515. The proposal deliberately changes v5's hybrid **online site** to the conditional full-observation site. It retains correct attenuation in predictive and marginal event computations. For a strict implementation comparator that retains an integrated sign in the online site, use one declared working density $f_N(y;\mu,\sigma^2)\Phi(st)/\Phi(sz)$ at fixed pre-draw $v_\mu$. Replace $g$ by $t$ in the entire score, the side weights and Fisher, including derivatives of $D$ through scale. This is a local working model, not the original conditional likelihood. Never combine its sign gradient with the other model's magnitude gradient.

Let $P$ be the coefficient covariance including learned local residuals, $A$ the local map and $\gamma\in[0,1]$ a **predictable** site power. Use one coherent transition
$$
P_\gamma=(P^{-1}+\gamma A^\top J A)^{-1},\qquad
\Delta_\gamma=P_\gamma A^\top(\gamma u).
$$
Use the v5 low-rank elimination with $\gamma J,\gamma u$, including the conditional location innovation and the site slope. Test against a dense reference. The step is the maximizer of the local quadratic
$$
(\gamma u)^\top A\Delta-\tfrac12\Delta^\top(P^{-1}+\gamma A^\top J A)\Delta
$$
and increases it by $\Delta_\gamma^\top P_\gamma^{-1}\Delta_\gamma/2$. No sign-only backtracking is necessary. It need not ascend the exact nonlinear likelihood on every draw. At rebuild use the actual nonlinear objective and stationarity check.

Default $\gamma=1$. If conditioning requires reduced power, determine it **before** observing the outcome, for instance by factoring the small innovation matrix in advance, and price the same powered site. Compute trial parameters, covariance, natural site factors, cross derivatives, regression slopes and FITC residual updates in scratch. Commit them together after finite and positive-definiteness checks. On unrecoverable numerical failure leave the whole site untouched, retain the observation in sufficient statistics and rebuild before the next action. Log an inference exception. Do not call this a matched regular transition. A fail-closed scientific audit must inspect any such exceptions. If an outcome-dependent backtracking scheme is retained, every candidate branch must reproduce its accepted $\gamma(Y)$ in the acquisition and rollback $\gamma=0$ atomically. Using the old fixed-$J$ forecast after that change would revive P0-01.

The frozen projection for $b$ observations uses $P_b=(P^{-1}+b\gamma A^\top J A)^{-1}$. Its one-step conditional covariance must agree with actual delivered covariance. Nonlinear higher-step movement is a planning approximation. Compare predicted variance of the posterior change and empirical change on common-outcome replays. A covariance identity alone does not prove posterior calibration.

### 5.3 P1-01 | Infeasible Cut moment

[Cut resolution](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L904-L961) uses common outcome nodes but can invert an impossible moment. For nodes $(w_l,p_l)$ compute $\bar p=\sum_lw_lp_l$, $v=\sum_lw_l(p_l-\bar p)^2$, target $\pi$, and drift $\bar p-\pi$. The bound $v\le\bar p(1-\bar p)$ does not imply $v\le\pi(1-\pi)$. The reported witness has .08992429 versus .08332429, with raw expectation .82480980 and target .90825937.

Keep Cut as a diagnostic outside Full. For the actual modular filter, use the **direct** common-outcome utility $\sum_lw_l L(Y_l)-L_0$ when the drift or range check fails. Do not silently set $\rho^2$ to one, clip a negative movement payoff to a positive gain, or use a one-step matched scalar repeatedly as if it were exact. For longer blocks either integrate the specified common-outcome continuation on those rows or label and test a separate projected Cut approximation.

For a coherent scalar projection define
$$
p_l^\circ=\operatorname{logistic}(\operatorname{logit}p_l+\lambda),\qquad \sum_lw_lp_l^\circ=\pi.
$$
This is the unique minimum of $\sum_l w_l\,{\rm KL}(\operatorname{Bern}(p_l^\circ)\Vert\operatorname{Bern}(p_l))$ under the mean constraint for interior nodes. The derivative of the mean in $\lambda$ is strictly positive. The corrected variance necessarily lies in $[0,\pi(1-\pi)]$. Invert $\Phi_2(q,q;c)-\pi^2=v^\circ$ on $[0,1]$ with analytic endpoints and check the residual. Set $c=0$ for a constant corrected signal. At $\pi=0,1$ there is no uncertain admission margin. Structural deterministic nodes must be handled directly if the constraint is infeasible. Report raw and projected options, drift and row counts. This projection changes the experiment and cannot be described as an exact Cut posterior.

### 5.4 P1-03 | Convergence attaches to the actual feature map

[ARD fitting](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L137-L199) freezes pivot IDs inside the objective. [The final factorization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L756-L800) chooses pivots again. The two paths also use different jitter conventions. A small gradient at the first map need not transfer. Return the chosen pivot IDs, reuse them in the final factor that epoch, and use the same jitter and diagonal remainder convention. If repivoting is necessary, re-evaluate the objective and KKT residual on the new map.

For each isotropic, ARD, trend pilot, final slab and conditional tilt phase record response, iteration count, reason, objective and scaled projected residual
$$
r_\infty=\|x-\Pi_{[l,u]}(x-\nabla f(x))\|_\infty
$$
in its declared standardized optimizer coordinates. For unbounded components this is the absolute gradient. A positive derivative at the nonnegative amplitude's zero boundary can be optimal. The raw maximum absolute Jacobian alone is inappropriate.

Use v5's first budget. Continue only when the projected residual is above the frozen tolerance and stationarity has not been established. As a first rule use $10^{-3}$ for the scaled L-BFGS-B problems, the existing .01 joint criterion and one warm restart with up to the original phase budget, tighter relative tolerance and unchanged data, pivots and objective. The short length-search trials are scouting evaluations, not final fits. On a persistent failure, restore the last qualified geometry and reconstruct the factor on **all current data**, or use a qualified simpler nested fit. Log degraded status. Never count a failed phase as converged. A cold failure without a valid nested state is a failed run. Test objective gains, predictive changes and time on identical saved histories before accepting the policy.

The prior audit's 40 ED nonconvergences include 15 ARD, 17 pilot, five final slab limits and three abnormal terminations. Most reported link proximity counts were deterministic staffing cost. The final staffing-cost continuation improvement of 7.437 is material. An across-the-board increase to all iteration limits would spend time on many already adequate fits. Report lower/upper saturation and proximity separately by response, including values beyond the raw bounds.

## 6. Spectral estimation | matched histories change the diagnosis

### 6.1 A controlled local test

I ran Full on all five development seeds at B=500, kept each action history fixed and independently refitted the constraint on the identical sequence, sufficient statistics and rebuild times. The three shadow trajectories used the DCT frame with joint tilt, Cut and Gaussian, respectively. Shadows never chose actions. Only after fitting did I use the frozen synthetic 1,000-point diagnostic from [the evaluator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v3/runner_v3.py#L118-L127). There was no operational OOS evaluation. The truth is absent from the training, scoring and action functions. A second local execution reproduced the same histories' reported diagnostics and added a post-selection check.

| Seed | Local Full | DCT joint | DCT Cut | DCT Gaussian | DCT Gaussian with weaker post-selection penalty |
|---|---:|---:|---:|---:|---:|
| 100 | .28369 | .28369 | .29788 | .28424 | .25857 |
| 101 | .69290 | .69290 | .71783 | .69483 | .79736 |
| 102 | 1.65010 | .45859 | .46388 | .46314 | .43748 |
| 103 | .29330 | .29330 | .29484 | .28959 | .25862 |
| 104 | .24019 | .24019 | .25090 | .24099 | .22992 |
| **Mean physical RMSE** | **.63204** | **.39373** | **.40507** | **.39456** | **.39639** |

These are **new local v5 diagnostics**, not the official .79440 and .32574 runs. The local seed-102 box lock reproduces the direction but the RMSE differs from the reported 2.166. On these fixed histories DCT helps materially. Changing the coupling after fixing the data has little average effect. The local Cut result does not reproduce Cut's advantage under its own sampling decisions. This is evidence against explaining the whole gap by joint fitting. It leaves acquisition, basis, numerical trajectory and interaction effects open. Compare both Full→Cut and Cut→Full common-history transfers on the HPC environment.

The Gaussian DCT shadows recovered the same three generating directions on all five local trajectories. This is a post-hoc diagnosis only. No mode index may enter the solver. On the local observations, the mean base-log-variance RMSE for DCT joint was .39161 and the physical value .39373. The physical correction was small on average. The last column keeps the selected support, geometry, amplitude and residual map fixed, replacing the final sparse trend penalty by a weak $N(0,2^2)$ prior on selected standardized coefficients. It helps four seeds but worsens seed 101 enough to raise the mean. **Reject blanket removal of the second penalty.** The attached script supplies this check. It is a terminal Gaussian magnitude refit, not a change to the optimization path.

### 6.2 Clean basis lock

[The scheduler](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/optimizer_v5.py#L282-L302) and [prequential updates](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/optimizer_v5.py#L400-L417) give ordinary Spectral $m_0=36,t_0=42,t_L=72$, hence 30 paired scores. Operational cases have $30,36,64$, hence 28. Skewed and Null have 32. Pre-lock actions currently use the box model. Repeated measurements of the same few sites do not directly test extrapolation to a new profile.

For v6, compare geometry with a **tail-neutral, leave-new-site-out predictive contest**. Both geometry banks see exactly the same observations and use their own Gaussian magnitude fits. Freeze the common standardization and score grid on the initial prefix. At each *first visit* score before assimilation. Count repeated visits for learning, never as new geometry test points. Let $C_k$ be the ordinary bounded distributional score on the shared grid without the threshold atom for this geometry comparison only. Use
$$
D_{\rm basis}=\sum_{t_0<t\le L}{\bf1}\{x_t\ {\rm new}\}
\frac13\sum_{k=1}^3[C_k(F^{\rm box}_{k,t-},Y_{kt})-C_k(F^{\rm DCT}_{k,t-},Y_{kt})].
$$
Choose DCT iff $D_{\rm basis}>0$. Use one fixed lock $L=\min(\lfloor B/3\rfloor,t_0+2m_0)$ for the ordinary arms, preserving audit and interruption accounting. This yields up to 72 observations at Spectral 500 and 58 at 300. Log the number of genuinely new sites. Hold the pre-lock controller common and keep the FixedStage prefix comparison honest if the lock falls within its initialization. Use the same rule throughout the suite where basis selection is enabled. No truth-based fixed spectral default or retrospective best lock. The first comparison arm changes the score at the old lock, and the next changes the lock time, so their effects are identifiable. If added prefix cost is high, preserve the shared pilot and eliminate duplicate joint fits in the shadow frame.

**Why the frame still matters.** With a full linear trend, orthogonal rotation does not enlarge the span. The sparsity penalty, variable selection, scaling and ARD metric break rotational invariance. The [variance map](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L279-L295) currently regresses 24 residual columns against 31 trend columns on the initial 36 Spectral sites. At full column rank at most five independent residual directions remain on that projection sample. Off-prefix extrapolation can then be unstable. Check singular values, fitted residual energy and feature norms before adding complexity. When this problem is material, compute the same projection on a prespecified response-free uniform lattice design measure, e.g. the first power of two at least $4(d+1)$ Sobol points, rounded and deduplicated with rank checked. Keep the measure fixed through the run and the same across arms. It must be independent of evaluator probes. This is a change of projection geometry, not 128 additional simulations.

### 6.3 A principled improvement when the active variables are right

The [published variance fit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py#L324-L417) already contains REML, active trend selection and a low-rank residual. Preserve those. The statistic `tau_eta3` is the amplitude of the active residual. A zero amplitude alone cannot identify a constant variance if selected linear coefficients remain. Log branch, support size, trend spread and incremental residual energy. Hom disables heteroscedasticity across all responses, so its six losses do not identify which response caused the improvement.

To measure whether adaptive sampling leaves the trend weakly determined, partition the scale precision $J$ into active slopes $b$ and nuisance parameters $n$. Track
$$
I_b=J_{bb}-J_{bn}J_{nn}^{-1}J_{nb},\qquad
R_b=\operatorname{tr}(M_b I_b^{-1}),\quad
M_b=E_{\rm uniform}[\nabla_b\eta(x)\nabla_b\eta(x)^\top].
$$
Compute $M_b$ on the same response-free geometry measure. For a small active set this is inexpensive. A poorly conditioned $I_b$ with large $R_b$ identifies weakly informed extrapolation. It is model-based uncertainty, not an empirical RMSE guarantee. Compare this diagnostic with post-run error across histories without feeding error back.

**Single competing design hypothesis if the locked fits still miss .33.** Reuse the six paid anchor duplicates. Instead of six fixed farthest-point duplicates, choose a six-site subset by sequential integrated variance reduction for the full standardized linear trend, before seeing any replicate outcomes. Use the same initial sites and total budget. For a two-draw Gaussian difference $D=(Y_2-Y_1)/\sqrt2$ the log-variance information is exactly $1/2$ at fixed scale since $\partial_\eta\log f_D=(D^2 e^{-\eta}-1)/2$. Let $x$ include the intercept and standardized coordinates. Start with a common ridge covariance $C=I$ in those units. One additional paired contrast gives
$$
C'=C-\frac{Cxx^\top C}{2+x^\top Cx},\qquad
\Delta(x)=\frac{x^\top C M C x}{2+x^\top Cx}.
$$
Greedily maximize the sum of $\Delta$ over the two frames for six distinct existing sites, updating each frame's covariance. $M$ is the target second moment on the fixed lattice measure. These are genuine initial replication calls. The formula is exact for the stated local Gaussian contrast model and a design surrogate elsewhere. For non-Gaussian outcomes use the criterion only to design the common initial prefix. No additional term is paid in HV, and the scheduled full-support audits stay untouched. This is a geometry experiment, not a claim of six-step global optimality. Test it separately. It is preferable to guessing a problem-specific replication quota or forcing a known set of spectral coordinates.

The first v6 submission candidate uses unchanged anchors until the matched-data information diagnostic justifies this substitution. No existing result proves a route to $\le.33$ at 500 and $\le.35$ at 300 simultaneously. The necessary evidence is lower error on independently replayed histories **and** on the chosen controller's new closed-loop designs.

## 7. Keeping the other three theorems exact

**T1.** With $E_i$ the count of exceedances, the frozen normalized observation law contributes
$$
-\tfrac12[n_i\log(2\pi)+n_i\eta_i+
e^{-\eta_i}\{\mathrm{SSE}_i+n_i(\bar y_i-\mu_i)^2\}]
+E_i\log\frac{\Phi(g_i)}{\Phi(z_i)}
+(n_i-E_i)\log\frac{\Phi(-g_i)}{\Phi(-z_i)}.
$$
The factorization proves compression for each law independently, including its Gaussian null. It does not reconstruct a prequential selection path. Save score accumulators, law changes and action order. The separate fixed-feature confidence predictor must freeze its map on a prefix and start after the lock, even if the optimizer later repivots. With $\varphi_t$ predictable, $V_t=\lambda I+\sum\varphi_t\varphi_t^\top$, a norm bound $S$, $\gamma_t=\frac12\log\det(V_t/\lambda)$, representation error $b$, and conditionally $R$-sub-Gaussian errors, use the self-normalized band
$$
|\hat f_t(x)-f(x)|\le |b(x)|+\|\varphi(x)\|_{V_t^{-1}}
[\sqrt\lambda S+R\sqrt{2(\gamma_t+\log(1/\delta))}+\|b_{1:t}\|_2].
$$
The noise bound $R=1/2$ applies to the centered exceedance indicator. The locked band is separate from nonlinear site updates or unbounded squared residuals.

**T2.** At a covered point, expected utility density is one minus the probability all covering designs fail, minus $(1-\beta)/\beta$ times the singleton failure probability when there is a unique cover. For multiple covers any two-design joint failure upper bound gives a lower utility bound. Zero gives an upper utility bound. For the last two covering sites, $\min(1-\pi_i,1-\pi_j)$ is a valid Fréchet upper bound at the specified marginals. The strip recurrence is $O(K^3)$ on the eligible antichain shortlist. It gives $U^*-L^*$ for the **lower-maximizing path** under the chosen valid bounds. The isolated scalar $M$ formula is exact under its Gaussian signal experiment.

A [specific reporting detail](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/allocation_v5.py#L54-L100) matters. v5 maximizes three paths separately but backtracks only the copula path. The best Fréchet lower value is not necessarily the lower value of that returned path. For a robust certificate either report the Fréchet-maximizing path or charge $U^*-L_{\rm Fr}(\widehat S)$ by evaluating the **actual** returned path. Preserve the existing return for the first v6 test and change the certificate calculation. The delta-method copula is an approximation. The eligibility filter, finite shortlist, plug-in objectives and possible overlap errors of the acquisition do not inherit a full-class coverage theorem.

**T4.** Keep the scheduled independent, full-support square-offset audits, paid even when the policy would prefer a probe. Retain [the empirical safeguard](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/optimizer_v5.py#L79-L96) and growing $K_B=\max(48,\lceil\sqrt B\rceil)$. At 800 the minimum radius is about .274, well above .05. The favorable feasibility override cannot resolve this pilot's starvation. Under stationary per-site sampling, finite first moments, strict feasibility separation, an in-reference target and objective separation, the audit subsequence visits all finite-lattice sites infinitely often. Uniform empirical convergence on that finite set plus the shrinking projection and eventual inclusion of all eligible designs yields almost-sure true front recovery, up to ties. Handle pool exhaustion explicitly. The nonreplicating ablation is outside this proof.

As in the [roadmap](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/workflow/ROADMAP.md), the finite-budget bound is
$$
H^*-H(S\cap F)\le R_{\rm miss}+R_{\rm cert}
+2(L_1+L_2)e+R_{\rm util}+R_{\rm solve}+R_{\rm bad}.
$$
These terms respectively cover lost candidates, lost eligible reports, two coordinate substitutions of error $e$, the HV cost of risk utility, the HV cost of approximate solution and failed admitted area. Use the valid path-specific certificate and a separate utility-to-HV discrepancy when bounding solution loss. Charge a rectangle for fallback if necessary. Microgrid explicitly separates training and OOS days. Convergence for the training distribution does not establish transport to a different day distribution or perfect classification with a fixed OOS sample.

## 8. Implementation, timing and falsification

### Lean change list

| Component | Implement for Full | Deliberately exclude |
|---|---|---|
| Allocation | Same dense grid and physical gain for all sites. Symmetric first probe among static funded jobs. One conditional resize with outside capacity tables. | Dual-only priority, deep stopping tree, mandatory new action on empty fronts |
| Scheduler | Frozen price table and predictive law until committed duration is delivered. Separate paid audit stream. | A second global candidate refresh after the probe |
| Surrogate | One selected law, Gaussian shadow, full conditional quadratic site and same forecast covariance. Keep sparse trend and rank-24 residual. | Current shared-state tail switch, automatic Cut deployment or a benchmark router |
| Search | Existing 640 plus signed polish. Physical entry parents, treatment of exhaustion. | Padding as reward, evaluator information, new search modules |
| Reporting | Physical two-cover return, valid returned-path certificate, empirical guard, fallback accounting | Reintroduction of Risk01 or relaxed gate thresholds |

### Runtime

I interpret the requested **under 100 s** as the same pooled B=800 mean used for G4. If required per problem, v5 ED alone already averages 113.92 s. Even Stop averages 104.13 s on ED. Neither interpretation is established for v6.

| Pooled B=800 component | v5 Full measured, seconds | v6 budget, seconds |
|---|---:|---:|
| Rebuild | 25.78 | 32 |
| Online updates | 5.94 | 8 |
| Candidate and existing-site prediction | 36.35 | 39 |
| Allocation | 8.19 | 16 |
| Simulation, terminal and other | .91 | 3 |
| **Total** | **77.17** | **98** |

Headroom to 100 is 22.83 s. With 741 discretionary draws this is about 30.8 ms per draw in a worst-case all-singleton schedule, across all extra work. The allocation increment alone corresponds to about 10.5 ms per such review. Measure cold and warm workers using the same one-thread convention and exclude only what the frozen timer excludes. Full prediction for eight durations on previously empty states, more reviews following abandonment, shadow fits and optimizer continuation all cost time. Offset them by factor reuse, keeping only one tilted state and analytic conditional areas, rather than counting on fewer calls. Prune repeated LP work by evaluating outside bounds on archived states and calculating the on-policy integer continuation exactly. The current explicit static dual breakpoint evaluation is potentially quadratic in retained jobs. For a production bound use sorted marginal slopes of each job's upper concave hull, collected into one fractional fill, $O(Jh\log(Jh))$. Integer DP still determines actions.

### Ordered development tests

1. **Qualification.** Run the deterministic checks. Extend the current tests to compare actual delivered state covariances with predicted ones for accepted ordinary, borderline, high-leverage and near-plateau outcomes, with full cross terms and FITC residuals. Verify the attenuated derivative at non-unit slope, zero and vanishing information for repeats, PSD covariance, the analytic tower, conditional DP against enumeration, branchwise LP gaps, and branch commitment accounting. A numerical rejection cannot silently mutate any factors. Pin runtime versions and match a sample of HPC trajectories through first divergence.
2. **Mechanism isolation.** On archived histories use the exact same states, parents, proposals and forecasts for each contrast. Count in-box versus no-box empty states, time to first eligibility with $B+1$ for never, fraction of calls after losing eligibility, probability of retaining an eligible design, conditional utility, violation rate and failed design fraction separately. Recompute raw and calibrated tail scores on the same first-observation histories. Save active law and scale, signed intercept and slope, projected residual, predicted versus realized local movement, and unexamined probe bound. Use replay to reject bad approximations, not to certify unobserved policy outcomes.
3. **One clean allocation challenge.** Apply the P1 repairs and physical empty-state rule to both arms. The primary control is symmetric fixed commitment without recourse, with the same $h=8$, proposal pool and deletion-loss tie-break. Full varies only the first-job recourse. For an attribution check compare $h=3$ with $h=8$ on the same controller, and one-law switching against always-on joint tilt on the same acquisition. Measure conditional abandonment frequency by type and subsequent marginal evidence. The historical Stop and Cut remain archived external hypotheses. Do not choose one by benchmark.
4. **Spectral test.** Replay locked scores across independent histories. Test old versus new basis rule, then input-only projection geometry if needed. The six-anchor substitution is a separate prespecified test of weak design information. Reject a variance fix that only improves a selected seed or the base latent variance. Report the actual physical quantity from [the runner](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/runner_v5.py#L114-L128). Preserve the null and Skewed benchmarks when considering any change.
5. **Closed loop.** Run the chosen frozen policy and honest same-build ablations on the registered 17 cells and seeds 100–104, keeping the full paired gate definitions and frozen comparators. Require all 22 comparisons, strictly more than .92 and stronger than SAASBO, parent and Hom on each RZDT2 budget, zero joint inversions in 73 comparisons, strict 8/8 HV and CVR wins versus Gauss, and null gap below .01 with CVR at most .01 at both budgets. A zero–zero CVR tie is not a strict win. Require the additional six operational Hom wins in HV and utility, Spectral physical mean RMSE at most .35 at 300 and the user's tighter .33 at 500, and the pooled time below 100 s alongside unchanged G4. Report RZDT2 .95 and .99 separately, including actual two-island counts. Monitor Skewed 500 against .982385 HV, zero CVR and .580942 utility. Report losses even when a gate passes. Preserve the original benchmark definitions, including OOS strictness and certified-only fallback reporting.
6. **Release.** If any gate fails, hold. If they all pass, freeze the exact source, methods, model choices, dependency manifest, branch logs and analyzer, repeat the independent implementation and theory reviews and obtain separate release authorization before using 300–319. No assessment on five development seeds establishes a confirmation result.

### Reproducibility package

Run the accompanying scripts against the pinned repository with Python, NumPy, SciPy and threadpoolctl. The following commands only concern existing development cases.

```bash
python -B FH_HetKG_v6_Checks.py /path/to/repo
python -B FH_HetKG_v6_Checks.py /path/to/repo --replay ED 103
for seed in 101 103 104
do
    python -B FH_HetKG_v6_Checks.py /path/to/repo --replay MG "$seed"
done
for seed in 100 101 102 103 104
do
    python -B FH_HetKG_v6_Spectral_Replay.py /path/to/repo "$seed"
done
```

The default checks use no simulator. The replay modes execute unmodified v5 decision code with local read-only instrumentation. The Spectral script uses evaluator-only truth after fitting and a separate regularization diagnostic. The accompanying JSON contains the new local outputs, with certified results kept separate. The scripts provide mathematical checks and diagnostics, not a drop-in production implementation of v6.

## Dual-Model Convergence Declaration

```yaml
P0_count: 0
P0_scope: "No recurrence of the two prior v4 defects in the reviewed v5 contracts. No v6 code certification."
P1_count: 7
P1:
  - "P1-01 Cut belief movement can exceed the attainable variance."
  - "P1-02 Rejected partial tilt updates retain covariance contraction."
  - "P1-03 Some fits stop materially short of stationarity and repivoting changes the objective."
  - "P1-04 Empty-front search, execution priority and incumbent verification need symmetric recourse."
  - "P1-05 Independent law selection, basis identification and design information remain unqualified."
  - "P1-06 The robust returned-path certificate must be distinguished from an independently optimized lower path."
  - "P1-07 Local and HPC trajectories differ. The simultaneous performance and speed targets remain unverified."
P2_count: 2
P2:
  - "P2-01 Separate reservation, conditional commitment, actual draws, entry, exit and censoring."
  - "P2-02 Separate link proximity, true saturation, selected trend and residual amplitude."
new_direction_proposed: true
disagreement_status: "Partial agreement. Starvation is real. A horizon-only explanation and a direct Cut or switch cure are unsupported."
goal_achieved: false
verdict: HOLD_CONFIRMATION_PROCEED_V6_DEV_ONLY
blind_split: KEEP_300_319_SEALED
```

