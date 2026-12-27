# FH-HetKG v4 | Tier-W Stage-2B review and v5 decision

**Decision — HOLD confirmation. Advance one v5 candidate to development, with one controlled challenger.** Retain the physical two-cover terminal rule, low-rank conditioning, scheduled full-support draws and the finite-horizon order question. Replace the decision experiment that values an observation, the capacity market and the scale trend. Remove Risk01 from the online method. Retain ordinal as a diagnostic only.

I revise my earlier whole-block recommendation. The last-block recurrence solves its stated frozen resource problem. I failed to require consistency between the opportunities included in that problem and what would actually be executed when the pool refreshed. That omission matters as much as block normalization. A per-draw score alone cannot repair the observation model.

## 1. Scope and evidence

I used the [pinned commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/5a19d11f327197bbc83c4220b6b244f400639717), branch `codex/shetmoo-stage3-20261124`, and compared the six v4 Python files to the [HPC manifest](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/SOURCE_MANIFEST_SHA256.json). Recomputing the name-and-bytes digest gives `4952013fe14a3a3b7f147f8199fd8ff15dbfd28eced9800fcdfa59dff64a76ff`. The changes since `4b15295` are documentation and pilot results. All three attachments agree byte for byte with the pinned versions. The earlier independent 51/51 test result is inherited evidence.

