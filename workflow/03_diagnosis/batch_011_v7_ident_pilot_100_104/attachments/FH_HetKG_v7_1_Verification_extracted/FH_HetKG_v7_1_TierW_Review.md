# FH-HetKG v7.1 | Round 11 Tier-W architectural review

**28 December 2026 · Phase 1 identification · Build the corrected single-site controller. Hold the 17-cell panel and confirmation.**

My preferred flagship is **SingleH, analytic Gaussian objective integration and constraint-only stopping**, with a targeted four-bin admission split and a numerically centered Bellman recursion. Use the existing minimax initialization, physical reference, audits, basis contest and terminal reporting. Retire TwoSite. The clean challenger reveals the signs of the first two objective innovations in the same single-site episode. It isolates the value of observing objective information during stopping.

Two findings change my Round 9 recommendation. First, doubling portfolio capacity moves an eight-draw discontinuity without eliminating it. Second, using an unconditional median to decide whether objective information is valuable can discard the very observations that open new regions. I recommend dropping both defaults. A further numerical failure makes a zero-value continuation look profitable against a constant outside value. This has a direct repair that preserves the integer problem.

## 1. Scope, integrity and the scorecard

I compared [the audited build](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/a93ea9ccc45b6f98d9dc8e0296a30083820d5dbb) with [the result commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/edd602c484b704faecabcbca98d22bcb0473a717). Only eight dossier/result files changed. The diff since 5865618 contains no edits to the protected trees. Both attachments are byte-identical to the pinned files. All 64 manifest file hashes matched, including the six Python files whose combined SHA-256 is `c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51`.

I independently obtained **69/69 tests passing** on Linux, Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0, with one external pytest plugin deprecation warning. The first partial checkout lacked the older cluster manifest. Fetching the original file at the same commit resolved that setup failure without code changes. The [merge certificate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/hpc_summary/MERGE_CERT_v7_ident.json) reports 360 valid runs and 24 valid receipts. I verified the Cartesian manifest, source binding and 126 published rows. The eight v7 methods and six frozen methods fill those rows. The dossier's v6 comparison lines are additional context. The private raw HPC trajectories and receipts were unavailable for independent re-merging. Do not equate the local replays with the historical trajectories.

The [final independent audit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/workflow/03_diagnosis/batch_010_fh_hetkg_v7_stopping_build/02_codex_audit_final.md) retained P0-B, and the [PI decision](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/workflow/03_diagnosis/batch_010_fh_hetkg_v7_stopping_build/04_triage_decision.md) downgraded its three residual cases to P1-E for identification. Record an effective PI development pass after triage. These are still real threshold crossings. G1–G4 are withheld and G5 is pending in Phase 1.

### What actually improved

| Comparison, nine cells | Higher HV | Higher utility | Lower CVR | Higher HV and utility | All three strictly better |
|---|---:|---:|---:|---:|---:|
| SingleH versus Full | 7 | 4 | 2 | 4 | 2 |
| SingleH versus SHetKG | 2 | 2 | 6 | 1 | 1 |
| Full versus SHetKG | 1 | 1 | 6 | 0 | 0 |

SingleH's Microgrid 300 mean HV of .018292 is 3.22 times the parent's .005679. It has zero CVR and one fallback. Certified utility is about .0110 versus ordinary .01224. Microgrid 800 is an HV win, .017840 versus .017144, with **worse CVR** (.100 versus .040) and **lower utility** (.010758 versus .011413). The registered operational comparison fails. The claim that Full beats Gauss on both metrics at Microgrid 800 also fails, with CVR .4182 versus .4000. The four cited synthetic Gauss wins are HV wins. Skewed is a shifted exponential constraint, and at 500 Gauss has CVR about .071 versus .017 for Full. The RZDT2 Full CSV sequential repeat counts are 239.0 and 717.8 at 300 and 800. The dossier quotes 219.6 and 679.4 for its episode analysis. Distinguish calls inside replication jobs from extra draws on newly opened jobs, include paid audit repeats, and separate local from HPC trajectories before using either series to infer a causal effect.

## 2. RC-1 is material but the blackout is narrower than stated

The [pinned table builder](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L785) uses the all-coordinate guard at line 801, the median guard at 806 and frozen means at 822. The dossier's line numbers point into a different revision. Both guards do disable the ordinary objective partition. In particular, zero observation noise and zero epistemic variance have opposite implications at a new site. A noiseless but unknown coordinate is completely resolved by paying for the first draw.

There are three qualifications.