I checked the [panel](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/manifests/dev_panel_705.json), [merge certificate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/hpc_summary/MERGE_CERT_v4_dev.json), [summary](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/hpc_summary/v4_dev_summary.csv), [paired contrasts](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/hpc_summary/v4_dev_vs_fh_hetkg.csv), [gate code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/analyze_v4_dev_on_hpc.py#L165-L232), [dossier](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/05_plan_fidelity_and_integrity_audit.md) and [roadmap](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/workflow/ROADMAP.md). The companion `FH_HetKG_v4_TierW_Checks.py` checks the source, independently recomputes the aggregate results, and calls the pinned allocation and update functions. It runs from an ordinary checkout with NumPy and SciPy via `python -B FH_HetKG_v4_TierW_Checks.py /path/to/repo`. No optimizer runs or blind seeds were used. No repository edits were made.

The public aggregates have 243 populated method-cells, 226 paired comparisons, five observations per cell and 15 methods across 17 problem-budget cells. This is an incomplete factorial. The certificate covers 705 new records with 45 receipts and 510 frozen comparators with 56 receipts. The new panel has 141 unique items per development seed. I did not independently re-merge the original private JSONL shards or recover an ordered action trace. Individual seed anecdotes below use the dossier. Probe values are deterministic consequences of code, not occurrence frequencies in those runs.

| Gate | Independent reading | Decision |
|---|---|---|
| G1 | 8 clear passes, 13 failures, 1 review out of 22. On ED 800 versus FixedStage, HV is lower by 0.0023634. The analyzer labels it REVIEW. A literal nonnegative HV difference is unmet. | FAIL |
| G2 | Full 90.7981%, 99.0377%, 99.0107%. Strongest required rival Hom 94.7694%, 95.9578%, 96.5897%. | FAIL at 300 |
| G3 | 25/73 joint HV and utility inversions. Gauss 8, Hom 7, FixedStage 5, Unrep 3, NoBasis 2. Myopic is outside this count. Strict wins over Gauss 4/8. Null absolute gaps 1.2477% and 0.04745%, CVR 0% and 1%. | FAIL |
| G4 | 113.87448 s versus 713.9749 s, 6.26984×. Timings include reused comparator measurements. | PASS |
| G5 | Complete receipts and dev-only panel supported. Certificate lists G1–G4. The roadmap also requires theory alignment and Tier-2 sign-off before release. | Integrity PASS as reported. No release sign-off |

**An actual feasibility obstruction for the gate itself.** Skewed 300 has Full CVR = Gauss CVR = 0. A nonnegative rate cannot strictly improve on zero. The frozen v4 Gauss comparator thus makes 8/8 mathematically impossible. Use the genuine same-build v5 Gauss ablation under the unchanged rule. If it also returns zero in any required cell, that comparison fails. Record the tie, keep the comparator strong and keep confirmation closed. This issue constrains any forecast of passing all five gates.

## 2. What the optimizer actually buys

### 2.1 Screening, allocation and execution

[Opening construction](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py#L139-L170), [block valuation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/block_allocation.py#L122-L189), [capacity DP](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/block_allocation.py#L191-L269) and [execution](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py#L307-L361) define three different decision problems. Write $V$ for epistemic variance, $\nu$ for a single-draw variance and $q=\Phi^{-1}(\pi)$ for the posterior feasibility score. With a Gaussian projected margin, information $J$ and gradient $d$, the code uses

$$
s_k(b)=\frac{V_k}{\sqrt{V_k+\nu_k/b}},\qquad
\rho_b^2=1-\frac{d^\top(I+bVJ)^{-1}Vd}{d^\top Vd}.
$$

The first expression is the standard deviation of the *future posterior mean*, under the fixed Gaussian experiment. For $bV_k\gg\nu_k$ it is nearly $\sqrt{V_k}$. High noise still matters if that inequality fails. Neither simulation nor a 700-replicate budget debit occurs during screening.

The screen uses only $b=H$ for 640 proposals and the signed polish around the best four. At most 48 openings reach the DP, including objective extremes and two remote reserves. The replication shortlist is capped at 24. For two fixed rectangles of areas 1 and 0.7, $\pi=.75$ and $\rho_b^2=b/(b+c)$ with $c=50,1$, the pinned screen returns

| Block | Noisier, larger | Easier, smaller | Winner |
|---|---:|---:|---|
| 1 | .07122 | .27536 | smaller |
| 8 | .19242 | .42262 | smaller |
| 700 | .63901 | .51423 | larger |

This is a true rank reversal before allocation. The final DP cannot restore a discarded contender.

Let $F(h)$ be the best at-most-$h$ sum of existing-site gains, one block per site on $\{0,1,2,4,\ldots,H\}$ with powers truncated at $H$. The solved value is

$$
\max\left(F(H),\max_{x,b}\{E_x(b)+F(H-b)\}\right).
$$

Thus $C_H(b)=F(H)-F(H-b)$ is the correct **integer displacement cost for one opening against incumbents only**. If $F$ is flat above $h_0$, every $b\le H-h_0$ is free. An increasing $E$ then selects its largest free block. Refreshing an entire opening market after paying for only one observation makes that continuation implausible. The variable `_price` is for reporting risk and is zero in Full. It is unrelated to this scarcity price. The logged plan value even has different units of comparison across branches, net gain above $F$ for openings and total $F$ for repeats.

There is an opposite bias. At $H=127$, one incumbent with the first curve above and a constant opening value .02 produces $C_H(1)=.0782801$ on the actual grid. Removing one call forces the incumbent from 127 to 64. On the dense grid the cost is .00084256. The pinned solver chooses repeat 127 versus open 1. The exactness of the integer DP is fully consistent with this discontinuity. A rate-only fix also risks throwing away increasing-return certification blocks. Price *whole executable jobs* against all credible alternatives.

### 2.2 A P0 error independent of the horizon

[Component mixing](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/block_allocation.py#L173-L183) and [current subtraction](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/block_allocation.py#L241-L260) evaluate two different information sets. For an isolated area $\Delta$ let

$$
v(p)=\Delta[p-(1-\beta)]_+/\beta,\qquad \beta=.25.
$$

At zero resolution, the repeat value becomes $\sum_m w_m v(\pi_m)-v(\sum_m w_m\pi_m)\ge0$. It prices free revelation of the latent tail model. With $\Delta=1$, weights $1/2$ and $\pi_0=.60,\pi_1=.90$, the actual `whole_block_plan` returns **replicate, value .30** even when $J=0$ and the objectives are known. If the outcome is uninformative about the model too, the attainable value is zero. Zero within-model Fisher information alone would not preclude learning the model. A continuous counterexample removes that objection. Set $\sigma=1$, location SD $\epsilon$, $z=z_\alpha-\epsilon\Phi^{-1}(.55)$, and unit-slope tilt $g=z-\epsilon[\Phi^{-1}(.95)-\Phi^{-1}(.55)]$. The predictive sign masses differ by $O(\epsilon)$ and conditional side densities agree at given location. For fixed $b$ the information tends to zero, while the pinned score at $\epsilon=10^{-6},J=1$ stays .40.

The attainable isolated-cell calculation uses **one** observed outcome $Y$, posterior model weights $w_m(Y)\propto w_m f_m(Y)$, $\pi_Y=\sum_m w_m(Y)\pi_m(Y)$, and $\mathbb E_Y[v(\pi_Y)]-v(\pi)$. With moving objectives evaluate the area and decision on that same outcome. Integrating an optimized value within each hidden model is an upper information experiment. This can inflate both opening and repeat values, especially near admission. It warrants P0 even without knowing how often it changed a pilot action.

### 2.3 Information that the online filter cannot deliver

[Scale projection](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L364-L384), [online response update](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L429-L444), [constraint update](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L869-L906) and [rebuild schedule](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py#L249-L287) reveal a second discrepancy. The action model credits immediate scale learning. Between rebuilds the continuous filter updates location and tilt. The within-branch scale field and its conditional covariance do not take the corresponding observation update. Switching active models is a separate effect. Transverse residual uncertainty is also included even when no online state learns it.

Take $V=\operatorname{diag}(0,.5)$, $J=\operatorname{diag}(1,.5)$, $d=(1,.7)$, $\pi=.75$, $\Delta=1$. The actual resolution is .447214 and credited one-draw value .234139 entirely from scale. With branch, tilt and location fixed and no rebuild, that channel has zero delivered movement. This is a local test of the projection, not a claim that later rebuilds have zero value. Mandatory rebuilds occur at the lock and terminal time, with growth or at most 45 calls between later fits. A v5 experiment must update the credited directions, or explicitly carry only delayed learning at a known rebuild.

### 2.4 Padding is an amplifier with a measurable limit

[Reference choice](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py#L173-L178) picks the safest site, breaking ties by distance, then uses $r_j^a=\max(1,f_{aj}+s_j)$ with $s_j\ge.15$. A missing physical eligible set can reflect poor objectives, low $\pi$, or both. It need not produce padding. When padding occurs, the new frontier, objective variances, observations, and repeat opportunities all use the enlarged box. A zero-physical-area point can earn positive exclusive value. At reporting, the code restores the actual reference and falls back to the safest site when necessary. [The runner](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/runner_v4.py#L115-L126) gives that fallback its ordinary OOS metrics and sets certified utility to zero.

For ordinary ED 800 with 30 sites, six anchors and 23 scheduled audit draws, 741 discretionary choices remain. At offsets $5^2,\ldots,27^2$ audit calls interrupt the sequence. The longest uninterrupted discretionary interval is 52. The [stored allocation histogram](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py#L353-L377) lacks time and site identity. It cannot establish 181–299 consecutive same-site decisions. Scheduled draws can incidentally repeat. Padded counts measure decisions, whereas `n_seq_rep` also includes audit duplicates.

* ED 800 has $5(34.8)=174$ padded choices across all seeds, fewer than the 181 post-initial repeats of seed 101 alone. RZDT2 300 has $5(4.8)=24$, so at least 131 of seed 102's 155 post-initial repeats were unpadded. Padding alone cannot be the common cause.
* ED 800 post-initial repeats are 3, 181, 0, 3, 1. Mean 37.6 actually exceeds the parent's 34.2. Replacing only the zero-HV outcome with the parent's .6747 raises the mean to .55562, still below Hom .57284 and parent .61549. A one-seed repair would need about .97406 raw HV to tie the parent. The pooled observed front is not an upper bound.
* RZDT2 300 requires seed 102 to exceed approximately .781665 to beat Hom if the other four remain unchanged. Achieving a .99 mean would require .993193. These sensitivities use the rounded .5831. At 500 even the 99.04% solution loses both HV and utility to Gauss in 5/5 pairs. Retaining two islands is necessary and insufficient.
* Microgrid 800 seeds 101 and 104 have 713 and 714 padded choices out of 741 discretionary choices, strong evidence of prolonged wrong-reference exposure. Yet Hom has **more** post-initial repeats than Full, 141.8 versus 126.6. Hom has no terminal eligible site on 3/5, Full on 2/5. Ordinary utility favors Hom .008678 versus .004519, but certified utility favors Full .005312 versus .003761. Microgrid 300 Unrep achieves .011712 HV and zero CVR, with one fallback. It removes the initial repeat anchors too, and the code still scores openings as possible long blocks. Its poor .001955 HV and .84 CVR at 800 rule out a universal no-repeat conclusion.

The correct diagnostic is value delivered per observation conditional on box membership, model, forecasted gain, site and remaining opportunities. It is unsafe to target a mean replication count or tune to seed 101.

## 3. Variance, tilt and the search distribution

### 3.1 What actually collapses

[Kernel](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L31-L44), [variance fitting](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L231-L273), [selection and initialization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L316-L363) and [ordinal fitting](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L587-L633) support a restricted version of the dossier's explanation.

1. The continuous REML pilot bounds whitened coefficients at 10 in absolute value. It has no practically useful uniform log-variance limit. With 32 normalized Nyström features, centered row norm at most 2, intercept loading 2 and largest scale node about 3.324, a crude allowed displacement from $a_0$ is $20+2(3.324)10\sqrt{32}\approx396$. This is a bound on this parameterization of the pilot only. Subsequent scale polishing limits a step, not the accumulated range. Conditional precision $e^{-\eta}$ can be extreme long before floating-point overflow.
2. Initial score directions at the common variance combine linear and squared features via $\sum_{F\in\{X,X^2\}}(g^\top F_j)^2/\sum_i w_i F_{ij}^2$ after centering. Normalizing these values supplies kernel weights. The variance length is fixed at .4. Mean ARD optimization does not optimize this field. A weak direction on the current design can effectively disappear. The common-variance branch and slab maintain separate location states. Very negative $D$ can disable slab predictions after step 12, with no direct transfer of slab precision into the null location factor. They still share learned features, sampling history and aspects of the tilt fit. A future positive increment can reactivate the slab.
3. A Gaussian log score contains $-(y-\mu)^2/(2\sigma^2)$. A single surprise at 325 predicted SDs costs about 52,813 nats in that term. This makes the reported shocks plausible without establishing any specific triggering observation. Record the minimum **predictive** variance including location uncertainty, loss by branch, precision and innovations. The test `df >= 4 and sse.sum() == 0` infers deterministic behavior from repeated equal values. A distribution with an atom can satisfy this while still having rare large violations. Use explicit deterministic metadata if already allowed, otherwise a positive stochastic floor. The ordinal fit has no comparable coefficient bounds. $-1.66\times10^{189}$ is a finite, unusable score, not itself IEEE overflow. Check optimizer status, Hessian conditioning and trial values.
4. [Microgrid](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L154-L170) has a droop plateau starting at 3.10 and finite headroom. The limit is 3.65. Repeated 3.10s inform the side of the threshold but do not prove a tiny probability of leaving the plateau. [ED](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/engineering_cases/ed_staffing_24.py#L134-L165) returns $\log(\mathrm{p90}+.05)$ at threshold $\log(.80)$. Raw waiting-time skew is insufficient to determine the transformed distribution.
5. [Spectral truth](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/benchmarks/synthetic_suite.py#L212-L240) is exactly
   $$
   \eta_3^*=2\log(.042)+6.8c_1+9.6c_3+8.8c_6,\qquad c=Q(u-.5)/\sqrt{15}.
   $$
   The attainable centered half-range is 8.4063 by maximizing this linear form over the box. A universal ±2.5 clip excludes some truths. There is no claim that the extrema dominate the evaluator's RMSE. In 500 the DCT lock rate is 1, zero slab shutdowns, $D_{\rm var3}=169.33$ on average, and only 1.8 post-initial repeats versus the parent's 38.4. Full .959896, Gauss about 1.188 and parent .333498 show that activation and basis choice alone cannot solve estimation. Learn over **all** directions. The true indices and evaluator probes are forbidden policy inputs.

[The evaluated log variance](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L912-L962) includes a physical correction. With $z=(\mu-\tau)/\sigma$, $M(z)=\phi(z)/\Phi(z)$, let $d=\Phi(g)M(z)-\Phi(-g)M(-z)$ and $R=1-zd-d^2$. The tilted mean and variance are $\mu+\sigma d,\sigma^2R$. Mixing with Gaussian weight $1-w$ yields

$$
\eta_{\rm phys}=\eta+C,\qquad C=\log[1-w+wR+w(1-w)d^2].
$$

On evaluator-only points report $\operatorname{MSE}_{\rm phys}=\overline{(\eta-\eta^*)^2}+2\overline{(\eta-\eta^*)C}+\overline{C^2}$. A base discrepancy against *physical* truth is a diagnostic term. It need not be zero for a correct tilted fit. Hom disables heteroscedasticity across all three responses and can change basis choice, search, and calibration. Its success does not identify a constraint-variance effect in isolation.

### 3.2 The normalized tilt survives. The update does not.

For $s=2{\bf1}\{y>\tau\}-1$, $z_\alpha=\Phi^{-1}(.05)$, $a=a_0+u_\delta(x)$ and $r=\exp(\kappa/2)$, the normalized law is

$$
g=z_\alpha+a+r(z-z_\alpha),\qquad
f(y)=f_N(y;\mu,\sigma^2)\,\frac{\Phi(sg)}{\Phi(sz)}.
$$

[The density and Fisher split](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L453-L472) are sound conditional on the parameters. Each side retains its truncated Gaussian density. Its conditional score has mean zero given the side. Thus the sign information and conditional within-side information add. A second independent Bernoulli likelihood would double count. The continuous density cannot generate an atom. Exact normalization does not imply correct specification on clamped observations.

Three problems arise downstream.

* [Fit and replacement](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L654-L786) optimize the sign coefficients at a Gaussian pilot, optionally polish scale for $w>.1$, then replace location sites. The tilt mode and curvature refer to the earlier baseline. The online filter uses local expansions. Its prior-weighted score $(1-w)\nabla\log f_0+w\nabla\log f_1$ corresponds to an expected log criterion. For a shared-parameter predictive mixture the tilted responsibility would instead be $w_s=w\Phi(sg)/[(1-w)\Phi(sz)+w\Phi(sg)]$ at fixed latents. A global latent model requires branch-specific states and posterior averaging. [Weight updates](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L581-L586) also drop the initial evidence at step 12. Treating these steps as an exact posterior is untenable.
* [The online event update](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L840-L868) uses $s g/\sqrt{1+h}$ with $h=v_\mu/\sigma^2$. Conditional on fixed scale, offset and slope, integrating a normal location gives $s g/\sqrt{D}$ for $D=1+r^2h$. The unsigned derivative is
  $$
  \partial_\kappa(g/\sqrt D)=\frac{r(z-z_\alpha)}{2\sqrt D}-\frac{g r^2h}{2D^{3/2}}.
  $$
  With $z=z_\alpha,a=0,r=1.7,h=.5625$, event probability is .155028 versus .094107, and the derivative .314245 versus zero. The companion script verifies the actual zero slope change and a central difference. This is an event-only integration identity. Full continuous predictive updating must also condition on observed magnitude. Fixing attenuation alone does not give that posterior.
* [Ordinal acquisition](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L916-L936) assigns the null the continuous Gaussian information $\mathrm{diag}(1/\sigma^2,1/2)$ while its observations are binned. Use the null categorical information from `bins.law(mu,sd,zeros)`, restricted to the first two parameters. Coarsening replaces the full score by its conditional expectation given the bin and removes its conditional variance. The mismatch systematically overstates available information in the positive-semidefinite order.

[Shifted exponential noise](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/benchmarks/synthetic_suite.py#L265-L277) gives $p_{\rm exc}(z)=\min(1,e^{z-1})$ for the **physical** standardized location. Its true 5% cutoff is $1+\log(.05)=-1.99573$. The required probit correction $\Phi^{-1}(p_{\rm exc})-z$ is +.35088 there and about −.33747 at zero. A constant excess shift fails. At zero local field and an *effective* intercept .525 with $r=.85$, the pure tilt cutoff is $z_\alpha-.525/.85=-2.26250$, predicting .07808 at the true cutoff if the scales coincide. [The field includes a .35 loading](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py#L635-L640). Check the logged convention. Under pure tilt the physical coordinate is $(z+d)/\sqrt R$. The norm .932 does not tell us the signed local displacement. Use the realized $a(x)/r$, physical moments and posterior $\pi$ at the same boundary sites.

At 300 the HV gain is .00593 with zero CVR for both. At 500 the deficit is .038736 HV and .043691 utility in all five pairs, despite **slightly lower** CVR by .000895. Eligible counts are 190.2 versus 275.4, both unpadded. These counts also reflect which sites were visited. At ED 800 the corresponding HV difference is −.035671 with two wins in five and CVR higher by .17955. There is no evidence for one universal sign of skew-induced error. Different budgets change $H$ from the first decision. The 300 endpoint is not the 300 prefix of a 500 trajectory. Test that prefix explicitly, replay the same histories with and without feedback, and then test closed-loop effects.

### 3.3 Search is already multidirectional

[Initialization and projections](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py#L60-L106) and [pool](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py#L109-L170) include smooth starts, physical axes, DCT axes, a collective shift, ARD-weighted signed moves, crossover, uniform fill, polish and distance reserves. A DCT ray moves several physical coordinates. The collective vector duplicates the DC direction when present. Parents near $q=0$ target $\pi=.5$, below the isolated-cell kink .75. The real missing capacity is sparse *combined* directions, another choice of parents, and an executable acquisition screen. No aggregate identifies the effect of copying 1,600 proposals. At 800 mean prediction time is 61.48 s, 54% of total, including existing sites. Scaling that entire component by 2.5 would give about 206.1 s. This is a stress calculation, not a timing prediction.

## 4. Two v5 architectures

These are prospective, testable designs. Neither has measured v5 performance. My first choice is **A, a committed portfolio with a jointly fitted signed tilt**. The competing hypothesis is **B, adaptive stopping with a one-way calibration fit**. Compare the allocations on *identical* inference first. A direct A-versus-B bundle comparison would confound three changes.

### 4.1 Shared contract

**Physical utility.** Never pay for changing a padded hypervolume. A temporary $r^a_j=\max(1,\hat f_j(x_a)+s_j)$ may select parents when the physical eligible set is empty. All value calculations and returns use the frozen physical reference, normalized to $(1,1)$. The chance requirement is $p_{\rm exc}\le\alpha=.05$, posterior feasibility is $\pi=P(p_{\rm exc}\le\alpha\mid\mathcal D)$, the isolated-cell admission boundary is $1-\beta=.75$, and observed CVR is an evaluation statistic. These four objects must remain distinct.

**One observation, one decision.** Use a single regularized law per fitted state. A null nested by setting parameters to zero avoids a latent discrete variable in the action calculation. If comparing shadow experts online, select a single state predictably before scoring the actions, or integrate the common predictive outcome and decide once. Never average the separately maximized branch scores. For $Y_{1:b}$ let $L_i(\mathcal D)$ denote local attainable utility when the site can be reported, holding other sites fixed. Use

$$
G_{ib}=\mathbb E_{\mathcal D}\{L_i(\mathcal D\cup Y_{1:b})\}-{\bf1}_{i\ \rm observed}L_i(\mathcal D).
$$

For an isolated fixed cell, $L_i=v(\pi_i)$. For a new site the baseline is zero because recommendation requires observation. A repeat with unchanged state has zero gain, an opening can unlock an already attractive design. With continuous objectives, one fast projection is the existing independent two-objective EHVI times the isolated option factor, minus current local value. This is an approximation when cells interact, model updates couple responses or candidates shift the entire frontier. Verify it against an evaluator-only small posterior rollout of the actual terminal rule. Do not add overlapping two-cover bonuses to the same rectangles.

**Filter that delivers the advertised experiment.** For a coefficient state with covariance $P$, map $A_i$ into local parameters and one-observation Fisher information $J_i$. In a local Gaussian score experiment,

$$
P_b=P-PA_i^\top J_i^{1/2}
(b^{-1}I+J_i^{1/2}A_iPA_i^\top J_i^{1/2})^{-1}
J_i^{1/2}A_iP.
$$

Take $\rho_b^2=d^\top(P-P_b)d/(d^\top Pd+v_\perp)$ for the chosen linearized margin gradient in coefficient space. $v_\perp$ denotes uncertainty the filter does not update. At zero denominator set resolution to zero. Apply the same low-rank covariance and score update on actual observations for location, scale and tilt, including learned local residuals. A rank update can be written $m^+=m+P_1A_i^\top\nabla\ell_i$. Rebuild from raw sufficient statistics to avoid double counting. For a damped, censored or modular update, measure posterior movements through that filter instead of assuming this formula is exact. Require the empirical fixed-history one-step resolution and forecast to agree on tiny controlled Gaussian cases. For the fast projection use one $q=\Phi^{-1}(\pi)$ and one $\rho$ in the scalar option formula in Theorem 2 below.

**Bounded proper prequential selection.** After initialization fix a full-support probability measure $H$ in response units, for example a half-weight atom at the constraint threshold and half a diffuse logistic CDF measure centered and scaled on the initial prefix. Omit the atom on objectives. Use

$$
S(F,y)=\int(F(t)-{\bf1}\{y\le t\})^2\,dH(t),\qquad
D_t=\sum_{s\le t}[S(F_{0,s-},Y_s)-S(F_{1,s-},Y_s)] .
$$

The excess conditional expectation relative to truth is $\int(F-F^*)^2dH$. Every increment is in $[-1,1]$. A fixed finite quadrature is proper for the evaluated cut probabilities only. Compute scores before assimilating the response. Keep raw log scores as diagnostics, never as an unbounded switch. This change limits model-selection shocks. It does **not** bound the fitting gradient. Both routes also constrain the variance and enforce finite, factorable updates. Keep variance and tilt diagnostics separate by changing only one component of the pre-outcome forecast. Avoid interpreting a predictive-score difference as log posterior odds.

**Stable variance and locking.** Work in prefix-standardized response units. One concrete safety policy for the first pilot is $l=\log 10^{-6}$ and $u=\log 10^4$ for stochastic variance in those units. Use the smooth link
$$
T(h)=l+\operatorname{softplus}(h-l)-\operatorname{softplus}(h-u)
$$
and its derivative in fitting and resolution. Standardize by a positive frozen scale, use a stable softplus, test objective/score finiteness and positive definiteness, reject invalid trial steps and log failed fits. This bounds instantaneous precision by $10^6$ in those units. Check how often the link saturates. It makes no guarantee of numerical safety for arbitrary unbounded input in finite precision. The limits are engineering starting values, not fitted from truth or a universal statistical prior. If the predictor reaches these limits often, fail the model check. Retain exact constant outputs only when guaranteed by an allowed problem interface.

Keep the v4 basis lock time $\min(\lfloor B/3\rfloor,\max(2m_0,64))$ and make the winning box/DCT basis a prefix decision using the same bounded predictive score on pre-outcome forecasts. Fix the feature dictionary at the lock for confidence statements, or maintain a separate locked uncertainty certificate. A refreshed empirical-Bayes optimizer does not inherit the certificate. Do not select the frame using true RMSE, benchmark name or any future data.

### 4.2 A | Multiple executable openings, integer displacement cost, sparse trend

**Decision.** At a review time let $H$ be remaining discretionary draws. Define $h=\min(H,8,\text{calls before next scheduled audit or basis lock})$. Stop for a scheduled operation when $h=0$. Eight is a single prespecified maximum commitment window to test, replacing the entire dyadic horizon. Hyperparameter rebuilds may update beliefs inside a block without canceling its reserved draws. If consistent frozen coefficients are required, schedule those rebuilds at the block boundary. Evaluate **each integer** $b=1,\ldots,h$. Use the same range in screening, portfolio selection and execution. A short horizon sacrifices opportunities whose value appears only past eight draws. Check those longer curves offline before changing the bound.

Form jobs $j$ from distinct current contenders. At most one block may be assigned to each. Multiple openings compete with incumbents. For coincident exclusive cells group mutually substitutable contenders as alternatives within a job, or leave jobs distinct and explicitly charge the observed overlap as approximation error. For an exact separable example assign disjoint fixed physical tiles to jobs, with local gains confined to each tile. For every job include $G_{j0}=0$ and solve

$$
F_j(c)=\max_{a\in\mathcal A_j,\, b\le c}
     \{G_{jab}+F_{j-1}(c-b)\},\qquad F_0(c)=0,\quad c\le h.
$$

An alternative $a$ is an open or repeat at a specified site. For a job omitted from the table, the displacement cost is $F_{-j}(h)-F_{-j}(h-b)$, now including **other openings**. Saturation is legitimate when every available job truly has no additional value. The relaxation gives a scarcity diagnostic

$$
U(\lambda)=\lambda h+\sum_j\max_{a,b}\{G_{jab}-\lambda b\},\qquad\lambda\ge0.
$$

The minimizing price supports the fractional optimum. The integer recurrence selects actual blocks, including increasing-return curves. The unconstrained maximum $G/b$ is only a screen or a price for divisible renewal. Do not multiply a marginal price by a long block and call it exact integer displacement.

**Screen and execute.** The economical implementation streams $b=1,\ldots,h$ on the initial pool with cached areas and small local systems. Retain at least the $h$ highest distinct job values at each $b$ from both types combined, plus the existing diversity reserves if needed. In the separable job table this is lossless up to ties. A plan uses at most $h$ positive-duration jobs, so an omitted job can be replaced by an unused no-worse one of equal duration. For grouped alternatives reduce each job to its best value at each duration first. This proof fails under coupled rewards or extra constraints. Use deterministic tie-breaking. If a fast first stage is needed, prune only where a valid upper bound, such as perfect-information value for the specified nested, fixed experiment, is below the current threshold. Otherwise measure the lost shortlist value.

Backtrack the best portfolio. If both types enter, choose an opening first to preserve the option to drop now-obsolete verification jobs. This is an explicit ordering hypothesis. Within type choose largest leave-one-job loss, with stable ties. **Execute all $b$ draws of the first chosen job**, update the filter, then reprice. The rest is a continuation approximation. The effective horizon here is the funded local horizon. Once $H$ exceeds the window, A has no additional sensitivity to $H$ except through interruptions and future replanning. This is a material trade-off. Compare to full-budget renewal pricing on saved states if the near-end discovery effect disappears. Do not describe A as an exact $B$-step Bellman solution. If all jobs have zero value, use a fresh full-support design. Count $b-1$ repeats inside every opening block and log proposed, reserved and delivered lengths separately. A primary *Unrep* comparator restricts openings to $b=1$ and removes discretionary repeats, including within-job ones. Preserve the registered protocol for initialization and audit calls and report the resulting differences.

**Empty physical set.** In A use one fresh-site call at a time until a physically eligible site exists. Rank by the physical one-call option against the empty front, evaluated in the log domain. For ties at zero use smallest expected positive violation of physical admissibility, for example $\mathbb E[\sum_j(\hat f_j^+-1)_+/s_j+(.75-\pi^+)_+/.75]$ after the call. Exhaustion of the finite lattice permits existing-site calls. No padded repeat has positive value. This is a sharply falsifiable restriction. It can starve a genuinely promising design needing two observations to cross .75. B removes that restriction. Compare time to first eligible site and the rate of terminal fallback, counting all scheduled audits.

**Scale.** Prefer Option 1. For standardized transformed inputs $z_x$ spanning all coordinates, let $P_\ell$ be rank-$r$ whitened Matérn-5/2 features with $r\le 24$ initially. Include a linear trend and residual

$$
h(x)=a+z_x^\top b+\tau_v [P_\ell(x)-(1,z_x^\top)C_\ell]u,\qquad \eta=T(h).
$$

Define $C_\ell$ by least-squares projection of the feature columns onto the intercept and trend on a fixed full-rank design measure, independent of responses. Use a pseudoinverse for rank deficiency. This keeps the residual from using its rank to relearn a slope. Standardize columns. Use Gaussian priors for $u$ and the intercept, a sparse prior $p(b)\propto\exp(-\lambda_b\|b\|_1)$ and a half-normal scale for $\tau_v$. Include an explicit constant-scale null $b=\tau_v=0$. Keep the prior units common across problems. Fit one shared length per response by warm-started one-dimensional penalized restricted likelihood or Laplace evidence at rebuilds, with $\ell$ scaled to a prefix distance statistic. Estimate a single shrinkage scale globally per response using the prefix or fix it beforehand. No per-mode benchmark choices.

For a Gaussian pilot integrate the low-rank location effect. With $D_i=e^{\eta_i}/n_i+d_i$ including location remainder, $C=BB^\top+\operatorname{diag}(D_i)$, use the residual-space mean likelihood and within-site contrast term
$$
-2\ell_R=\log|C|+\log|{\bf1}^\top C^{-1}{\bf1}|+\bar y^\top P_C\bar y
 +\sum_i[(n_i-1)\eta_i+\mathrm{SSE}_ie^{-\eta_i}]+\mathrm{const},
\quad P_C=C^{-1}-\frac{C^{-1}{\bf1}{\bf1}^\top C^{-1}}{{\bf1}^\top C^{-1}{\bf1}}.
$$
Here $B$ excludes the fixed intercept. This lets singletons contribute through spatial contrasts and avoids regression on log sample variances. For the constraint use this as initialization only, then fit the normalized likelihood below. Keep location uncertainty in the Laplace or integrated objective. A pointwise variance fit to interpolated residuals is biased downwards. Use the null versus slab predictive score for a single predictable active forecast, keeping a shadow null. An operational starting rule is to use the prior-favored null until the first scheduled comparison, then choose positive cumulative improvement at rebuilds, ties to null. Log any switches and evaluate power on Spectral. This removes three amplitude-node fits in favor of one penalized slab plus a null. It sacrifices full amplitude averaging.

**Tail.** Use one nested, signed, affine calibration $g=z_\alpha+a_t+\exp(\kappa/2)(z-z_\alpha)$ with zero-centered shrinkage on $a_t,\kappa$, no spatial discrepancy in the first build. In the constraint fit minimize negative `tilt_likelihood` plus the stated priors. Recompute *all* scores at each accepted iterate, including location–scale–tilt off-diagonal Fisher blocks, and use the same mode for reported moments. In coefficient notation with local Jacobian $A_i$, site score $s_i$, and per-draw Fisher $J_i$, a damped Fisher step for the smooth part solves
$$
(\Lambda+\sum_i n_i A_i^\top J_i A_i)\Delta
=\sum_i A_i^\top s_i-\Lambda(\theta-\theta_0).
$$
Use a proximal update for the sparse trend. Require descent and a recorded scaled gradient or KKT residual, with a bounded iteration budget and explicit nonconvergence flag. For scale fitting use a Laplace correction for location uncertainty or the conditional expected complete log likelihood under its current approximation, with the corresponding derivatives. State which objective is optimized. The displayed step is the conditional penalized mode step, not the derivative of the Laplace determinant. A lean implementation alternates a Gaussian location approximation with expected-conditional score steps using fixed small quadrature over location, line-searching the same variational objective including the location KL. Keep a separate Gaussian ablation with $a_t=\kappa=0$ and identical search and updates. The Gaussian contribution is then recovered exactly at the null.

One concrete fit for A removes any ambiguity about the objective. Use a Gaussian variational factor $Q$ for the location coefficients and the diagonal per-site remainders, and optimize
$$
\mathcal J=\sum_i\mathbb E_Q[-\ell_i(\mu_i,\eta_i,g_i)] + \mathrm{KL}(Q\Vert P_\mu)+\mathcal P(\eta,a_t,\kappa),
$$
where $P_\mu$ is the fixed-epoch location prior and $\mathcal P$ is the stated penalization. A five-node scalar normal quadrature per site is enough to define a deterministic approximation for testing. Alternate local Gaussian site updates and a damped coefficient step with acceptance measured on that same approximate objective. Use the resulting Fisher covariance as a local planning approximation, not as a variational posterior for the point-fitted scales. In A the fixed-epoch scale Jacobian includes $T'(h)$ and the slope column includes $r(z-z_\alpha)/2$. Reject silent stale modes. This replaces one-shot scale and site substitution.

A addresses global skew and location feedback while keeping two calibration parameters. It may fail when a plateau changes tail shape independently of $z$. It is deliberately possible to falsify the global correction. No claim of uniformly beating a correctly specified Gaussian follows.

### 4.3 B | Adaptive stopping, learned variance metric, one-way calibration

**Hypothesis.** A block may be valuable only because the optimizer can stop after a bad first result. Paying for every draw in advance may suppress disconnected discovery. Price the right to stop explicitly. Keep the same initial samples, physical units, audits, time accounting and candidate-generator budget as A.

For each new or existing site $i$ define the local state $s$, drawable experiment $Y\sim P_s$ and updated state $s'=T_i(s,Y)$. Freeze competitors during this local calculation. Let $L(s)$ be the attainable physical local terminal value (zero before the first draw at an unopened site). An outside option pays $\lambda$ per unspent call. In excess of that outside stream the exact local stopping recursion is

$$
W_0(s;\lambda)=L(s),\qquad
W_j(s;\lambda)=\max\{L(s),-\lambda+\mathbb E_s W_{j-1}(s';\lambda)\}.
$$

For $h$ remaining calls in the local window the index is
$$
\lambda_i^*(h)=\sup_{1\le T\le h}
\frac{\mathbb E_i[L(s_T)-L(s_0)]}{\mathbb E_i T},
$$
where $T$ is a stopping time. This equality follows by checking the sign of the forced-first continuation surplus for each $\lambda$. The denominator is expected duration, never an ex post mean of ratios. Deterministic $T=b$ recovers the block rate envelope. The adaptive value weakly dominates that envelope locally.

Choose the site of highest index, use the largest rival index as its opportunity rate, take one observation and reprice. Maintain all contenders in the same units. No positive incumbent index and no eligible site means fresh search, using A's tie-break. When the physical set is empty, allow repeats only on sites with both estimated objectives inside the **physical** box. A repeat must beat the best fresh-site option, which makes a promising but uncertified site reachable. Break ties toward a new site. No repeated padded point can earn enlarged area. A legitimate in-box certification run can still be long. Log its marginal rate and observed stopping time.

A concrete fast competitor uses $h=\min(3,H,\text{calls before the next scheduled interruption})$. Use scalar projected-margin Gaussian innovations on a fixed three-node quadrature tree and analytic objective area by elapsed block length conditional on frozen objective beliefs. This models stopping on the margin, not later objective innovations. On the tree, each continuation can be represented by the upper hull of attainable pairs $(\mathbb ET,\mathbb E\Delta L)$ or by bisection of $\lambda$. Start with the same executable fixed-duration screens on the full pool, then solve for the top 48 openings, 24 repeats and diversity reserves. Compare to full-pool adaptive screens on frozen small states. Shortlisting by deterministic rates can lose valuable stopping opportunities. Costs are $O(M h)$ local projected scores plus $O(J\,q^h\log(1/\epsilon))$ per decision for $M$ considered points, $J$ finalists, $q$ nodes and fixed price range. Cache trees and vectorize bisection. The DP is exact on the specified discrete tree, the latter approximates the posterior. A finite-horizon many-site index theorem does not follow.

**Variance alternative.** Replace the trend by a pure inducing Matérn field with learned length and relevance
$$
K(x,x')=\tau_v^2 k_{5/2}\!\left(\sqrt{\sum_j e^{2u_j}(z_{xj}-z_{x'j})^2}/\ell\right),\quad
{\textstyle\sum_j}u_j=0,\quad u\sim N(0,s_u^2I)\ \text{on that subspace}.
$$
Use $r\le32$, the same $T$ and common-variance null as A. Jointly profile $\ell,u$ by the restricted likelihood plus quadratic penalties on $u$ and $\log\ell$ on Gaussian magnitude data. Use fixed pivots within a step, a warm-started limited number of gradient steps only at rebuilds, factorization checks and the same proper predictive comparison. This is Option 2 with a safety link rather than a forced ±2.5 statistical support interval. Its advantage is learning nonlinear anisotropy. Its costs are unstable relevance under sparse replication and extra optimization. Spectral is a particularly hard test for this route.

**Calibration alternative.** Fit Gaussian location and scale using only the magnitude model and freeze them during each calibration update. Fit the same signed tilt through
$$
\min_{a,u,\ r\ge r_{\min}>0}\ -\sum_i [E_i\log\Phi(g_i)+(n_i-E_i)\log\Phi(-g_i)]
 +\tfrac12\{\lambda_a a^2+\lambda_r(r-1)^2+\lambda_u\|u\|^2\},\qquad
g_i=z_\alpha+a+r(z_i-z_\alpha)+\psi_i^\top u .
$$
Here only $r$ is positive. Initially omit $\psi$ for the clean coupling comparison. One specified extension for B is a centered rank-four residual orthogonal on the prefix to $(1,z-z_\alpha)$, with shrinkage toward zero. Decide on that extension via held-out prequential gain within development. For the fixed design this is convex in the affine coefficients with a positive lower bound on $r$. The full normalized density still exists for prediction and compression. The fit is a modular estimating procedure, **not** joint maximum likelihood. At rebuild evaluate all $z_i$ from a common frozen magnitude fit. For the prequential check use only pre-outcome predictions. Do not treat the magnitude and sign fits as independent information. Compute the variance of their joint update using outcomes passed through both updates, with common $Y$ and the same pre-step state. For example estimate $v_{\rm move}=\operatorname{Var}_Y(\pi_Y)$, match
$$
\Phi_2(q,q;\rho^2)-\pi^2=v_{\rm move}
$$
in the one-dimensional Gaussian projection, or use the common outcome values directly. Check the martingale defect $\mathbb E\pi_Y-\pi$ and flag material drift. A projection with drift is an approximation. This route isolates whether tail feedback damages location and variance while retaining a sign-changing threshold map.

### 4.4 Search in both routes and timing

Keep one 640-proposal budget, the same signed polish count, global component and two-frame eligibility. Replace half of the local ray quota, instead of adding a new full pool. Draw a pair of distinct axes in a randomly selected physical/DCT frame, with probabilities proportional to the existing projected ARD magnitudes. Use independent signs and a random angle to form a normalized oblique direction $v=\cos(\theta)v_j+\sin(\theta)v_k$. Retain the original physical and DCT single-direction support, remove the duplicate DC vector, and take parents nearest $\Phi^{-1}(.75)$ in addition to frontier extremes and safe anchors. Match the number of parents by replacing the $\pi=.5$ group in the first comparison. For a clean geometry test change directions alone, then change parents if needed.

Let $w$ be the coordinate range times $v$ with blocked outward components removed. Choose $a>(2\|w\|_\infty)^{-1}$ and use clipped integer rounding of $x+aw$. Reverse or resample an immobile direction and deduplicate. Preserve the existing random step-scale distribution for the matched geometry test. For B's optional distinct geometry, use a signed sparse displacement with two coordinates in the same frame and a radius measured in the fitted ARD metric, truncated to the first movable breakpoint. The **first** stopping comparison uses exactly A's search. No benchmark-specific routes, step widths, modal indices or island labels enter proposal generation.

Let $m$ be occupied sites, $p$ total working latent rank including the trend, $r$ inducing rank, $d$ dimension, $K$ report shortlist, $M$ predicted designs, $h$ executable window and $J$ retained jobs. With fixed small local observation dimension, low-rank feature construction costs $O(mdr+mr^2+r^3)$, a joint Fisher or REML iteration $O(mp^2+p^3)$ with diagonal local terms eliminated, and sequential updates $O(p^2)$ each. Full marginal variance prediction costs $O(M(dr+p^2))$, so larger rank is not free. A fixed $I$ iterations over $R$ rebuilds costs $O(\sum_{j=1}^R I(m_jp^2+p^3+m_jdr))$ up to feature recomputation and fixed quadrature factors. B adds metric gradient work, $O(mdr)$ for differentiated pairwise distances using reverse-mode products with fixed pivots, or up to $d$ repeated evaluations for finite differences. Do not use coordinatewise finite differences on every draw.

For A, a dense strip implementation costs $O(MhK)$ for projected areas, plus $O(Jh^2)$ for the portfolio and $O(K^3)$ for the uncapped two-cover DP. Cache projections, screen or stream in chunks, and compute the full portfolio only at job boundaries. For B the stopping tree replaces the $Jh^2$ term, and revaluation occurs every draw. An exact rollout of the whole coupled portfolio is outside either time budget.

| Mean wall budget at 800 | Observed v4 or proposed budget |
|---|---:|
| Observed total and remaining margin | 113.87 s and 36.13 s |
| Proposed rebuilds, inclusive of scale metric and tilt | 40 s |
| Proposed online updates | 10 s |
| Proposed existing and candidate prediction | 65 s |
| Proposed allocation and terminal | 25 s |
| Proposed simulation and other | 8 s |
| Proposed total | 148 s |

These are budgets only. ED 800 already consumes 139.70 s, including 77.82 s prediction. The principal savings opportunity is fewer full-pool decisions per delivered block. Empty-set sequences can erase it. Benchmark on the original single-thread worker and charge all locks, rebuilds, projections, checks used by the policy and simulation. The frozen G4 is the mean over the 15 runs, plus the 4× requirement. Report per-problem times and slowest seeds. A faster allocator alone cannot establish G4.

### 4.5 Which route first

A has the cleaner path to the Spectral target, the cheapest exact resource optimization, and a direct test of whether short commitment rescues certification. Its principal risks are empty-set starvation, committing to a poor new point, and a global tilt underfitting clamping. B places greater weight on early stopping and protects the magnitude fit, at the cost of an approximate index and more per-call computation. **Implement A first. Use B's stopping rule as the one competing allocation hypothesis with everything else held fixed.** The cut fit and ARD variant are identifiable substitutions if the corresponding replay tests fail. Do not run a large Cartesian tuning search and crown the best five-seed configuration.

## 5. Exact theorem statements and boundaries

Neither route makes an approximate posterior, a restricted shortlist, a surrogate index, or a learned GP exact by assertion. The following statements can be proved without a full adaptive-GP optimality theorem.

### T1 | Exact compression and a separate valid confidence band

For each site $i$, put $E_i=\sum_k{\bf1}\{y_{ik}>\tau\}$. Under the normalized law the exact conditional log likelihood is
$$
-\tfrac12\left[n_i\log(2\pi)+n_i\eta_i+
 e^{-\eta_i}\{\mathrm{SSE}_i+n_i(\bar y_i-\mu_i)^2\}\right]
+E_i\log\frac{\Phi(g_i)}{\Phi(z_i)}
+(n_i-E_i)\log\frac{\Phi(-g_i)}{\Phi(-z_i)}.
$$
The factorization proves sufficiency for A and for B's working law. The cut estimates in B also use only those quantities at rebuilds. A common *global* model indicator can be integrated after multiplying site likelihoods. A path-dependent sequential weighting rule requires its state or the ordered history for replay. The same statistics do not magically summarize that adaptive procedure. Conditional recomputation, the posterior approximation and the physical data-generating process are distinct claims. Gaussian objectives use the first term. To model atoms exactly would require an explicitly specified dominating measure and possibly additional count statistics.

For a finite-feature RKHS certificate, learn a feature map on an initial prefix, freeze it and start the certificate on subsequent calls. Let $\varphi_s$ be predictable features, $f=\varphi^\top\theta+b$, $\|\theta\|\le S$, $V_t=\lambda I+\sum_{s\le t}\varphi_s\varphi_s^\top$, $\gamma_t=\frac12\log\det(V_t/\lambda)$, and let errors be conditionally $R$-sub-Gaussian. For the regularized least-squares predictor, with probability at least $1-\delta$ simultaneously in $t$ and prediction point $x$,
$$
|\hat f_t(x)-f(x)|\le |b(x)|+\|\varphi(x)\|_{V_t^{-1}}
\left[\sqrt\lambda S+R\sqrt{2(\gamma_t+\log(1/\delta))}+\|b_{1:t}\|_2\right].
$$
For the noise term integrate the exponential supermartingale for the predictable noise transform against a centered Gaussian parameter with precision $\lambda I$, apply a maximal inequality and complete the square. Ridge bias contributes $\sqrt\lambda S$, and $\|\Phi_t^\top b\|_{V_t^{-1}}\le\|b\|_2$ by singular values. The exceedance indicator permits $R=1/2$. This proves a band for a locked predictor of the violation probability under the representation conditions, not a band for a refitted Laplace scale or for unbounded squared residuals. If a band on the latter is required, a new theorem is needed. Both methods can maintain this separate certificate. Charge its cost.

### T2 | Arbitrary dependence, two-cover certificate and isolated option

Fix the objective geometry and the admissible class of increasing-$x$, decreasing-$y$ paths on the physical eligible shortlist. For area element $u$ let $C_S(u)$ be its covering designs, and $B_i$ denote failure. By integration of the [actual realized utility](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py), the expected utility density is zero for no cover, and otherwise
$$
1-P\!\left(\bigcap_{i\in C_S(u)} B_i\right)
-\frac{1-\beta}{\beta}{\bf1}_{|C_S(u)|=1}P(B_{\rm only}).
$$
Use the last term only on singleton cells. For multiple covers the joint failure is at most that of any two covers, and at least zero. Choose the latest two in each strip. For predecessor $i$, current $j$, next $k$, with $y_i=1$ or $x_k=1$ at boundaries, the lower strip contribution is
$$
(x_k-x_j)\left[
 (y_i-y_j)\frac{\pi_j-(1-\beta)}{\beta}
 +(1-y_i)(1-P(B_i\cap B_j))\right].
$$
Replace the last joint failure by zero for an upper bound. This proves the [pair-state DP](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/block_allocation.py#L55-L120) recurrence, $O(K^3)$ transitions and $O(K^2)$ values/backpointers without the reporting cap. If $S_L$ maximizes the lower score, $\max_S W(S)-W(S_L)\le U^*-L^*$. An upper bound on each pair failure suffices for the lower score, e.g. $\min(1-\pi_i,1-\pi_j)$ for valid marginals. The moment-based [copula approximation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py#L229-L233) does not automatically supply a conservative bound. Use the Fréchet version for a dependence-robust certificate or compute valid joint probabilities. Marginal miscalibration is a separate issue. Restriction to 48 sites, eligibility, antichains and fixed objective estimates must be explicit. A dominated backup can improve coverage if arbitrary reports are allowed.

With scalar Gaussian signal $Z$ and posterior feasibility $\Phi((q+\rho Z)/\sqrt{1-\rho^2})$, admission is optimal for a positive isolated cell when that quantity exceeds $1-\beta$. Integrating the truncated normal gives
$$
M(\Delta,q,\rho)=\frac{\Delta}{\beta}
 [\Phi_2(t,q;\rho)-(1-\beta)\Phi(t)],\quad
 t=\frac{q-\sqrt{1-\rho^2}\Phi^{-1}(1-\beta)}{\rho}.
$$
Use $v(\Phi(q))$ at $\rho=0$ and $\Delta\Phi(q)$ at $\rho=1$. This identity is exact under the scalar experiment. For A's projected Fisher experiment and B's compressed tree state that is a declared modeling step. The general common-outcome formula in Section 4.1 remains valid without Gaussianity.

### T3 | What can actually be claimed for order and capacity

Let $\mathcal E\times\mathcal R$ be a common feasible action product, including equal costs across orders for each pair. For each pair let signals have the same joint distribution in either order and terminal rules use the same information. Write $V_0$ for the best fixed pair with adaptive terminal reporting. Let $V_{ER}$ allow the verification plan to depend on exploration and $V_{RE}$ allow the opening to depend on verification. Then
$$
V_{ER}-V_{RE}=D-I,\qquad D=V_{ER}-V_0\ge0,\qquad I=V_{RE}-V_0\ge0.
$$
Each adaptive class contains the fixed pair. For one fixed opening and two verification plans of conditional value difference $X$, the deferral gain is $(\mathbb E|X|-|\mathbb EX|)/2$ by the two-number maximum identity. The analogous statement holds for a fixed probe and two openings. With more alternatives use the expected maximum minus the maximum expectation. Do not conflate the fixed-opening expression with the optimized $D$ unless their conditions coincide. For B, freeze a common paid budget or pad stopped plans with an identical outside stream before comparing orders. If action availability depends on order, measure that contribution separately.

**A's stronger result.** Induct on the last job to prove the capacity recurrence. Its one-capacity LP has one simplex per job and at most one additional independent active constraint. At a vertex at most one job can split mass between two alternatives. Drop that job to its free option to get a feasible integer value. Consequently
$$
0\le \min_{\lambda\ge0}U(\lambda)-F_J(h)
\le \max_j(\max_{a,b}G_{jab}-\min_{a,b}G_{jab}).
$$
The actual gap is computable. If rewards of *all feasible frozen plans* differ from the additive approximation by at most $\epsilon$, the approximate optimum loses at most $2\epsilon$ on that plan class by adding and subtracting its approximate value twice. One computable idealized source is overlapping nonnegative tile gains bounded by one per unit area, with duplicated coverage bounded by the sum of pairwise intersections. Penalties, cross-learning and changing frontiers require additional terms. No one-job LP gap result applies to arbitrary extra coupling constraints.

**B's exact result.** Backward induction on remaining calls proves the local stop/continue recursion with a fixed outside rate. For every positive duration $T$, $\mathbb E[\Delta L-\lambda T]$ is positive exactly when its ratio exceeds $\lambda$. Taking the maximum gives the index. T3's whole-block DP remains the exact frozen no-stopping comparator or terminal capacity subproblem for B. An index policy with changing rivals does not inherit its global optimality.

**The OR contribution worth testing.** In the common two-stage experiment, suppose every conditional terminal-plan estimate has uniform error at most $\epsilon$. Expectation and finite maxima are nonexpansive, so the error in the estimated $D-I$ computed directly as the difference of the two order values is at most $2\epsilon$. The **sign** is certified whenever the estimated magnitude exceeds this threshold. With a finite scenario model and plan class of size $N$, bounded returns of width $W$ and $n$ independent scenario evaluations per complete contingent plan, one possible radius is $W\sqrt{\log(2N/\delta)/(2n)}$ by a union bound. Add quadrature, shortlist and model error separately. Shared scenarios across plans are allowed. Nested maximization on the same Monte Carlo observations without a uniform bound or independent evaluation is biased. This offers a falsifiable order prediction rather than a narrative inferred from final HV. Use it on small enumerated states and saved development histories. If intervals frequently include zero, do not claim a direction.

### T4 | Finite-lattice recovery and a dimensionally consistent loss bound

Retain full-support independent scheduled audits at square offsets, paying for each and prohibiting blocks from borrowing them. On a fixed finite lattice every site is sampled infinitely often almost surely in a coupled infinite audit stream. Couple budget runs with per-site independent observation tapes so that adaptive sample counts are prefixes. Assume integrable stationary observations conditional on design, strict feasibility separation, nonempty feasible target, all target points strictly within the physical reference, and objective separation or a deterministic tie rule. For sub-Gaussian finite-budget rates add the corresponding tail hypotheses.

For both routes add an actual shrinking-neighborhood safeguard to the terminal estimates. Project estimated means and violation probabilities into bands of radius $r_n=c\sqrt{\log(n+1)/n}$ around their empirical versions in fixed units, with unrestricted bands when unobserved. A shrinking band around a strongly consistent center gives consistency even when its finite-sample coverage has not been proved. To turn a clipped violation estimate into a consistent admission score, one example is to project $\pi_i$ into $[1-r_n,1]$ when the empirical violation plus $r_n$ is below $\alpha$, into $[0,r_n]$ when the empirical violation minus $r_n$ exceeds $\alpha$, and leave it unchanged otherwise. Truncate probability endpoints to $[0,1]$. Use empirical objective means from all site observations. This safeguard must be active in tested production code and accounted for in the policy model. Keep it distinct from any confidence claim.

Let the report shortlist grow to include all eligible sites eventually, e.g. $K_B=\max(48,\lceil\sqrt B\rceil)$ capped by available sites, with no truncation once it covers the lattice. Every estimated feasibility then converges uniformly on the finite set to its true indicator, and the two-cover bounds converge to ordinary feasible HV. With strict coordinate comparisons, distinct nondominated objective vectors and positive exclusive area for each target member, the optimal antichain recovers the true front up to equivalence. A permanent 48-site cap cannot recover 49 distinct nondominated designs. A fixed OOS classification sample need not converge even if the recommendation does. Asymptotic recovery is a statement about true feasibility or a growing evaluation budget.

For a rectangle of widths $L_1,L_2$, write $A$ for the reachable shortlist, $F$ for true feasibility, $\mathcal C$ for eligible admissible reports, $H$ for true HV and $\widehat H$ for plug-in HV. On the nonfallback event define
$$
\begin{aligned}
R_{\rm miss}&=H^*-H(A\cap F),\\
R_{\rm cert}&=H(A\cap F)-\max_{T\in\mathcal C}H(T\cap F),\\
R_{\rm util}&=\max_{T\in\mathcal C}\widehat H(T)-\widehat H(S_W),\\
R_{\rm solve}&=[\widehat H(S_W)-\widehat H(S)]_+,\\
R_{\rm bad}&=H(S)-H(S\cap F),
\end{aligned}
$$
where $S_W$ maximizes the stated risk utility and $S$ is the reported approximation. If the sup coordinate error is $e$, translating the monotone dominated region by $e$ costs at most $(L_1+L_2)e$ per replacement. Two replacements give
$$
H^*-H(S\cap F)\le R_{\rm miss}+R_{\rm cert}+2(L_1+L_2)e+
R_{\rm util}+R_{\rm solve}+R_{\rm bad}.
$$
This is a **bound**. The signed telescoping expression before positive parts and geometric bounds is the identity. A utility DP gap alone does not upper-bound an HV difference without controlling the utility–HV discrepancy. Charge a full rectangle on fallback or state the bound conditional on nonfallback. The reference lower corner must contain all points under consideration. These qualifications prevent an incorrect unconditional theorem for either architecture.

## 6. Challenger decisions

**Keep the signed tilt as the principal research hypothesis. Suspend Ord as a production route.** Ord wins mean HV on all three RZDT2 and all three Microgrid budgets, so coarsening may be valuable. At Microgrid 800 its .011619 HV and .333 CVR improve on .009527 and .517, but utility falls to .003288 from .004519. On ED the three HV losses are .191, .107 and .111. Ord and Risk01 each achieve only 2/8 strict Gauss wins. Extreme scores, the categorical information mismatch and midpoint-based pilots obstruct causal interpretation. Preserve the archived rows. A future targeted ordinal challenge requires finite precision bounds, valid categorical null and alternative Fisher matrices, optimizer checks and the same allocation. Do not route by benchmark. A continuous signed tilt may fail on atoms. A separate atom-aware likelihood is a research change with additional statistics and is outside this lean first build.

**Retire Risk01 from allocation and terminal selection.** ED 300 and 500 have 2/5 and 3/5 cap-only empty reports. RZDT2 800 falls from .990107 to .827917 with no terminal cap exclusion, while post-initial repeats fall from 203 to 49.2. This implicates online policy changes too. Allocation time rises from 24.45 s to 166.84 s (6.82×), and total wall time rises from 93.70 to 215.70 s (2.30×). The cap constrains posterior expected report risk under the estimated law. It cannot ensure a realized 1% CVR. Keep it only as a post hoc fixed-posterior sensitivity calculation with no feedback to policy, and retain direct null-control evaluation.

## 7. Decisive development protocol for seeds 100–104

### 7.1 Before any new pilot

1. Pin the input manifests and the analysis script, document unchanged protected files, baselines, OOS definitions, paired keys, hardware and timing. Preserve a distinct archived v4 comparator. No changes to the blind split.
2. Replace the model-averaging and attenuation expectations in [the mixture test](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/test_fh_hetkg_v4.py#L218-L265) and [the online curvature test](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/test_fh_hetkg_v4.py#L442-L467). They encode the v4 calculation. A passing implementation test does not validate the statistical information experiment.
3. Add zero-information gain, vanishing-information continuity, exact slope attenuation, slope finite differences, ordinal coarsening, observed-versus-credited learning, plateau followed by an outlier, dense-grid endpoint, nonconcave blocks, and empty-physical-front tests. Require no NaNs, infinities, invalid covariance or silent optimizer failures. A constant outcome stream must not produce certainty about the next failure event. Confirm every scored duration can actually be executed or abandoned under the priced stopping rule.
4. Exhaust small capacity tables against enumeration. The companion example gives A's integer optimum .24 and LP bound .25333. In a two-call B example a first signal reveals a 50% chance that a second observation is worth one unit, otherwise zero. Stopping on the bad signal gives .5/1.5 = 1/3 per expected call versus .5/2 = .25 for a fixed block. A correlated four-site enumeration gives a .3397 true optimum inside the [.3397,.3542] two-cover certificate. These mathematical examples establish no benchmark performance.

### 7.2 Separate predictive error from the effect of changed actions

Generate new **dev-only** chronological traces when unavailable. Log pre-draw site identifier, physical means, $\pi$, violation forecast, branch, predicted location and scale uncertainties, score contributions, proposal source, eligibility, pad, planned duration, delivered duration, audits, rebuilds, $G$, rival rate or displacement, and post-draw change in the same state. Keep a separate comparator trace. Preserve the existing simulator streams, with separate controller and audit streams. Common seeds do not imply common realized outcomes after adaptive actions diverge.

| Mechanism | Held fixed | Discriminating test and rejection rule |
|---|---|---|
| Capacity | Same corrected observation filter, chance law, pool and physical reference | Compare one-opening receding v4, A and B on identical states. Repeat A versus B first with common $h=3$ and the same empty-state policy. A versus A with $h=8$ separates the window. Reject commitment as the explanation if realized certification value and admission do not improve under matched allocation, or benefits vanish on closed-loop runs. |
| Empty reference | Same durations, inference, candidates and parents | Cross physical-only valuation with fresh-only versus in-box repeats, then allow padding for parent generation only. A positive value change caused solely by padding the reward is a defect. Record whether the first eligible site appears sooner and the fraction of terminal fallbacks. |
| Scale | Same saved $(x,y)$ prefixes, frozen geometry and fixed objective forecasts | Compare Hom, v4, linear-only, A and learned-metric B via prequential CDF scores. Separately switch constraint scale only and objective scales only. Reject a scale-only explanation if fixing constraint scale leaves the paired operational gaps or changes mostly the search path. |
| Tail | Same sites, outcomes, scale budget and threshold | Use a two-by-two replay of feedback on/off and spatial field on/off after fixing the attenuation. Also run independent Gauss. Compare pre-outcome event Brier score, calibration near .05 and eligibility flips at common points. If feedback hurts with field off, favor the cut. If the field hurts in both rows, remove it. If neither effect survives matching, reject the inference attribution and test acquisition. |
| Search | Same saved parent sets, collision accounting, signed polish, candidate budget and screen | Compare existing rays to replacing half the local quota with sparse oblique directions. Measure unique valid moves, proposal-to-shortlist-to-sample attrition, and prospective utility. Reject the geometry claim if the fixed-pool improvement disappears after executable screening or fails to improve both operational cases in closed loop. |
| Order | Common paid budget, feasible pairs, scenarios and final decision rule | Estimate $V_{ER},V_{RE},V_0$ at held-out saved states using small exact or bounded scenario experiments. Report unresolved signs. Reject the proposed explanation if positive $D-I$ does not precede useful exploration on the disconnected problem, or negative values do not identify useful early probes on operational instances. |

Do not use already-seen outcomes to declare an unexecuted counterfactual policy successful. Evaluate replay as a prediction diagnostic only. Run the two allocation hypotheses closed loop on **all five** dev seeds for RZDT2 300/500/800, ED and Microgrid 300/500/800, Skewed and Spectral 300/500, and both null budgets. Include Nonlin in the final registered 17-cell evaluation. Compare v5 Full to same-build Gauss, Hom, FixedStage, Unrep, NoBasis and Myopic under the frozen ablation definitions. If a corrected executable Unrep requires different accounting, archive the old row and report the changed arm explicitly. Only new estimators use new runs. Preserve the 510 frozen parent/external comparators where admissible. Do not impute missing method-cells or change denominators after seeing results.

### 7.3 Predeclare decisions

* **A's variance claim fails** if the physical five-seed mean Spectral RMSE exceeds .35 at either budget or exceeds the actual parent .33349832 at 500. A literal .333 target is slightly stronger. Report both and require $\le .333$ at 500 for the literal target. Require strictly better mean HV and utility than matched Hom in all six operational cells for the stronger redesign claim. Report CVR, fallback flags and certified utility alongside. These are additional design targets, not replacements for G3. A strict CVR improvement over a zero-CVR Hom is impossible. Do not infer superiority solely from a positive selection score.
* **The calibration claim fails** if Full does not achieve strictly higher mean HV and lower mean CVR than the same-build honest Gauss on all eight specified cells. Exact ties fail. Score calibration and false exclusions on the same histories as secondary evidence. Checkpoint the 500 runs after 300 draws. Require the exact null HV gap below .01 and CVR at most .01 at both budgets. Count zero joint inversions over the registered 73 ablation comparisons.
* **The allocation claim fails** if any RZDT2 mean does not exceed .92 and each required comparator. To claim the stronger recovery target also require at least .99 at each budget and five out of five two-island recoveries by inspection of evaluator labels, with the first stage of loss reported. At 800 a new mean above .99 alone does not fix the existing ablation inversion. For ED and Microgrid, G1 requires strict utility and CVR improvement and at least equal HV versus both parent and FixedStage at all budgets, plus strictly higher HV and utility and no worse CVR versus every external at 800. A REVIEW is no pass. For scale, ED 800 must clear BoTorch's .617603 HV and .258328 utility as well as the parent's .150794 CVR. Microgrid 800 must at least match parent .01714441 HV, exceed .011413 utility to displayed precision and beat .04 CVR, with stricter same-build requirements if applicable. Use unrounded records for all actual decisions.
* **The lean-speed claim fails** at mean 800 time $\ge150$ s or speedup below 4×. Diagnose timing by component and do not discard slow fallback seeds.
* **Selection rule.** A is the default. B replaces A only if it clears every unchanged gate and A does not, or if both clear and B improves mean operational utility in both problems without losing the recovery and runtime targets. If neither clears, hold both. No cellwise mixtures, no seed exceptions, no blind adjudication. Five pairs are for development, not a confirmatory significance claim. Even five nonzero paired differences in one direction give a minimum two-sided sign-test value of .0625. Freeze the winning SHA, verify receipts and protected-file invariants and obtain both independent reviews before any single blind run.

## Dual-Model Convergence Declaration

| Field | Finding |
|---|---|
| P0-01 | Information-set mismatch and undelivered scale learning invalidate a literal attainable-KG interpretation. |
| P0-02 | Incorrect online slope attenuation and curvature, plus an unprotected precision and fit failure path. |
| P0-03 | G1, G2 and G3 fail. The strict zero-CVR tie is a real barrier. No blind release. |
| P1-01 | Single-opening continuation, endpoint cost distortion, paid duration and padded objective mismatch. |
| P1-02 | Scale identifiability, tilt feedback and spatial shrinkage require matched-history tests. |
| P1-03 | Theorem claims must specify the observation experiment, eligible shortlist, valid pair bounds, growing recovery safeguard and scope of the capacity result. |
| P1-04 | Operational search and v5 runtime remain unverified. |
| P2-01 | Preserve chronological site traces and distinguish audit duplicates, fallback utility and controller-only timing. |
| P2-02 | Keep Ord and Risk01 archived and separate design targets from registered gate calculations. |
| new_direction_proposed | true — A as flagship, B as a controlled stopping challenger |
| disagreement_status | Partial agreement with the local autopsy. Causal exclusivity and universal policy optimality remain unresolved. No independent v5 concurrence claimed. |
| goal_achieved | false — the review is complete, the five-gate method is not established |
| verdict | HOLD_STAGE_2B_CONFIRMATION · PROCEED_V5_DEV_ONLY · KEEP_300_319_SEALED |