1. [The refinement](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L754) can restore objective information when no positive joint option exists. Its coarse one-draw target test includes a point-mass branch. ED has zero ordinary objective partitions, yet some entry rows do move. A site with a positive baseline option can escape refinement and lose all additional objective resolution.
2. The median test applies to a weighted lattice of nine latent objective atoms and 16 noise pairs. It is a median of approximate **raw reading** improvement, not the probability that a posterior objective mean improves after an arbitrary duration. Even a genuinely zero median need not imply zero expected improvement.
3. Inspect finite `log_G`, strict area, the reachable admission factor and positive-probability support separately. `G == 0` may mean underflow. If all useful jobs tie at mathematical zero, the [optimizer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/optimizer_v7.py#L479) buys a fresh uniform site. Repeated boundary sampling requires a surviving positive or numerically favored incumbent, a bad order, or a later change of state. All-zero entry rows are insufficient to explain it.

### First-decision reproduction

I regenerated the full two-job menus for five development seeds on four cases before paying for the first discretionary decision. Full and the two analytic alternatives use the **same candidate identities** in this test. The last three columns count sites with at least one finite log gain.

| Case | Menu sites over five pilots | v7 | Analytic objectives, safe terciles only | Analytic objectives, targeted constraint split |
|---|---:|---:|---:|---:|
| RZDT2 300 | 107 | 101 | 104 | 107 |
| ED 300 | 119 | 117 | 117 | 119 |
| Microgrid 300 | 117 | 116 | 97 | 117 |
| Null 500 | 130 | 130 | 130 | 130 |
| **Total** | **473** | **464** | **448** | **473** |

Of 119 ED rows, 115 used constraint-only partitions and four entry refinements changed objective means. At RZDT2 101, the 23-site menu contained 18 ordinary objective and five entry rows. Nineteen had positive floating gains and 20 had finite log gains. None of the five local RZDT2 prefixes reproduced a wholly zero menu. This does not invalidate a different machine's trace. It does invalidate treating the blanket claim as a code identity.

**Do not delete the entry logic when switching to 1B.** Microgrid 101 alone went from 21/22 positive-log sites to 2/22 with unrefined terciles. Targeted splitting restored 22/22. Finite log gain is a support check. It says nothing about gain magnitude, calibration or final HV.

## 3. The objective experiment

### Option 1B, recommended — condition decisions on constraint counts

Freeze at the review the current objective means $f_k$, latent location variances $v_k$, observation variances $\nu_k$, normalization, feasible frontier and outside jobs. Work in reference-normalized minimization coordinates. Let $\Theta_k\sim N(f_k,v_k)$ and $Y_{ki}\mid\Theta_k\sim N(\Theta_k,\nu_k)$ independently across the two objective coordinates and independently of the local constraint experiment under the **working law**. The unknown objective means are common to the repeated draws. For $t\ge1$,
$$
M_{kt}=f_k+\frac{t v_k}{\nu_k+t v_k}(\bar Y_{kt}-f_k),\qquad
s_k^2(t)=\operatorname{Var}_0(M_{kt})=\frac{t v_k^2}{\nu_k+t v_k}.
$$
Zero $v_k$ gives a known coordinate with zero movement. Positive $v_k$ and zero $\nu_k$ give $s_k(t)=\sqrt{v_k}$ at every positive duration. Set $M_{k0}=f_k$, $s_k(0)=0$. The variance here measures movement of a posterior mean. Neither the remaining posterior variance nor the predictive observation variance is appropriate.

Let
$$
B_k(u,t)=(u-f_k)\Phi((u-f_k)/s_k(t))+s_k(t)\phi((u-f_k)/s_k(t)).
$$
At zero scale use $(u-f_k)_+$. For the strict increasing-x, decreasing-y frozen path with $m$ points set $x_0=-\infty,\ x_{m+1}=1,\ y_0=1$. Let $B_1(-\infty,t)=0$. The mean incremental area against that fixed path is
$$
\bar A(t)=\sum_{i=0}^m
 [B_1(x_{i+1},t)-B_1(x_i,t)] B_2(y_i,t).
$$
This follows by integrating clipped widths and heights strip by strip. With no front, use $B_1(1,t)B_2(1,t)$. There is no padded reference. Observations may support a future in-box mean even when the current predicted mean is outside.

**Paid self-deletion.** If the current path contains site $j$, add the expectation of its exclusive rectangle,
$$
[B_1(x_{j+1},t)-B_1(x_j,t)]
[B_2(y_{j-1},t)-B_2(y_j,t)] .
$$
The [existing shortcut](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L341) subtracts $s_k(t)/\sqrt{2\pi}$ in each coordinate. It is exact because the current center equals the deleted point. If centers differ through projection, sign conditioning or another update, use the full difference or rebuild the path explicitly. Delete by identity, once. For a paid site absent from the path leave the path alone. Deduct the paid site's baseline even when it is absent. Set the baseline of every unopened site to zero. Do not grant utility for reporting an unpurchased site.

The code check covered 640 self-deletions, including mixed zero-noise coordinates, with maximum absolute error $1.11\times10^{-16}$. The identity applies to frozen incremental area. Reselecting the best two-cover path after every realization is a different objective. Overlap among separately valued jobs is another approximation.

### Exactness at a random stopping time

Let $n$ count four frozen constraint bins, $t=|n|$, $r(p)=[p-(1-\beta)]_+/\beta$, $\beta=.25$. Let $\mathcal F_t^c$ contain their history only, plus the initial state. Under the product working law,
$$
E[A_{-j}(M_t)r(\pi(n))\mid\mathcal F_t^c]=\bar A_{-j}(t)r(\pi(n)).
$$
For every bounded $\mathcal F_t^c$-stopping time $T$, multiply by $1\{T=t\}$ and sum over $t$. This proves the stopped identity exactly. Observing the objectives physically causes no bias while the duration rule ignores them. Keep the raw data for filtering and the next review. Outcome-triggered refits, reset events, updated outside prices or objective-based termination break this restricted experiment. Log such interruptions separately.

In the [roadmap](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/workflow/ROADMAP.md#L112), Bellman optimality is **Theorem 3**. Theorem 1 is likelihood compression and a separate confidence result. State this filtration explicitly in both the policy and proof.

### Why operational independence is a working assumption

The [synthetic generator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/benchmarks/synthetic_suite.py#L265) draws independent objective and constraint residuals. The [ED simulator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/engineering_cases/ed_staffing_24.py#L120) obtains the wait objective and p90 from the same queue. The [Microgrid simulator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L129) obtains all three outputs from the same operating day. The five actual minimax prefixes yielded 30 within-site replicate differences per operational case.

| Case | Corr(1,2) | Corr(1,3) | Corr(2,3) |
|---|---:|---:|---:|
| ED | Deterministic | Deterministic | .8075 |
| Microgrid | .6554 | .6357 | .5553 |

These are descriptive pooled correlations. They contradict treating physical independence as established. For coupled outputs the correct quantity is $E[A_{-j}(M_t)r(\pi_t)\mid n]$. Even if $\pi_t$ depends only on $n$, the conditional area can depend on the composition of $n$. With exchangeable draws and a symmetric terminal statistic one may preintegrate this conditional reward for each count without changing the Bellman recursion. That would need a validated joint predictive law. A raw GP refitted after observations does not automatically have this property. Keep the product model explicit, audit its conditional errors on paid data, and avoid claiming distribution-free exactness.

### Four-bin admission split to retain

Start with exceedance and three safe predictive terciles. Reuse the positive calibrated constraint atoms and the log kernels at [constraint_atoms](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L482). For any row with no reachable positive $r(\pi)$, search for a predictive safe cutoff $e$ before execution. With $q_\ell(e)=P_\ell(Y_3\le e)$ and atom feasibility $c_\ell$, test
$$
\log\sum_{c_\ell=1}w_\ell q_\ell(e)^h
-\log\sum_{c_\ell=0}w_\ell q_\ell(e)^h
>\log((1-\beta)/\beta).
$$
Keep a second distinct interior cutoff and make $Y_3\le e$ a union of bins. Rebuild all posterior probabilities, transitions and gains using those fixed raw cutoffs. A qualifying union guarantees at least one qualifying positive-mass subhistory by conditional averaging. No such argument holds for an unqualified cutoff. Heteroscedasticity can make the odds nonmonotone, so search disjoint intervals as in [the existing edge solver](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L719). A finite search is not an infeasibility proof. If no interval qualifies, preserve zero value and log whether the loss came from the atom law, the partition or the physical area.

The integration of objectives is analytic. The constraint law still has finite atoms and four observation categories. Neither the raw constraint Fisher information nor continuous-GP optimality is preserved by discretization. For narrow physical strips use stable positive-part differences and log products. Explicitly test very negative standardized gaps and the zero baseline after deleting a singleton.


## 4. Option 1A and the value of seeing objectives

### A genuine finite joint observation design

If preserving a fully discrete observation experiment is essential, use a conditional reveal for a previously unknown deterministic coordinate at draw one. Freeze $5\times5$ stratified latent objective atoms for stochastic coordinates, including a physical-entry stratum and both tails. Freeze the improvement statistic using the one-draw updated means from the review at every subsequent symbol. Recomputing its cutoff after a prefix generally destroys count sufficiency. Use a five-way partition comprising exceedance, marginal safety, intermediate safety, deep safety with high improvement, and deep safety with low improvement. Compute a conditional median within the strictly positive part of the improvement distribution whenever that part has positive mass. At ties split by a declared auxiliary uniform or use an atom-preserving deterministic cut with its exact probabilities. Handle a zero-variance coordinate as a point mass. A deterministic but previously unknown continuous value cannot be learned exactly from one finite symbol. Either reveal and condition on that value separately or state the discrete prior approximation.

Each atom has a normalized categorical likelihood $p_{\ell k}$, giving posterior weights proportional to $w_\ell\prod_k p_{\ell k}^{n_k}$. Calculate the corresponding posterior mean utility on every state, and use the actual same map in execution. This gives exact Bellman optimization on the discretized model with $\binom{13}{5}=1287$ states, 2.60 times the four-bin count. The objective split still competes with constraint resolution. A five-by-five grid cannot by itself ensure a nonzero payable action or a one-draw optimum. For a score $S$, binning retains $\operatorname{Var}(E[S\mid Z])=I_{\rm raw}-E[\operatorname{Var}(S\mid Z)]$. Exact preservation of continuous Fisher information requires the score to be measurable with respect to the bins.

### The preferred challenger, 1A-sign

For a cleaner comparison with 1B, keep exactly the same four constraint bins and all static gain curves. Observe only the signs of both first-draw objective innovations in addition to the constraint counts. This is a **single-site** policy with a four-valued first mark. It avoids quantizing the objective distribution and changes only the information available for stopping. With independent Gaussian objectives there are at most four count recursions. A known objective contributes no informative sign. For a new noiseless coordinate its first reading determines the actual mean. The sign policy intentionally uses only its sign during stopping, then assimilates the full value.

For one coordinate let $Z=(M_t-f)/s_t$, $U$ be the standardized first reading and $\rho=s_1/s_t$. They are standard bivariate normal under the frozen law. For gap $g=u-f$, $d=g/s_t$, $b=\sqrt{1-\rho^2}$ and $k=\rho/b$, the lower-sign conditional positive part is
$$
B^-(u,t)=2\{g[\Phi(d)/2+T_{\rm Owen}(d,k)]
+s_t[\phi(d)\Phi(-kd)+\rho\phi(0)\Phi(d/b)]\}.
$$
This follows by integrating $(g-s_tz)\phi(z)\Phi(-kz)$ up to $d$. Use $B^+=2B-B^-$ and the exact limit with truncated endpoint $\min(d,0)$ at $\rho=1$. Use the conditional positive parts for **both endpoints** of every strip, including the exclusive self rectangle. At a fixed duration averaging signs recovers 1B exactly. Average the four branchwise optimal values after maximizing within each branch. The code checks the univariate formula against integration to $6.67\times10^{-16}$. In production calculate tiny complements directly where subtraction loses relative precision.

### Objective-dependent stopping can be strictly valuable

For the same frozen experiment and action sets, $V_{\rm joint}\ge V_{\rm sign}\ge V_c$ because a richer decision maker can ignore extra information. This follows by policy inclusion or conditional Jensen for the maximum. The inequality can be strict even when objectives and constraints are genuinely independent. Here is a two-call witness.

- Prior feasibility is .5. Conditional constraint probabilities are $(.025,.225,.375,.375)$ for feasible and $(.075,.675,.125,.125)$ for infeasible. The last two bins are favorable. After one favorable reading $\pi=.75$ and after two it is .90.
- A previously unknown noiseless $f_1\sim N(1,1)$ is observed on draw one, $f_2=0$. The physical area is $(-Z)_+$ with $Z=f_1-1$. The rival pays .20 for one call. Upon a favorable first constraint reading the mean next certification factor is .375.
- Constraint-only continuation has value $.375/\sqrt{2\pi}=.14960$, so stopping pays more. With a favorable objective sign, continuation has value $.375\sqrt{2/\pi}=.29921$. With the complete reading it is optimal to continue when $.375(-Z)_+>.20$.

The three exact root values, rounded for display, are **.200000, .224802 and .235195** respectively. Thus the conditional expectation in 1B is exact for its filtration and loses option value relative to a richer policy. No assertion of strict empirical superiority follows in either direction.

### Forty additional paired local development diagnostics

I ran both variants on all five development seeds for the following four cells. The only intended policy difference was first-sign visibility. Both use SingleH, the original v7 surrogate, original integer solver, ordinary safe terciles and the same analytic objective model. These tests deliberately precede the targeted constraint repair, solver centering, regularized tilt and kernel changes. They measure the filtration question separately. Both optimize locally without changing the pinned repository.

| Cell | 1B HV | 1A-sign HV | 1B / sign CVR | 1B / sign utility | 1B / sign fallbacks | 1B HV wins |
|---|---:|---:|---|---|---|---:|
| ED 300 | .29001 | .31949 | .040 / .210 | .11381 / .09813 | 0 / 2 | 3/5 |
| Microgrid 300 | .00692 | .00972 | .400 / .200 | .00002 / −.00241 | 3 / 2 | 2/5 |
| RZDT2 300 | .81473 | .65081 | 0 / 0 | .44104 / .35231 | 0 / 0 | 4/5 |
| Null 500 | .94127 | .95733 | .00769 / 0 | .51451 / .52908 | 0 / 0 | 1/5 |

For ED and Microgrid the existing evaluator used 1,000 paired development OOS days per distinct returned design after each search, 57,000 day-design evaluations in total. No evaluation labels entered allocation. Certified ED utility was .11381/.06893, Microgrid .00194/.00560. The sign implementation defers to the common constraint-only treatment on rare scaled or floating-underflow tables, recorded on 12 RZDT2 and six ED episodes. Across these diagnostics there were three ED rebuild interruptions and zero support failures. Neither implementation is the final proposed v7.1. These small adaptive development samples have no independent confirmation status.

Two implications are substantive. First, the extra information is not universally beneficial through the actual replanning process. Second, **1B alone still over-replicates**. On RZDT2 its average sequential repeats were 233.4 and one seed still spent 152 discretionary calls on a single coordinate. On the matched SingleH Gaussian-only Null 180 seed-100 test, sequential repeats fell from 76 to 58 with analytic objectives. That is far from the v6 four-repeat observation in the dossier. The historical comparison changed the surrogate, screen and controller together.

## 5. RC-2 — keep the integer portfolio and fix the numerical decision

### Capacity and menu are distinct interventions

[The time window](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/optimizer_v7.py#L459) is clipped by budget, audit or basis lock. At full length $h=8$, a rival paying only at eight implies $F_{-j}(15)=\cdots=F_{-j}(8)=G_8$. It also implies $F_{-j}(7)=\cdots=F_{-j}(0)=0$. Both horizons have zero incremental price after the first purchase. At $H=8$ the full rival is displaced immediately. This can change the root choice even when all continuation prices are identical. A log transform preserves plateaus. [The log DP](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L977) is activated only for finite log gain with zero floating gain. A small nonzero printed $Q$ does not establish that branch.

[Menu construction](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L434) also retains the best $H+2$ per duration before protected additions. Thus Full versus SingleH changes 18 to 10 provisional candidates per duration at full capacity. The following passive local replays first change $H$ on identical tables, then change the menu. Denominators are eligible visits with $H>h$ after excluding exploration ties.

| B300, seed 101 | Visits | Full outside flat | SingleH flat for same chosen site | Changed site from horizon alone | Additional change when menu shrinks | Commit site differs from Full |
|---|---:|---:|---:|---:|---:|---:|
| Microgrid | 74 | 16 | 37 | 23 | 16 | 21 |
| RZDT2 | 40 | 0 | 0 | 16 | 3 | 24 |

These are counterfactual choices at visited histories, not additive effects on HV. In 35 full-length Microgrid windows, 16 had a positive constant outside curve and the same 16 had a zero constant under SingleH. A change of additive constant cannot by itself change an exact conditional decision.

### A newly reproduced failure in the stopping computation

[The v7 Bellman code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L943) propagates the entire outside value through each weighted sum. On Microgrid 101 I counted **56 continued prefixes across 17 episodes for which every reachable local reward was zero**, including the log representation. There were 252 discretionary draws in 172 episodes. At step 158, after the first observation the computed stop and continue values were
$$
1.5279364861553777\times10^{-35},\qquad
1.5279364861553787\times10^{-35}.
$$
The transition sum was 1.0000000000000002. The true incremental benefit was exactly zero. The same history produces a stop under centering. Those 56 prefixes are not 56 guaranteed savings on an alternative rollout. They are decisions with an objectively wrong tie resolution in that visited tree. The analogous RZDT2 replay had zero such discrepancies.

A separate two-job example in the archive has an uninformative paid incumbent with no possible reward and a rival paying only at eight. At $H=16$ both root choices have identical mathematical value. Four units in the last place favor the uninformative job. v7 then continues after all four observations. This demonstrates why a tiny LP gap does not diagnose wasted paid calls.

### Exact repair and stable gain calculation

Use $h=H=\min(8,\text{calls to next hard boundary})$ as the default. Freeze candidate identities independently of $H$ for the horizon test. Define $L(n)=\bar A_{-j}(|n|)r(\pi(n))$ and $L_0$ as the paid baseline described above. With at most one duration per job and free slack,
$$
F_i(c)=\max_{0\le b\le\min(c,h)}\{G_i(b)+F_{i-1}(c-b)\},\qquad
G_j(b)=E L(n_b)-L_0,\quad G_j(0)=0.
$$
Set $c=H-t$ and $\delta_j(t)=F_{-j}(c)-F_{-j}(c-1)$. Subtract the outside constant and add back the baseline before recursing,
$$
W_j(n)=\max\{L(n),\,\sum_k P_k(n) W_j(n+e_k)-\delta_j(t)\},
\quad W_j(n_h)=L(n_h),
$$
$$
Q_j=F_{-j}(H-1)+\sum_kP_k(0)W_j(e_k)-L_0 .
$$
Stop on equality. If every reachable descendant has zero reward, stop without propagating any outside value. Use the forward probabilities from the same bin experiment. In log coordinates compare $\log E W_{\rm child}$ with $\operatorname{logaddexp}(\log L,\log\delta)$. If continuing, use stable log subtraction for $EW-\delta$. Reconstruct the two maximizing portfolio sums with compensated or higher-precision arithmetic when their difference is unresolved. Exact equality of two rounded logs alone cannot exclude a small positive marginal price.

For nearly known incumbents, compute static values without subtracting almost equal large numbers. For $p_0=\pi(0)$, $a=1-\beta$ and $\bar A_b=\bar A_{-j}(b)$, a paid row satisfies
$$
G_j(b)=(\bar A_b-\bar A_0)r(p_0)+\bar A_b \Delta r_b,\qquad
\Delta r_b=\frac1\beta
\begin{cases}
 E[(a-\pi_b)_+],&p_0\ge a,\\
 E[(\pi_b-a)_+],&p_0<a .
\end{cases}
$$
This is the posterior martingale identity. Compute it only if the prior and transitions agree, including the root calibration. With a nonmartingale posterior log the discrepancy and use the direct expectation. Under the independent working model, $\bar A_b$ is nondecreasing by separate convexity and independent Gaussian martingale increments. The same decomposition applies conditionally to obtain the one-step increment $d(n)=E[L(n+e_k)\mid n]-L(n)$. A still more stable implementation computes the continuation surplus
$$
C(n)=\left[d(n)+\sum_kP_k(n) C(n+e_k)-\delta_j(t)\right]_+,\quad C(n_h)=0 .
$$
At the root compare $G_j(1)+E C(e_k)-[F_{\rm all}(H)-F_{-j}(H-1)]$ relative to the common static optimum. Resolve uncertain comparisons by refinement. On actual ties use largest deletion loss $F_{\rm all}(H)-F_{-j}(H)$ then the fixed site key. This aligns with Commit. No artificial per-call tariff is needed.

### Why 141 calls need not disappear

A boundary site with noisy observations can have posterior mean movement of order $1/n$ for a fixed additional block. At a physical or admission kink its option value may decay only at first order, while an unseen site's entry value can be exponentially small. Paying the same site also resets the horizon and the frozen frontier after each episode. A positive fresh value alone does not guarantee selection. Check that a paid site uses **its current posterior** $v$, never its original prior again. With fixed known noise, $v=(v_{\rm prior}^{-1}+n/\nu)^{-1}$ already reflects the past. Subtract baseline once and log the objective increment, chance increment, continuation surplus, best excluded opening and deletion price. Compare with a second episode priced at the previous state. This separates true concentration from stale variance, a missed proposal, objective information lost to binning and numerical ties.

Commit first optimizes a static multiple-choice portfolio, selects the funded job with the largest deletion loss, executes that block and replans. It does not implement all funded jobs permanently. On RZDT2 800 Commit's 711.8 repeats are close to Full's 717.8. ED Commit uses 535.6 versus 375.8. Placement, uninterrupted certification, root ordering and the induced sequence of future fits can matter more than volume. The reported coverage counts support that mechanism but cannot apportion the .9913/.5390 outcomes. Because Commit can return zero CVR, requiring a strict CVR improvement over it in every cell would be impossible. Keep the original gates and report strict HV and utility comparisons separately.

### Exact Bellman claim and LP scope

The fixed, conditionally iid categorical likelihood makes counts sufficient. Backward induction exhausts stop and continue at every count. A fixed duration and any one-probe duration choice measurable in the same filtration can be copied. Maximizing over the same menu and including the static benchmark proves weak dominance there. Let $\bar F$ be the exact LP relaxation with concave hulls. Replacing $F$ by $\bar F$ in the **uncentered** recursion bounds every state from above by induction. Taking maxima and probability means is nonexpansive in supremum norm, so
$$
0\le \bar Q_j-Q_j\le\max_c(\bar F_{-j}(c)-F_{-j}(c)).
$$
If computing centered recursions, center the integer and LP recursions separately and restore their respective constants. LP marginal increments need not be greater at each capacity. Use $\max_j\bar Q_j$ including the static LP option for an overall envelope. [v7 reports the selected branch](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L1002). That is valid for that job. A maximum of upper bounds can be larger. No bound here certifies omitted jobs, true objective dependence or raw-GP rollout regret.

Using LP prices to choose actions is an alternative **relaxed** control problem. If tested, evaluate its policy under integer costs and report $\max_j\bar Q_j-V^{\rm policy}_{\rm integer}$. The LP can also saturate. A positive artificial slope or fixed tax changes the scientific problem. I would retain the LP for diagnosis and a bound only.


### Additional finding | The finite constraint experiment depends on eigenvector signs

At [the nuisance factorization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L496), the three coordinates $W=(h,a,\kappa)$ use an eigenvector factor $U\sqrt{\Lambda}$ multiplied by the fixed 12-column stratification. A Gaussian law is invariant to flipping any column of the factor. The finite collection of joint columns together with its location quantiles is not. Keeping the input covariance exactly $\operatorname{diag}(.05,.30,.05,.04)$, $\mu=-2$, $\tau=0$, $\lambda=.35$, and the same integrated prior $\pi_0=.7315612338$, I changed only a mathematically arbitrary eigenvector sign. All four factorizations reconstruct the same input matrix within $10^{-14}$. This was a one-site synthetic numerical fixture with no simulator calls.

| Signs relative to the default | First exceedance probability | $G(1)$ | $G(8)$ |
|---|---:|---:|---:|
| + + + | .03353449 | .03275885 | .13277292 |
| − + + | .03361060 | .03273910 | .13241130 |
| + − + | .03797676 | .03478474 | .14353455 |
| + + − | .04071131 | .03440565 | .14805596 |

This can change rankings even though all atom calibration tests at the root pass. It identifies a credible source of numerical sensitivity, not the historical cause of any particular HPC path. The witness is `Orientation71.py`.

**Repair for both designs.** Freeze a physical coordinate order. For $\Sigma_{WW}=U\Lambda U^\top$ use the symmetric PSD square root $R=U\sqrt{\Lambda_+}U^\top$ and $\ell=\Sigma_{\mu W}R^\dagger$. Send each fixed standard column $z$ to $W=m_W+Rz$, and give the conditional location mean $m_\mu+\ell z$ and residual variance $\Sigma_{\mu\mu}-\ell\ell^\top$. This preserves the Gaussian covariance before discretization and is invariant to signs and rotations within repeated eigenspaces. Reject materially indefinite covariances. Apply a shared backward-error numerical rank rule for the pseudoinverse, check range consistency, and report near-rank changes. Pair the quantiles deterministically. Repeat the sign test for all eight signs, exact repeated eigenvalues with arbitrary rotations and singular covariance, then recheck admission mass, posterior updates and action margins. This is a small change to the finite experiment, so freeze it in every new arm. It was discovered after the pilot diagnostics and is absent from both local prototypes.


## 6. RC-3 — shrink the proper-score improvement against the deployable alternative

The [selector](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1532) uses clipped `num/den` with tiny-denominator and tiny-weight guards. The [forecast update](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1727) has three distinct models. Write $T_s$ for the full-tilt shadow forecast, $N_s$ for its own Gaussian endpoint and $G_s$ for the separately estimated, currently selected Gaussian model. All are predictable. For grid indicators $I_{sk}=1\{Y_s\le t_k\}$ let $\ell_s(P)=\sum_k w_k(I_{sk}-P_k)^2$. Use each step's then-current grid and weights. Put
$$
\Delta_s=T_s-N_s,\quad d_s=w\odot\Delta_s,\quad
A=\sum_s d_s^\top(I_s-N_s),\quad B=\sum_s d_s^\top\Delta_s,\quad
C=\sum_s[\ell_s(G_s)-\ell_s(N_s)].
$$
The raw selector optimizes $2Ax-Bx^2$ over $[0,1]$. The actual score differential satisfies $D_{\rm tail}=C+2A-B$. Thus $x$ near one and $D_{\rm tail}<0$ are entirely compatible. RZDT2 seed 100 had $2A-B=.14324$ and $C=-.15902$. Weak identification is possible, but the blanket tiny-denominator explanation is unsupported.

### One tuning-free rule to freeze

Use the nested indicator covariance under the conditional null forecast. The exact predictable variance of the **numerator noise under that null** is
$$
V=\sum_s d_s^\top\left[\big(\min(N_{sk},N_{sl})\big)_{kl}-N_sN_s^\top\right]d_s .
$$
The formula uses all cross terms. Compute the quadratic form in linear grid time by cumulative sums in sorted order. If the null is misspecified, this is a model-based variance estimate. Summed squared realized regression residuals with a fitted terminal coefficient do not give the exact predictable variance.

At each rebuild use the positive-part moment scale $(A^2-V)_+/B^2$ and noise scale $V/B^2$. Choose genuine Gaussian for $B=0$, $A\le0$ or $A^2\le V$. Otherwise set
$$
\gamma=1-V/A^2,\quad R=B(\gamma^{-1}-1),\quad x=\min(1,\gamma A/B).
$$
Deploy the normalized tilt law with $\lambda=x$ **only if** $C+2Ax-(B+R)x^2>0$. Choose the actual fitted Gaussian otherwise. This is the exact maximizer and comparison for the stated data-scaled penalized quadratic, with Gaussian preferred on ties. The underlying scoring rule remains proper on the declared grid. The positive part is an empirical-Bayes moment regularizer, with no significance level or finite-sample model-selection guarantee. Adding $V$ directly to $B$ would leave a first-order numerator divided by a second-order quantity when $\Delta$ shrinks. The evidence comparison also protects against a poor shadow location.

Keep the two endpoints of the regression on the same shadow. Separately log prequential loss for the **actually deployed** model. A refitted intermediate law can differ from the shadow mixture used to estimate $x$. Hold its weight fixed inside the next frozen experiment and use the same normalized density, score, admission and observation map. Accumulate the new statistic from the first predictable forecast, independently for the two basis candidates, without updating from held-out labels.

| Passive v7 replay, seed 100 | $B$ in score | $D_{\rm tail}$ | Raw final weight | Proposed weight on same history |
|---|---:|---:|---:|---:|
| RZDT2 300 | .16597 | −.01578 | .9315 | 0 |
| ED 300 | 1.31519 | .24602 | 1 | .9192 |
| Microgrid 300 | .03866 | −.11358 | 0 | 0 |
| Null 500 | .04378 | .01961 | .7642 | 0 |
| Skewed 500 | .16111 | .05514 | .9948 | .8668 |
| Spectral 500 | .43079 | −.10178 | 1 | 0 |

These are terminal counterfactual weights with the original histories fixed. Null had two nonzero intermediate selections. Microgrid does not support a forced $.8$–$1$ on this path. A clamped distribution may contain an atom that a smooth tilt cannot represent. Require a prospective gain in restriction-relevant prediction and decision metrics. A problem-specific floor would compromise the test. Under strong persistent favorable average drift with $A,B$ of order $n$ and $V=O(n)$, the shrinkage vanishes. Under a calibrated null the coefficient can still be positive at finite times, especially with nearly indistinguishable forecasts.


## 7. RC-4 — model endpoints, numerical conditioning and tracked issues

### What went wrong with the diagnosis

[The fit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L351) tries a linear kernel, a Matérn kernel with **all $d$ ARD directions** and an interior mixture with the same ARD directions. It picks the lowest loss among qualified fits. The model named `matern` need not be isotropic. `ard` means the mixture. [The aggregate flag](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1637) counts failed phases, including losing alternatives. The [retry](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L204) uses up to two runs of 55 iterations, or 70 on restart. It centers the objective but moves the kernel's function tolerance from $10^{-10}$ to $10^{-9}$. Neither small function change nor the optimizer's success flag proves a small projected gradient. The supplied ED fractions $57/109$ and $37/109$ equal **52.29% and 33.94%**. The historical logs are needed to settle the denominators.

I captured first-response fits and computed the derivative into the feasible interval by a separate dense solve with the fitted pivots. ED 102 at 300 had three failed mixtures among 16 fits, including both candidate bases in the counts. All three were spectral candidates at $w=10^{-8}$ with a better qualified zero-weight endpoint and inward derivatives from +111.72 to +409.80. RZDT2 101 at 800 had six failed mixtures among 20 fits, also at $10^{-8}$, with derivatives from +332.71 to +1432.41. All 20 selected the ARD Matérn, including 14 with qualified mixtures. A positive inward derivative makes $w=0$ locally appropriate along this direction. It cannot certify global optimality. Reproducing a similar selection with a converged mixture rules out blaming every zero on nonconvergence.

The [ED cost](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/engineering_cases/ed_staffing_24.py#L120) is deterministic but contains $0.15\sum_i |x_{i+1}-x_i|$ with cyclic indexing as well as wages. It is not globally affine. For centered features with left singular vectors $U$ and standardized centered observations $y$, the linear endpoint has residual $r=(I-UU^\top)y$. At jitter $j=10^{-10}$ the loss includes $\|r\|^2/(2j)$. A standardized RSS of 4.4 explains $2.2\times10^{10}$. The five ED prefixes actually yielded RSS .641–1.437 and linear losses $3.20$–$7.18$ billion. No optimizer can make the off-span residual vanish by changing signal amplitude.

### Recommended solver shared by both architectures

1. Keep black-box equality detection for deterministic objectives. No free lookups. Apply rank-revealing centered QR/SVD with the existing numerical rank test. For a noiseless affine model check support by backward error, for instance $\|r\|_2\le \epsilon\,\max(m,d)(\|y\|_2+\|X\|_2\|\hat b\|_2)$ with a documented roundoff bound. With borderline numerical rank, refine the solve. Mark an incompatible exact affine endpoint as outside support, not a failed optimizer. If keeping the common jitter likelihood as the scientific model, retain its exact off-span penalty and flag incompatibility separately. Do not compare a singular subspace density directly with a full-dimensional density.
2. Use a scalar profiled amplitude at the linear endpoint. For positive squared singular values $e_i$ of normalized features and coordinates $p=U^\top y$, minimize $\frac12\sum_i[\log(Ae_i+j)+p_i^2/(Ae_i+j)]+\log^2(A)/18$ plus the fixed terms. At zero jitter on the support the log-amplitude derivative is $\operatorname{rank}(X)/2-\sum_i p_i^2/(2Ae_i)+\log A/9$, strictly increasing. At finite jitter use the true derivative and bounded scalar minimization. Preserve the intercept projection, full residual scale and within-site noise for stochastic fits.
3. Freeze rank and pivots per fit. Warm-start the identified Matérn ARD coordinates. For the interior use signal scale and a **bounded physical** $w$, diagonal scaling by curvature, and safeguarded projected Newton or L-BFGS steps. Center loss changes on restart. For deterministic positive definite models without an additive jitter term, profile the same scalar amplitude using $m-1$ and the projected quadratic form. With jitter use the actual factor derivatives. Reuse endpoint factors for one-sided scores. Do not preclude an improving interior because one endpoint is locally stationary.
4. For covariance $C$, set $P=C^{-1}-C^{-1}\mathbf1(\mathbf1^\top C^{-1}\mathbf1)^{-1}\mathbf1^\top C^{-1}$. At fixed pivots the negative REML derivative is
$$
\partial_w L=\tfrac A2\operatorname{tr}\{[P-(Py)(Py)^\top](K_L-\widetilde K_M)\}.
$$
Include the residual diagonal in $\widetilde K_M$. Explicitly evaluate the inactive component. At zero require $\partial_w L\ge0$, at one require $\partial_w L\le0$ along the relevant inward directions. At one Matérn parameters are unidentified by the likelihood. Use their prior minimizer for first-order penalized stationarity and retain a separate interior start. A logit transform alone multiplies the gradient by $w(1-w)$ and can mask failure. Re-evaluate the original projected residual at $10^{-3}$ including active scale and direction gradients. If a trial lands on a face, re-optimize the face and test it. Preserve honest logging of unqualified interiors, selected-model failures and fixed fallbacks as separate counters.

Work is $O(md^2+d^3)$ for the endpoint QR and approximately $O(mr^2+r^3+mdr)$ per low-rank objective/gradient at rank $r$. Use dense derivatives only in the verifier. A better-conditioned fit can save iterations, but no finite cap guarantees convergence of this nonconvex problem.

### P1-E | Reciprocal analytic admission

The [current partial-tilt code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1296) integrates location and sometimes scale analytically. Also integrate the offset when that direction resolves the step. Let $z=(\mu-\tau)/\sigma$, $\sigma=\exp(T(h)/2)$, $z_\alpha=\Phi^{-1}(\alpha)$ and $b=\exp(\kappa/2)$. For $0<\lambda<1$ condition on $u=(\mu,h,\kappa)$ and set
$$
q=\frac{\alpha-(1-\lambda)\Phi(z)}{\lambda},\quad
m_{a|u}=m_a+\Sigma_{au}\Sigma_{uu}^{+}(u-m_u),\quad
s_{a|u}^2=\Sigma_{aa}-\Sigma_{au}\Sigma_{uu}^{+}\Sigma_{ua}.
$$
The conditional probability of feasibility is zero for $q\le0$, one for $q\ge1$, otherwise
$$
\Phi\!\left(\frac{\Phi^{-1}(q)-z_\alpha-b(z-z_\alpha)-m_{a|u}}{s_{a|u}}\right).
$$
For zero residual variance evaluate the inclusive inequality directly. Use a rank-revealing factor on the Gaussian support, stable tails for $q$ and its complement, and the existing exact endpoint paths. Integrate over $u$ with the actual correlations. Compare directional widths in common units, e.g. $s_{a|u}\lambda\phi(z_T)$ against $(s_{\mu|h,a,\kappa}/\sigma)[(1-\lambda)\phi(z)+\lambda b\phi(z_T)]$ at the crossing, where $z_T=z_\alpha+a+b(z-z_\alpha)$. Choose the better resolved pivot for the whole integral. If successive orders straddle .75, use the other orientation and finally an independently refined integral. Return an unresolved flag on persistent disagreement. Agreement between orders is a numerical check, not an error theorem. A strict `sm < .05*sa` misses a supplied equality case and ignores units.

| Witness | v7 | Analytic offset, 96-point outer rules | Admission changes |
|---|---:|---:|---|
| N | .749998907 | .750001101 | Reject to admit |
| D | .751909404 | .748138298 | Admit to reject |
| P | .750398794 | .749593253 | Admit to reject |

I obtained agreement to $4\times10^{-16}$ among orders 32, 64 and 96 on these diagonal cases. D's absolute discrepancy is .003771. The small quoted range omits it. Repeat the correlated and singular-state tests in the actual build.

### P1-D2 | Validate coordinates and counts together

At [the validator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/runner_v7.py#L181) let $m_0$ be initial distinct sites, $a_f$ be fresh audits, $D$ the set of actually delivered episode coordinates and $N$ reported distinct sites. Require
$$
\max(m_0+a_f,|D|,1+\max \text{paid zero-based site ID})\le N\le m_0+a_f+|D|.
$$
Use the ID term only with contiguous first-visit indexing, and omit it on an empty log. Require nonnegative new counts. For single-site execution validate $N=m_0+a_f+\sum_e1\{\text{open}_e\}$ and sequential repeats $=a_{\rm rep}+\sum_e(b_e-1\{\text{open}_e\})$ with $b_e$ delivered. Count fresh exploration ties as opens. The clean solution records pilot and audit coordinates and delivered IDs, then replays first visits in calendar order, checking the ID-coordinate bijection and each open flag. An interrupted, unpaid second probe creates no site. Mutation tests must defeat inflated as well as deflated counts with otherwise balanced totals.

### P1-A | One more tracked item before claiming Fisher consistency

At fixed episode-start Gaussian cavity $(m,v)$ and $S=\exp T(h)$ let $U=S+bv$. For a fixed $b$-observation Gaussian block, the orthogonal contrasts and sample mean give the log-scale score and Fisher information
$$
s_h=\frac{T'}2\left[\frac{\mathrm{SSE}}{S}-(b-1)+\frac S U\left(\frac{b(\bar y-m)^2}{U}-1\right)\right],\qquad
J_h=\frac{(T')^2}2\left[b-1+(S/U)^2\right].
$$
At $v/S=4$ and $b=8$ the sum of v7 frozen one-step information terms is 2.144100 versus dense 3.499752. Replace the current episode contribution using its fixed start cavity at each prefix, or add only successive differences with consistent linearization. Never accumulate all overlapping block contributions. Keep pre-draw scoring and post-draw fitting in their original order. The fixed-$b$ expectation is not the Fisher information conditional on adaptively stopping at $b$. For an adaptive design use the realized likelihood or the stopped score martingale with its predictable variance. Use the actual normalized tilt scores for non-Gaussian blocks.


A minimal validator fixture in `Auxiliary71.py` has two pilot sites and three delivered opens at distinct new coordinates. The pinned validator accepts 2, 3, 4 or 5 as the total if the other counts are rebalanced. The requested lower bound excludes 2. Replaying IDs and open flags leaves only 5. This tests the validator in isolation and makes no allegation about the actual runs.

## 8. What to build and how to keep the theory honest

### Theorem ledger for either design

| Roadmap result | Exact claim retained | Conditions and tests |
|---|---|---|
| 1. Compression and confidence | Fixed normalized likelihood using $n,\bar y,\mathrm{SSE},E$ with deterministic equality and Gaussian endpoint. The prefix-locked confidence statement remains separate. | Preserve the raw ordered records for tilt re-evaluation and prequential selection. Fit at fixed current $\lambda$ or replay predictable historical weights explicitly. Counts alone cannot reproduce a changing raw likelihood. Confidence requires the original locked features, predictable observations, indicator noise bound $1/2$ and misspecification term. No coverage claim for adaptive empirical-Bayes posteriors. |
| 2. Returned utility | The same physical strip identity and arbitrary-dependence Fréchet two-cover certificate, $O(K_{\rm front}^3)$, remain valid on the declared reporting set. | Preserve the strict box, paid membership, terminal DP, gap for the actual path, and fallback reporting. The local area is an acquisition surrogate. |
| 3. Stopping and deferral | Exact count recursion and branchwise LP bound on each declared frozen experiment. The matched order identity $V_{ER}-V_{RE}=D-I$ survives on a common experiment. | For 1B restrict to the constraint filtration. For 1A use its actual joint categories, or the first mark plus counts for 1A-sign. Keep the same information for comparators. Replanning, record-triggered interrupts and changing menus are outside this dominance statement. Retire the paired-probe controller and its special LP result from the main algorithm. |
| 4. Finite lattice | The original recovery argument and six-term decomposition can be inherited under their hypotheses. | Pay the same full-support square-calendar audits, do not block them, retain the shrinking empirical safeguard and $K_B=\max(48,\lceil\sqrt B\rceil)$. Maintain stationary independent replications, needed separation or tie conditions and original shift term. On a fixed finite lattice infinitely many independent audits give infinitely many observations per site. Fixed-width proposal screening is not a proof of finite-budget efficiency. |

The mathematical target is **optimal single-site stopping against the integer outside portfolio**. Neither design optimizes a fully adaptive multi-site portfolio. Explicitly include the no-probe static option and any required exploration override outside the proof. With $J$ jobs, $L$ constraint atoms, $S=\binom{h+4}{4}$, and front length $m$, 1B costs $O(JL\,4S+Jhm+JHh+JH^2)$ including prefix/suffix deletion convolution and $O(JS+JH)$ storage excluding batched atom workspaces. First-sign visibility shares the expensive likelihoods and multiplies the area and Bellman parts by at most four. The fully joint five-bin alternative requires 1,287 states and up to $25L$ latent atoms per state. Its cost and the interaction of two sources of discretization make it the weaker initial investment.

### B800 timing is mostly a prediction and rebuild problem

The actual published pooled B800 means were **112.03 seconds Full, 118.13 SingleH, 83.61 Commit and 62.60 Gauss**. The earlier build timings did not carry over. SingleH averaged 52.77 s proposal prediction, 44.27 s rebuild, 10.93 s allocation and 9.17 s online filtering. Removing allocation entirely still leaves 107.20 s. Measure optimizer time separately from held-out evaluation, as the runner does.

I implemented two local diagnostic screens in memory for an otherwise identical partial 1B prototype. Both use SingleH, targeted four bins, the score shrinkage above and the centered ordinary-value recursion. Both retain the old log rescue on extreme rows, the old kernel solver, P1-A and P1-E code. Neither implements the full high-precision root and paid-gain repair. Neither is a candidate for release.

- **Fast** orders unvisited proposals by a first-order approximation. Solve $(1-\lambda)\Phi(z_*)+\lambda\Phi(z_\alpha+a+e^{\kappa/2}(z_*-z_\alpha))=\alpha$ at the fitted tilt center. With $u=\sigma z_* T'(h)/2$ use $\hat\pi=\Phi((\tau+\sigma z_*-\mu)/\sqrt{\operatorname{Var}(\mu-uh)})$ with $u$ frozen. Keep the top $h+2$ openings per duration and existing reserves, then recompute v7 admission for every survivor. Retain those openings along with the usual paid menu. This changes the starting points for polish, the ranking and the size of the retained set. It does not replace the admission test on a retained job.
- **Original screen** restores the complete [v7 opening and polish procedure](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/edd602c484b704faecabcbca98d22bcb0473a717/s_hetmoo_2026/s_hetmoo_v7/optimizer_v7.py#L306) and its original joint retention, leaving the rest of the prototype alone. It still screens a finite pool. Calling it exhaustive lattice optimization would be incorrect.

The following are **new local development tests**. Seeds 100 through 104 each had one optimizer process per run and single-threaded math libraries, with other processes sharing the host. The ten fast operational searches were replayed before evaluating the returned sets. All ten decision-path hashes matched. Evaluation used the pinned 1,000-scenario development protocol after optimization. The fast timing sample uses the original optimizer timings. No operational evaluation result entered a decision. The diagnostics use in-memory shims and leave the pinned code unchanged.


| B800, five seeds per cell | Screen | Mean HV | CVR | Utility | Fallbacks | Mean seconds | Maximum seconds |
|---|---|---:|---:|---:|---:|---:|---:|
| ED | Fast | .49915 | .02857 | .21469 | 0 | 64.28 | 89.17 |
| ED | Original | .47999 | .05000 | .19988 | 0 | 97.48 | 163.86 |
| Microgrid | Fast | .008731 | 0 | .005840 | 0 | 55.63 | 61.83 |
| Microgrid | Original | .006334 | .60000 | −.009616 | 3 | 62.71 | 76.91 |
| RZDT2 | Fast | .98934 | .01000 | .53556 | 0 | 21.47 | 24.13 |
| RZDT2 | Original | .81075 | .01250 | .43849 | 0 | 21.36 | 24.52 |

Pooled optimizer times were **47.12 s** and **60.51 s** respectively. The fast procedure stayed below 100 s on 15/15 original timings. With the original screen, ED 102 spent 102.10 seconds in proposal prediction alone. The B800 evaluator used 43,000 and 37,000 operational scenario-design evaluations respectively. Neither arm had a support failure or a rebuild interruption. These are feasibility measurements on this host. No cluster time or gate is certified.

**The additional design risk is proposal selection.** At RZDT2 100 and 103 the original screen produced .56446 and .52282 versus .99095 and .98933. RZDT2 repeats averaged 708.2 and 706.4 respectively. The fast run with the largest single-coordinate discretionary count (316) still achieved .98002. Across the five fast runs final tilt was zero on four RZDT2 seeds and 1 on all ED seeds. Microgrid ended at 1, .7273, 0, 0, 0. These results refute an automatic cure for concentration, and the RZDT2 advantage cannot be assigned to price or shrinkage alone. This comparison changes the screen as a unit. It cannot identify which of polish, admission ranking or separate retention matters most.

**Operational performance is still inadequate.** ED 104 fell to .23616 despite zero CVR. Microgrid had a single admitted site on four fast runs, and 102 produced zero physical HV despite zero CVR. Safety alone does not establish coverage of the trade-off. In the new trace split positive value, proposed, retained, opened, admitted, recommended and OOS in-box stages. Distinguish an OOS front of zero area from a failed admission. This evidence changes my recommendation from a simple allocation fix to a matched test of proposal retention, with strict held-out operational rejection criteria.


### Flagship and pruning contract

I recommend **1B with separate opening retention**, with the fast proposal order as the preregistered starting point. Keep the original paid-site and physical report calculation. Use the current pool and protected additions. Rank openings before they compete against incumbents, freeze $h+2$ per duration plus reserves independently of the portfolio capacity, and evaluate every surviving opening with the full model before it can be purchased. Use the specified integer control, moment shrinkage, endpoint solver, P1 repairs and physical report throughout. Log all omitted paid and opening slots before taking the union. Retire TwoSite. Keep the genuine five-bin design as the second mathematical route, with 1A-sign as the cheaper, cleaner experimental challenge.

The first-order proposal probability is a design approximation. A fixed pool and shortlist are themselves approximations. To preserve the scientific claim, record a bound for **all** omissions, including the fast prescreen, and a matched diagnostic on unscreened pools at pilot, basis lock and terminal review. For an unvisited site define $\bar\pi$ as any certified upper bound on the frozen admission probability, using 1 if necessary. The simple bound is
$$
U_j=\bar A_j(h)\bar\pi_j .
$$
For 1B, $\bar A(t)\le\bar A(h)$, $r(\pi)\le\pi$, and $E[\pi_T]=\pi_0$ for any permitted bounded stopping time. This proves the bound. For a paid row subtract its own baseline under the same model. Omitted jobs contribute at most the sum of the largest $H$ nonnegative bounds. This covers one adaptive first job followed by an outside plan under the frozen, independent, additive model. For more general coupled or sign policies use the original conservative RMS rectangle bound $\prod_k\sqrt{(1-f_k)_+^2+v_k}$ derived by Jensen and Cauchy–Schwarz. Keep pre-pruned identities for this accounting. The prototype's inner menu bound alone does not include its earlier removals.

An inexpensive way to tighten $\bar\pi$ uses $z_T=z_\alpha+a+e^{\kappa/2}(z-z_\alpha)$. The feasible mixture necessarily satisfies both
$$
\Phi(z)\le\alpha/(1-\lambda),\qquad \Phi(z_T)\le\alpha/\lambda
$$
when the corresponding denominator is positive. Bounds above one are vacuous. Use the smaller upper probability of the two marginal events, with conservative integration error. For example, conditional on $(h,\kappa)$ each standardized test is Gaussian, including their correlation with these nuisance variables. The first test only requires $h$. A quadrature estimate without an error enclosure is a ranking device. Use 1 for certification if unresolved. A route to exact screen reproduction uses upper scores to eliminate only jobs provably below the current exact top set at **every** duration after protecting extremes and polish candidates. Refine all ties. This reproduces a stated screen and gives no global optimality claim over the lattice.

Measure separately how much is lost to initial pool generation, polishing, the opening shortlist, joint retention, and final integer choice. A strong two-island result accompanied by a large omitted bound is a reason to run the prespecified control. It is not a certificate. For speed, batch the remaining admission quadratures, cache invariant grids and first-order bounds within each review, share QR and pivots among model faces, and use vectorized count layers. Do not cache posterior quantities across assimilation. A concrete pooled budget is 25 s for proposal prediction, 40 s for rebuilds, 12 s for allocation, 10 s online and 8 s for simulation/reporting and overhead. This totals 95 s with five seconds of headroom. Report all individual runtimes, including any above 100 s.

### A principled next experiment if the operational miss persists

Do not assume weak physical dependence after observing the replicate correlations. A lean nested alternative uses a **joint law conditional on a constraint symbol**. For example, freeze a joint prior indexed by constraint atom $\ell$, objective mean vector $\Theta\mid\ell\sim N(f_\ell,V_\ell)$, and $Y_{1:2}=\Theta+d_k+\epsilon$ given bin $k$, with common Gaussian $\epsilon\sim N(0,R)$ and known conditional residual offsets. For each atom, count likelihoods are unchanged. The adjusted average $\bar Y-\sum_k n_kd_k/t$ has noise $R/t$. Under a common prior $f,V$ independent of $\ell$, subtracting the bin residual offsets restores conditional independence and the same 1B objective formula with the **residual** variance. Distinguish deterministic coordinates and singular noise. With different $f_\ell$ or $V_\ell$, compute the expected area of the actual posterior mean under the finite mixture conditional on $n$, not the area of an oracle that observes $\ell$. This generally needs numerical integration. Factor the conditional area and $r(\pi(n))$ only when the decision law itself uses the count-only $\pi$. A full joint admission law also conditions on the objective observations. Estimate offsets from prequential paid contrasts only, and test forecast residuals and conditional HV error before expanding the model. This is a contingency for falsifying the product approximation. It is excluded from the initial flagship.

## 9. Auditable Phase 1 plan

### Required tests before leasing

1. Assert normalized bin probabilities including point masses and physical ties, positive supported transitions, posterior martingale at every reachable node, constant raw cutoffs and observation replay. Verify that the live filter cannot alter the saved episode mask. On the 20 pinned initial histories inspect all 473 rows. Require a reason for every exact-zero option, including physical zero, infeasible atom support, bin loss or machine underflow. Reaching every site cannot be required on arbitrary inputs.
2. Compare analytic area with independent integration and deletion at the singleton, two endpoints, internal paid member, duplicate coordinates with different identities, dominated paid row and empty front. Test $v=0$, $\nu=0$, both zero and very narrow strips. At fixed duration recover the unsplit expectation by sign averaging within $10^{-11}$ in ordinary scale. Demand high-relative-accuracy log calculations for extreme standardized gaps.
3. Enumerate ordered histories at $h=1,\ldots,8$. At $K_c=4,h=8$ there are 495 counts and 87,381 ordered nodes. The supplied two-horizon check agrees to $2.22\times10^{-16}$. Add rational tests of masks on ties, $H=h$ and $2h$, audit clipping, negative gains and free slack. Verify the objective-information witness, static and one-probe lower bounds, exact MCKP by brute force at small size, and LP gaps with an independent linear solver. Check the selected-job gap and the global envelope separately.
4. Require zero false continues on a zero-reward subtree, invariance to an added outside constant on all reachable continuation capacities, and stop on equality. Exercise all scales including subnormals, log-only gains and tiny differences between two large prices. Compare high precision signs, not just absolute $Q$ errors. Include the two-job witness and reprice the same 56 recorded prefixes. Do not require an alternative rollout to visit the same coordinates.
5. Verify shadow-score identities at every update, nested indicator variance against exact categorical enumeration, $A=B=V=0$, $A^2=V$, ties and clipping. Mutating the next response cannot alter a pre-draw forecast. Verify the Gaussian endpoint exactly, all three P1-E classifications, 15 previous correlated states, covariance ranks 0 through 4 and agreement with an independent integral near .75. Check P1-A for all eight block lengths against dense Gaussian covariance derivatives. Preserve online score order.
6. Check analytic derivatives by centered and one-sided differences with fixed pivots. Include exactly affine noiseless, out-of-span noiseless, nearly rank-deficient and noisy linear examples. Require the correct support result, unchanged interpolation at observed deterministic sites, original KKT residual $\le10^{-3}$ on qualified fits, separate failure counters and zero silent fixed fallbacks. Use a clean same-prefix timing comparison for solver changes.
7. Reconcile all receipts against exact draw order. Mutate balanced distinct-site counts, repeated coordinates, IDs, flags, released capacity, interrupted events, source hash, grid, seed, duplicate records and missing rows. Test a tail-triggered rebuild interrupt. Verify full support and that no scheduled audit or lock is crossed. Standardize thread counts and record BLAS and CPU fingerprints. Compare path hashes first, then the earliest action-margin discrepancy. No changes to the frozen reference, simulators, evaluation, parent or baselines.

### One experimental matrix

Run **9 cells × 8 arms × 5 development seeds = 360** after the source and hypothesis freeze. Every arm inherits identical numerical fixes, kernel solver, prequential accounting, initialization, physical geometry and evaluation unless explicitly varied.

| Arm | Sole planned change from flagship |
|---|---|
| Full | 1B, $K_c=4$, targeted split, centered integer SingleH, separate opening retention, regularized proper-score tilt |
| FirstSign | First objective signs available to stopping, with the same static curves and no rare-row fallback |
| Commit | Execute static deletion-loss job and chosen duration under the same $H$ and tables |
| DoubleH | Double only the outside capacity up to the same hard boundary, holding $h$ and proposals fixed |
| JointScreen | Restore the v7 opening and retention procedure as a complete screen comparison |
| RawTilt | Replace only the shrinkage rule with v7 raw clipping |
| Gauss | Honest Gaussian-only law, no tilted path in its decisions |
| Hom | Honest matched homoscedastic variance law |

Use passive within-history alternatives for targeted versus ordinary terciles, solver faces, exact top-set recall, common-pool polish and opening-versus-paid retention. This avoids adding more adaptive arms. At each checkpoint, report joint outcomes of screen survival, exact positive support, root action and delivered episode. Track left/right coverage from proposal through report only in the evaluator. Do not expose island labels or simulator formulas to the optimizer.

### Targets and falsification

These are development objectives derived from the pooled CSV and roadmap. They are neither forecasts nor a substitute for the exact full-panel tests. Use unrounded frozen scores and paired seed deltas. The five revisited development seeds cannot give a fresh confirmation test.

| Cell | Phase-1 target for the single frozen flagship |
|---|---|
| ED 300 | HV $\ge .52786474$, $U_\beta>.20890349$, CVR $<.37777778$, zero fallbacks |
| ED 800 | HV $>.61760256$, $U_\beta>.25832843$, CVR $<.15079365$, zero fallbacks |
| Microgrid 300 | Preserve SingleH HV $\ge .018291594$, utility $\ge .01223518$, CVR 0, remove its one fallback |
| Microgrid 800 | Preserve HV $\ge .017840402$, utility $>.011412998$, CVR $<.04$, no fallbacks |
| RZDT2 300 | HV $>.93059084$ and above matched Hom, five strict two-island recoveries |
| RZDT2 800 | HV $>.92445765$ and above matched Hom, target $\ge .99$ with 5/5 recovery. Historical Commit .99129426 is the stretch comparison. |
| Skewed 500 | Aim above .9682 HV and .56661 utility, strict HV and CVR wins over matched Gauss |
| Null 500 | Absolute normalized HV gap to Hom $<.01$ and CVR $\le .01$. Also compute the registered gap exactly. |
| Spectral 500 | Physical log-variance RMSE $\le .33$, target HV $\ge .95785$, inspect every basis choice |

For all four operational cells require higher HV and utility than matched Hom, plus the honest strict Gauss comparisons. Report strict wins, ties and reversals separately, including impossible strict improvement when the comparator already has CVR zero. Track certified utility as well as raw $U_\beta$. Check paired HV and utility against the same-build Commit separately. A local value inequality is no substitute for a realized advantage. Report empirical losses even when the LP gap is zero.

Reject the claim that adaptive recourse adds operational value if Commit still wins both operational B800 cells on HV and utility. If FirstSign has higher matched HV and utility without higher CVR across both operational B800 cells, reopen the information restriction for the next development design. If these alternatives beat the flagship, do not splice their winning cells into Full. Reject the shrinkage explanation if calibration and decision quality lose to RawTilt despite more zeros. Reject the screen explanation if conditional retention and action margins are unchanged at identical histories. Reject the global repair if zero-value continuations or budget inconsistencies persist, support failures occur, or pooled B800 wall time reaches 100 seconds. Report the count and context of every interruption.

The later 17-cell panel still needs same-build FixedStage, Unrep, NoBasis and all original comparisons, including 22/22, 0/73, strict 8/8, Null at both budgets and both Spectral thresholds, independent review and G5 receipts. No development result authorizes using seeds 300 through 319. Leave the blind panel sealed.


### Decision record

This is a new design-review severity assessment. P0 here blocks a fresh scientific claim of faithful numerical implementation with the prescribed stop-on-tie policy. The zero-payoff witness can be value-indifferent in the frozen experiment. It changes physical actions and therefore the replanning trajectory. It does not invalidate the merge certificate or imply data contamination.

```yaml
dual_model_convergence:
  review: FH-HetKG-v7.1-Round-11
  P0_count: 1
  P0:
    - "Paid continuation on an exactly zero subtree due to floating cancellation and tie handling"
  P1_count: 8
  P1:
    - "Objective blackout, entry support and restricted product-law scope"
    - "Horizon, menu, screening error and operational shortfalls"
    - "Tilt evidence relative to the separately fitted Gaussian"
    - "Noncanonical eigenvector orientation changes the finite experiment"
    - "Kernel face identification and convergence accounting"
    - "P1-E reciprocal admission and threshold classification"
    - "P1-D2 exact site and delivery reconciliation"
    - "P1-A fixed-cavity Gaussian block information"
  P2_count: 2
  P2:
    - "Correct percentages, line anchors and definitions of repeat counts"
    - "Distinguish selected-job and global LP reports and record path numerics"
  new_direction_proposed: true
  disagreement_status: "Partial agreement on mechanisms. Blanket blackout, strict SingleH pricing and isotropic fallback rejected."
  goal_achieved: false
  verdict: BUILD_V7_1_DEV_ONLY_HOLD_FULL_PANEL_AND_CONFIRMATION
```

