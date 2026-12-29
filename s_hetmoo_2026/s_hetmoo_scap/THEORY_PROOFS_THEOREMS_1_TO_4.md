# SCAP-HetKG for chance-constrained discrete multiobjective simulation

## Estimation, allocation, and finite-budget frontier recovery

A replication pair has two effects. Its mean informs the response surface, and its difference informs the noise variance. The second effect can change which *other* designs are worth reporting. The opportunity cost is the feasible area that could have been discovered by opening new designs. We express both effects in units of terminal coverage. Theorems 1–3 establish the statistical inputs. Proposition 1 prices openings and replications under one budget, and Proposition 2 compares the reoptimized reports after an opening and a revisit of equal cost. Theorem 4 gives a pathwise guarantee for the report, including when its geometry and scores have both been estimated.

## Master symbol table

Both objectives are minimized. A subscript on a function denotes evaluation at the corresponding site unless it indexes a model, output, block, or time explicitly. Hats denote estimates, primes on probabilities denote updates after a plan, and $[a]_+=\max(a,0)$. The tables use the program's field names for stored quantities. The final appendix gives source locations. Quantities identified as analytical enter a proof or describe a reference experiment. The output index $o$ is one-based here and zero-based in Python. The notation is local to each result. In particular $R$ denotes a noise bound in Theorem 1 and a pooled variance in Theorem 2. The innovations $R_j$ in Theorem 3 are scalars, whereas $R_i$ in the coverage analysis denotes a rectangle.

| Symbol | Meaning | Computational counterpart |
|---|---|---|
| $\mathcal X,x,i,o$ | Finite lattice, design, site index, output index in $\{1,2,3\}$ | `prob`, `x_int`, `Archive.index`, output column |
| $N,t,\mathcal H_t$ | Total call budget, calls observed, available history including randomization used for the next decision | `budget`, `t`, optimizer state |
| $b,x_b,r_b,k_b,T_b$ | Block, its site, size, contrast degrees $r_b-1$, within-block sum of squared deviations for one output | `x,r`, `Archive.blocks` |
| $Y_s,G,\mu_o,v_o,\sigma_o$ | One scalar response at call $s$, third response, physical means, variances and standard deviations $\sqrt{v_o}$ | `Y`, third column, simulator law |
| $m,n_i,\bar Y_i,S_i,E_i$ | Distinct paid sites, site count, mean, all-call centered sum of squares, exceedance count | `len(a.n)`, `n,ybar,S,E` |
| $\tau,\alpha,\theta_i,F_i,\mathcal F$ | Physical threshold, tolerated probability, $\Pr(G>\tau\mid x_i)$, indicator $\mathbf1\{\theta_i\le\alpha\}$, feasible sites | `tau_e,alpha`, event, evaluation labels |
| $\Phi,\bar\Phi,\Phi_2,\phi_2,z$ | Standard normal cdf, survival function, bivariate standard normal cdf and density, $\Phi^{-1}(1-\alpha)$ | `ndtr,ndtri` and analytical functions |
| $g_i^{\rm phys},\bar\theta_i,p_i^{\mathrm{post}},\tilde p_i,p_i^{\mathrm{grd}}$ | Physical Gaussian margin $\mu_3+z\sigma_3-\tau$, predictive exceedance, exact posterior feasibility, pre-guard mixture, guarded score | First three analytical, then `p` in `Event._scores` and `Event.predict` |
| $\delta_\mu,\delta_v,\delta_B,\delta_{\rm mc}$ | Error allocations for mean, variance, site events and scenario integration | Analytical, except `guard(delta=.05)` |
| $Q,B,K_0,\Gamma,\gamma,K^\perp$ | Quadrature mass matrix, retained basis, base kernel, constraint Gram matrix, stabilization, residual covariance | Uniform masses on `ref`, `basis,_matern,gram`, $10^{-10}$, stabilized and scaled in `_residual` |
| $K,m_0,d_i,D_v,C_y,P,a$ | Prior covariance, center, $v_i/n_i$ for fixed noise (fitted shared site noise divided by count in prediction), diagonal of these noises, site-mean covariance, precision and precision times centered observations | `kernel,center,d`, `diag(d)`, matrix factored in `_factor`, `P,a` |
| $\bar G_i,g_i,w_i,s_{0,i}^2,m_i,s_i^2$ | Direct constraint mean, bounded GP mean, GP mixture weight, latent variance, working mean and variance | `A.ybar[i,2]`, `gp[:,2]`, `w`, `var[old,2]` before replacement, `mean[old,2]` and updated `var[old,2]` in `MeanModel.predict` |
| $M_0,M$ | Positive semidefinite projection of the latent constraint covariance and its diagonal lift | `R @ R.T` before adding the diagonal and `M` after addition in `Policy.choose` |
| $U,U',s_{\rm out},a_{\rm res},p_B$ | Normalized designs, output scale, residual amplitude, retained basis size including intercept | `normalize,scale,amplitude,B.shape[1]` |
| $s_v,I_v,Z,h_\perp$ | Variance score, expected information, nuisance columns, residualized dictionary column | `score_info,nominate` |
| $A_Q,C_U,\Psi_{jt},K_{jt}$ | Weighted reference basis, reference-weighted query cross-kernel, sampled features and their call-level Gram matrix | `QB`, cross-kernel in `_residual` and analytical ridge comparison |
| $j,\rho_j,\varphi_j,w_j,B_j,r_j,b_j$ | Fixed mean model, assigned mass, feature, coefficient and norm bound, approximation residual and uniform bound | Analytical comparison family |
| $\lambda,R,V_{jt},d_{jt},\check\mu_{jt}$ | Ridge penalty, sub-Gaussian scale, regularized feature Gram matrix, leverage norm, fixed ridge prediction | Analytical comparator for `MeanModel.predict` |
| $\mathcal C,\pi_{\mathcal C},K_{\mathcal C},T_{\mathcal C},\kappa$ | Variance cell, predetermined mass, contrast degrees, contrast total and weight of center | `_leaf`, analytical mass, `K,T` in `_Channel`, two pseudodegrees |
| $R,u_{\mathcal C},m_{\mathcal C},\epsilon_v$ | Pooled root, floored cell average, harmonic center, lower floor | `root` in `Variance.fit`, `u` and return value in `_center`, $\epsilon_v=10^{-12}$ |
| $V_{\max},\ell_{\mathcal C k},\omega_{\mathcal C},\tilde v_{\mathcal C},\mathcal R_{\mathcal C}(x)$ | Variance envelope, log penalty, within-cell oscillation, untruncated cell estimate, error bound | Analytical bounds and `exp(initial)` in `_Channel` |
| $j,k_b,T_b,v_b,K,T,\ell(c)$ | Per-output panel index, degrees, sum of squares, frozen child forecast for each visit, two prefix totals and scale log likelihood ratio | `int(self.tests[o])+1`, `k[idx]`, `t[idx]`, `child[side]`, `K,T` and `lr/2` in `split_gain` |
| $\mathcal S,c,E_{\rm mix},f_{s,k},Z_n(c),Z_n^{\rm mix},\mathcal H_{\rm nom}$ | Scale grid, multiplier, prefix statistic, density of $s\chi^2_k$, likelihood ratio to truth, its mixture and nomination history | `SCALES`, `split_gain` returns $2\log E_{\rm mix}$, likelihood ratios and filtration analytical |
| $d,U_{\rm mode},\tilde\psi,D_k$ | Input dimension, normalized cosine coordinate, leaf-centered linear feature and diagonal block-degree matrix | `dim`, `Variance._map`, `_Channel.units,center,keep`, weights `k` |
| $\tilde\Psi,X_{\rm leaf},X_{\rm smooth}$ | Centered feature matrix and degree-weighted leaf and smooth columns before rank selection | `psi` after centering, analytical multiplication of `X` and `psi` by $D_k^{1/2}$ |
| $\mathcal L_v,\mathbf k,D,\Psi$ | Variance loss, block degrees, cell indicators, retained smooth columns | `contrast`, `k`, first and remaining columns of `X` in `_Channel` |
| $D_b,M_Y,B_D,u_k$ | Pair contrast, response range length, conditional second-moment bound for the contrast, clipping level | `T` for pairs, analytical extensions |
| $\zeta,\psi,\kappa_s,v_{\rm sh},\mu_{\rm sh}$ | Log variance, smooth features, site weight, bounded shared variance and mean | `eta,smooth`, 16, `v` before site blending, `gp` |
| $k_i^{\rm site},\bar D_i,X_v,a_{\mathcal C},b_\psi$ | Site degrees and contrast average, contrast design matrix, cell intercepts, smooth coefficients | `Variance.K`, raw site total divided by positive degrees, `_Channel.design`, `theta` in `contrast` |
| $\hat v_i,\hat\mu_i,\hat\sigma_i$ | Site variance and mean after blending, fitted noise standard deviation | `Variance.predict`, `MeanModel.predict`, square root of site variance |
| $\Pi,r_v,L_v,h_{\rm cell},r_{\rm dim},K_{\rm df},\ell_{\max}$ | Coordinate map, variance approximation residual, Lipschitz constant, cell width, support dimension, total contrast degrees, maximal log penalty | Analytical rate parameters |
| $e_\mu,e_v,s_0$ | Mean and variance error allowances, positive lower bound for standard deviations | Analytical |
| $z_{\rm phys},\hat z,s_{\rm margin}$ | Physical standardized quantile, estimated quantile, spread of a normal margin belief | Analytical sign comparison |
| $\bar\theta_G,\bar\theta_T,p_z,p_q,L_G,L_T,L_{\rm mix}$ | Gaussian and empirical exceedance forecasts, Gaussian and stress design scores, cumulative expert and mixture losses | `tg,tt,pg,pt` in `Event._scores`, `loss[0],loss[1],mix_loss` |
| $m_G,s_G,m,s,V$ | Conditional latent location and spread, their frozen values and a working noise variance draw | Analytical conditional moments, `mu,sd` and `quad` in `Event._scores` |
| $d_{\rm pred},d_*,R_j,M_R,q$ | Predictive scale, floored scale, singleton innovation, innovation count, stress quantile | `d`, `d.clip(1e-6)`, `Event.resid` in sorted order, `len(self.resid)`, `Event.q` |
| $p_a,\hat\theta_{in}$ | Design score at quantile $a$, empirical exceedance rate after $n$ visits | Second return of `gaussian` with `critical=a`, `E/n` in `guard` |
| $l_{\chi s},\mathcal L_{\chi t},w_G,w_T$ | Probability assigned to the observed bit, cumulative product, normalized expert weights | `likelihood`, `exp(-loss)`, `softmax(-loss)` |
| $j_i,w_i^B,b_{in}$ | First-arrival rank, site mass and probability radius at count $n$ | `i+1` in `Event.predict`, `w,b` in `guard` |

| Symbol | Meaning | Computational counterpart |
|---|---|---|
| $f_i,\hat f_i,r_\star,R_i,A_i$ | Scaled true and estimated objective vectors, reference $(1,1)$, anchored rectangle $[f_i,r_\star)$, area | `hv_ref` normalization, `f,geom,area` |
| $L_1,L_2,A$ | Widths and area $L_1L_2$ of an enclosing rectangle | Analytical, includes any negative coordinates |
| $D,S,H(E),\widehat H(E),H^\star$ | Paid archive, report, true and estimated union areas of a set $E$, $H(\mathcal F)$ | `a,sol.indices`, hypervolume |
| $p_i,\beta,c,q_i,U_{\rm cov},W,W^*$ | Current score, risk parameter $1/4$, cutoff $1-\beta$, density $(p_i-c)/\beta$, realized utility, sharp lower expectation and its optimum | `p,beta_risk`, `1-beta`, `q,u_cov,evaluate_sharp_w,solve` |
| $H_F,R_F,\mathcal I(u,F),V_{lr}^{\rm dp}$ | Feasible union area and region, feasible covering set of a target, optimal interval score | `discovery` cells and the imported selector's `inside` |
| $r,\lambda_f,\mu_f,s_f,\mu_g,s_g,\hat\sigma$ | Raw objective reference, scaled simplex direction, objective and constraint predictions and spreads, constraint noise standard deviation | `hv_ref,w`, `model.screen` or `model.predict`, square root of `var.predict(...)[:, 2]` |
| $l,\Delta H(l),h_{\rm scr}$ | Optimistic normalized corner, its incremental hypervolume, standardized feasibility margin | `gain` calls `added_hv`, `margin` in `Policy.choose` |
| $\mathcal D,O_0,O(\mathbf n),H_{\rm rem}$ | Fixed planning slate, paid members, paid members after allocation, discretionary call budget | `X,paid,opened,H` |
| $\mathbf n=(n_i^s,n_i^p)_i,\mathcal B,D_{\rm miss},J$ | Singleton and pair counts, relaxed budget set, expected missed area, convex objective | `n,b` in `Plan.state`, budget in `greedy`, `discovery,Plan.value` |
| $w,\Lambda,\Sigma,h_i,d_i^0,I_{\mathfrak a}$ | Gaussian planning factors, precision, covariance, margin loading and offset, information of action type $\mathfrak a$ | Analytical factor representation of `Plan` |
| $g_i^{\rm pl},g_i^{\rm anc},v_i^g(\mathbf n),z_i^g,\rho_i^g$ | Random planning margin, its anchored mean, posterior margin variance, standardized negative mean, correlation of posterior copies | Affine law, `Plan.g`, `v` in `value`, negative of `z` in `Plan.__init__`, analytical correlation |
| $X_{vi},\hat b_v,V_b,\lambda_i^v$ | Query design row, fitted log-variance coefficients and covariance, site derivative | `X, c.theta, c.cov` and row rescaling in `log_cov` |
| $z_{\rm plan},t_i,D_t,\nu_i$ | Weighted stress coefficient, log-variance tangent, tangent diagonal, positive mean-observation variance | `z` in `choose`, `Plan.t`, analytical diagonal, `Plan.noise` |
| $L,K_g,L^{\rm learn},K_g^{\rm learn},M_{\mathbf n},L_{\mathbf n}$ | Log-variance and margin covariances for discovery, initial covariances for learning, posterior component covariances | `L` passed to `Plan`, `Plan.K`, `Plan.L`, `Plan.K_plan`, `Plan.state` |
| $\mathbf g_J,\xi_{\rm lin}$ | Allocation subgradient and linear optimality gap | `gradient,gap` |
| $\omega_i^g,\lambda_i^g,d_i^{\rm miss},u_i^g$ | Risk weight, derivative weight, missed mass incident to a site, marginal mean-information benefit | `Plan.w` and `w,disc,mean` in `gradient` |
| $\pi,a_{\rm pre},b_{\rm suf},r(a),d(a)$ | Funded plan, fixed prefix, common suffix, block cost and prior paid flag | `plan`, `[first]` or `[alt]`, empty suffix for Immediate or `plan[1:]` for Horizon, `1 + a // m`, `paid[a % m]` with `m = Plan.m` |
| $\mathbf a,H_{\mathbf a},R_{\mathbf a},C_{\mathbf a},\Sigma_{\mathbf a},K_{g,\mathbf a}$ | Evaluated plan, observation matrix, error and observation covariances, final factor and margin covariances | `actions`, analytical observation law, `post` for final margin covariance |
| $H',W_t^*,\mathrm{KG},L_{\rm mc}$ | Evaluated cost, common paid-slate baseline, expected optimized increment, scenario count | Cost of first block for Immediate or of full plan for Horizon, `incumbent`, average of `Plan.kg`, 32 rows of `normals` |
| $\Delta,\hat\Delta,h_{\rm sw},r_{\rm mc}$ | Expected and sampled advantage, switching tolerance, paired error radius | Analytical expectation, `gains[1] - gains[0]`, $10^{-12}$, analytical bound |
| $K_{\rm menu}, e_{\rm plan},\pi_{bq}^{\rm hit}$ | Number of comparisons, uniform action-value discrepancy, conditional hit lower bound for region $q$ | Analytical comparison and discovery bounds |
| $C,B_{\rm bad},\eta,e,\xi$ | Confident feasible sites, eligible failed sites, confidence tolerance, maximum coordinate error, report optimization error | Analytical sets and errors at `report` |
| $\mathcal Y_F,\mathcal P,\mathcal M,d_{z_f},d_{\min},D_f,\Delta_H$ | Distinct feasible vectors, Pareto subset, omitted vectors, exclusive square side, minimum side, feasible objective diameter, feasible area shortfall | Analytical comparison to `gd_feas,igd_feas,hv` |
| $\tau_N,c_0$ | Coordinate coalescing tolerance and multiplier | `coalesce`, $10^{-4}$ |

## Assumptions

**A1. Sampling and information.** Each visit uses the stationary simulation law of its site. The site and the entire block size are chosen before the first outcome in that block. Conditional on the past and that choice, the replications are independent with the site law and finite second moments. Dependence among outputs of one call is allowed. The randomization and stopping mechanism contribute no unknown response parameters to the likelihood of the observed path. All probability statements concern the sampled law. The threshold satisfies $0<\alpha<1$.

**A2. Mean models.** The quadrature and deterministic feature dictionary are fixed independently of outcomes. Retained columns have full $Q$-rank. The exact Gaussian likelihood and conditional prediction formulas refer to a scalar experiment with ignorable design, a fixed proper Gaussian prior, independent Gaussian replication errors and positive site noise variances, with noiseless channels handled separately. With several outputs the per-channel likelihood is exact as a factor when the joint model separates by channel. Cross-output dependence is allowed for the concentration results. For the frequentist inequality the conditional noise mgf is bounded by $\exp(R^2 u^2/2)$ at every real $u$. For each member of a fixed countable family with $\rho_j>0$, $\sum_j\rho_j\le1$, the scalar physical mean has representation
$$
\mu(x)=\varphi_j(x)^\top w_j+r_j(x),\qquad
\|w_j\|_2\le B_j,\qquad \|r_j\|_\infty\le b_j .
$$
These are separate premises for the likelihood and concentration conclusions.

**A3. Variance information.** For the Gaussian bound, conditional replications are Gaussian with $0\le v(x)\le V_{\max}<\infty$. The candidate cells have positive predetermined masses summing to at most one, covering the raw and normalized cosine coordinates, each candidate cut and path reused on past outcomes, and all singleton sites. A new outcome-dependent map may instead be frozen and evaluated on fresh data with its own allocation. The two pair alternatives below require, respectively, a known bounded response range or a known bound on the conditional second moment of the pair contrast. Correct deterministic declarations are assumed when using exact zero variance. Site blends use bounded working predictions and fixed positive weight. Error allocations are divided among outputs, families and epochs whenever simultaneous claims are made.

**A4. Planning experiment.** Conditional on the current history, the slate and rectangles are fixed, each call is charged once, and a plan is open loop. For the expected-loss statement there is a joint law of the labels and future observations with exact posterior marginals. The Gaussian refinement uses Gaussian factors $w$, fixed affine margins $g_i^{\rm pl}=h_i^\top w+d_i^0$ and labels $F_i=\mathbf1\{g_i^{\rm pl}\le0\}$ under that law. Linear Gaussian observation blocks have deterministic information and positive definite noise covariances. Their errors are mutually independent and independent of $w$. For scenario guarantees the menu and suffix have been fixed before the independent comparison draws. Dependence across alternatives within a draw is permitted.

**A5. Geometry and recovery.** The pathwise result requires a finite archive, positive objective scaling, common lower coordinate bounds for true and estimated corners defining the box up to the reference, and an eligible strict-antichain report within $\xi\ge0$ of the full optimum. Empty rectangles contribute zero. The metric conversion uses a nonempty exact finite feasible front strictly inside the reference corner. For almost-sure recovery also assume $\theta_i\ne\alpha$ at every site, common independent simulation streams across budgets as specified below, divergent full-support mandatory sampling, well-defined optional decisions, no report cap, and $\xi_N\to0$. The pathwise result itself has no sampling or calibration requirement.

## Theorem 1. Reference-orthogonal mean estimation after compression

**Statement.** Under A1–A2 the declared reference identifies a unique trend coefficient, and the exactly conditioned residual has zero projection on every retained basis column. For the fixed scalar Gaussian experiment, the full observation likelihood reduces exactly to site counts, means and centered sums of squares. Given the summaries, dense site inference costs $O(m^3)$ operations and $O(m^2)$ storage. The two-component constraint mixture below gives the working variance by total variance and induces a positive semidefinite diagonal correction for planning. With precision available, all fixed-model leave-one-design-out predictions cost at most $O(m^2)$. Under the concentration premises of A2, with probability at least $1-\delta_\mu$, simultaneously over models, times and test designs,
$$
|\mu(x)-\check\mu_{jt}(x)|
\le b_j+d_{jt}(x)\left[
\sqrt{\lambda}B_j+
R\sqrt{\log\det(I+K_{jt}/\lambda)+2\log(1/(\delta_\mu\rho_j))}
+b_j\sqrt t\right]. \tag{1}
$$
Here $K_{jt}$ is the call-level feature kernel. Any fitted prediction $\hat\mu_t$ satisfies the same inequality with $|\hat\mu_t(x)-\check\mu_{jt}(x)|$ added to the right side.

### Proof

**Reference decomposition.** Use the uniform measure on the multiset of rounded, renormalized Sobol nodes, with 64 nodes below dimension 32 and 128 otherwise. Repeated nodes retain their multiplicities. The raw trend consists of an intercept, centered coordinates and their squares, with up to nine discrete cosine modes replacing coordinates for profiles. Center the nonconstant columns by their reference means and divide the retained right singular directions by their singular values for the matrix scaled by the inverse square root of node count. Keeping singular values above $10^{-10}$ gives $B^\top QB=I$ in exact arithmetic. The intercept-only specification is included. More generally the projection minimizes the $Q$-weighted squared residual and its normal equations give $(B^\top QB)^{-1}B^\top Q\mu$. This identifies the coefficient under the specified reference.

Write $A_Q=QB$ and $\Gamma=A_Q^\top K_0 A_Q$ on the nodes. For a centered Gaussian vector $Z_0$ with covariance $K_0$, subtract $K_0A_Q\Gamma^\dagger A_Q^\top Z_0$. The remainder has covariance
$$
K^\perp=K_0-K_0A_Q\Gamma^\dagger A_Q^\top K_0 .
$$
Indeed, every null vector of $\Gamma$ annihilates $K_0^{1/2}A_Q$ and the matching linear functional of $A_Q^\top Z_0$ has variance zero. Thus $A_Q^\top Z_0$ lies in the range of $\Gamma$ almost surely. The remainder has zero constraint and zero cross-covariance with the constrained vector. Gaussian independence gives the conditional representation, and the covariance is positive semidefinite as a residual covariance. Applying the same subtraction to any joint vector of nodes and queries gives the cross-kernel formula.

The implemented Matérn-$5/2$ projection solves with $\Gamma+\gamma I$, $\gamma=10^{-10}$. For a query set $U$, let $C_U=A_Q^\top K_0({\rm ref},U)$. Before multiplication by amplitude and output scale squared, its projected cross-covariance satisfies exactly
$$
 A_Q^\top K^\perp_\gamma({\rm ref},U)
 =C_U-\Gamma(\Gamma+\gamma I)^{-1}C_U
 =\gamma(\Gamma+\gamma I)^{-1}C_U. \tag{2}
$$
This is conditioning with independent constraint noise of covariance $\gamma I$. The exact zero identity is the unregularized normal-equation case. Adding the proper trend kernel to the scaled residual gives the total $K$. For output scale $s_{\rm out}$, residual amplitude $a_{\rm res}$ and retained rank $p_B$, the implemented sum at queries $U,U'$ is
$$
 K(U,U')=s_{\rm out}^2\{a_{\rm res}^2 K^\perp_\gamma(U,U')+B(U)B(U')^\top/p_B\}.
$$
The retained trend alone is used for inexpensive screening when the full basis is enabled.

**Block aggregation.** For any sample with sum $s_Y$ and sum of squares $q_Y$, expansion about its mean yields
$$
 n\sum_s(Y_s-\mu)^2=(nq_Y-s_Y^2)+(s_Y-n\mu)^2,\qquad nq_Y-s_Y^2=n\,{\rm SSE}.
$$
For two blocks of sizes $n_1,n_2$, means $\bar y^{(1)},\bar y^{(2)}$ and centered sums $S^{(1)},S^{(2)}$, the pooled mean is $\bar y^{(1)}+n_2(\bar y^{(2)}-\bar y^{(1)})/(n_1+n_2)$. Substituting the two raw sums and sums of squares into the first bracket gives
$$
 (n_1+n_2)S^{(12)}=(n_1+n_2)(S^{(1)}+S^{(2)})+n_1n_2(\bar y^{(2)}-\bar y^{(1)})^2.
$$
With an empty initial site the correction vanishes. Centering a new block at its first observation before computing its deviations leaves its centered sum unchanged. The between-block correction enters $S_i$ alone. Only $T_b$ enters the contrast fit.

**Likelihood and prediction.** Within each site apply an orthogonal transformation with first row $\mathbf1^\top/\sqrt{n_i}$. The remaining $n_i-1$ coordinates are independent centered Gaussian contrasts of variance $v_i$ with squared norm $S_i$, independent of the mean coordinate. Integrating the latent Gaussian site means gives $C_y=K+D_v$, $P=C_y^{-1}$ and $a=P(\bar Y-m_0)$. The transformed first coordinates are $\sqrt{n_i}\bar Y_i$, which supplies the count determinant. The negative log likelihood is
$$
\frac12\left\{
m\log(2\pi)+\log\det C_y+(\bar Y-m_0)^\top a+
\sum_i[(n_i-1)\log(2\pi v_i)+S_i/v_i+\log n_i]\right\}. \tag{3}
$$
For a predictable design the sequential likelihood of the realized observations and choices factors into the observation kernels times parameter-free decision factors. After fixing the observed path, grouping these kernels by site gives (3). Conditioning on the final adaptively selected design could change the law. For fixed $v$ the sum is common to candidate kernels, explaining its omission in mean-model selection. A declared noiseless channel uses distinct means and numerical diagonal $10^{-10}$.

At fixed design and parameters, completing the square in coordinate $i$ of the joint mean density gives held-out residual $a_i/P_{ii}$ and predictive observation variance $1/P_{ii}$. Subtract $d_i$ for latent variance in the noisy model. A dense factorization and inversion cost $O(m^3)$, storing $P$ costs $O(m^2)$, and computing $a$ costs $O(m^2)$. The diagonal then yields all deletions in linear time. A single diagonal change $\Delta_d$ at coordinate $i$ updates $P$ by subtracting $\Delta_d P_{\cdot i}P_{i\cdot}/(1+\Delta_d P_{ii})$. For a new cross-column $k_0$ and diagonal $d_0$, extend $P$ by zeros and add $(Pk_0,-1)(Pk_0,-1)^\top/(d_0-k_0^\top Pk_0)$. Both follow by multiplying by the updated covariance. The implementation also permits a full rebuild.

For a query block with cross-covariance $K_{\rm cross}$ to the archive, the same Gaussian residual calculation gives conditional mean $m_0+K_{\rm cross}a$ and covariance $K_{\rm query}-K_{\rm cross}PK_{\rm cross}^\top$, where $K_{\rm query}$ is its prior covariance. At paid noisy sites $KP=I-D_vP$ gives mean $\bar Y-D_va$ and covariance $D_v-D_vPD_v$. These are the GP quantities before mean blending. Deletion holds all parameters fixed. Refitting the kernel or variance partition after removing a site would define a different prediction.

**Working constraint variance.** On a paid, nondeterministic constraint channel, let $\bar G_i$ be the direct mean, $g_i$ the GP mean clipped to $[-10^6,10^6]$, $d_i$ the fitted shared site noise variance (floored at $10^{-12}$) divided by $n_i$, and $s_{0,i}^2=d_i(1-d_iP_{ii})$ the latent GP variance. In a two-component working mixture, the first component has mean and variance $(g_i,s_{0,i}^2)$ with weight $w_i=16/(n_i+16)$. The second has $(\bar G_i,d_i)$ with weight $1-w_i$. The mixture mean is $m_i=w_i g_i+(1-w_i)\bar G_i$. Total variance adds the average conditional variance and the variance of the two conditional means, giving
$$
 s_i^2=w_i s_{0,i}^2+(1-w_i)d_i+w_i(1-w_i)(g_i-\bar G_i)^2 .
$$
The between-component term measures disagreement. This moment describes the working mixture. It supplies neither a frequentist confidence radius nor a sampling variance for an average of dependent estimators. Objective spreads and predictions at new sites use the latent GP formula. Paid deterministic responses use the observed mean with zero spread.

On the slate, symmetrize the fitted constraint covariance and set negative eigenvalues to zero to obtain $M_0$. Write $s_i$ for the returned constraint spread at each site, including new and deterministic sites. The planning covariance is
$$
 M=M_0+\operatorname{diag}\!\left(\big([s_i^2-M_{0,ii}]_++10^{-24}\big)_i\right).
$$
The added quadratic form is a sum of squares with positive coefficients. Thus $M\succeq M_0\succeq0$, with $M_{ii}=\max(M_{0,ii},s_i^2)+10^{-24}$ in exact arithmetic. This construction preserves the projected cross-covariances.

**Variance nomination.** Differentiating the *log* likelihood in $\log v_i$ uses $\partial_i C_y=d_i e_i e_i^\top$ for coordinate vector $e_i$ and $\partial_iP=-P(\partial_i C_y)P$. The score and fixed-design information are
$$
 (s_v)_i=\tfrac12[S_i/v_i-(n_i-1)+d_i(a_i^2-P_{ii})],\qquad
 I_v=\tfrac12[\operatorname{diag}(n_i-1)+D_v(P\circ P)D_v].
$$
Indeed the contrast variance contribution uses $\operatorname{Var}(S_i/v_i)=2(n_i-1)$, and Gaussian fourth moments give $\operatorname{Cov}(a_i^2,a_l^2)=2P_{il}^2$. The two parts are independent in this calculation. The dictionary removes the current nuisance span by $h_\perp=h-Z(Z^\top I_vZ)^\dagger Z^\top I_vh$. The ratio $(h_\perp^\top s_v)^2/(h_\perp^\top I_v h_\perp)$ ranks informative columns with positive denominator. In the implementation (`V21–33, V198–213`), a column score is evaluated only when $h_\perp^\top I_v h_\perp > 10^{-12}$ (otherwise set to zero), each coordinate axis receives the maximum score across its five dictionary columns, only axes with axis-maximum score $> 10^{-14}$ are retained, and at most four axes are nominated per refresh. The split search uses their union with the current axes (`V194–196`). The held-out residual already occurs in the score. No additional observation is created.

**Uniform prediction bound.** On a finite lattice work in the finite span of the features. Stack the chosen rows in $\Psi_{jt}$, so $K_{jt}=\Psi_{jt}\Psi_{jt}^\top$, $V_{jt}=\lambda I+\Psi_{jt}^\top\Psi_{jt}$ for $\lambda>0$, $d_{jt}(x)=\|\varphi_j(x)\|_{V_{jt}^{-1}}$ and $\check\mu_{jt}(x)=\varphi_j(x)^\top V_{jt}^{-1}\Psi_{jt}^\top Y$. Here $\|u\|_{B_0}^2=u^\top B_0u$. The normal equations also compress exactly since $\Psi_{jt}^\top\Psi_{jt}=\sum_i n_i\varphi_j(x_i)\varphi_j(x_i)^\top$ and $\Psi_{jt}^\top Y=\sum_i n_i\bar Y_i\varphi_j(x_i)$. Suppress $j,t$ in the following calculation. For noise vector $\varepsilon$ and fixed vector $u$, predictability and A2 make
$$
 \exp\{u^\top\Psi^\top\varepsilon/R-\tfrac12u^\top\Psi^\top\Psi u\}
$$
a nonnegative supermartingale starting at one. For $R=0$ the noise vanishes almost surely. Otherwise integrate in $u\sim N(0,\lambda^{-1}I)$. Nonnegativity allows conditional integration. Completing the square yields
$$
 \det(I+K_{jt}/\lambda)^{-1/2}
 \exp\{\|\Psi^\top\varepsilon\|_{V_{jt}^{-1}}^2/(2R^2)\},
$$
where the determinant follows from the common nonzero singular values. Stopping at first crossing of $1/(\delta_\mu\rho_j)$ up to an arbitrary finite time bounds its crossing probability by $\delta_\mu\rho_j$. Let the time increase and sum over $j$. This proves the simultaneous noise term in (1).

The coefficient error is $V_{jt}^{-1}(\Psi^\top\varepsilon+\Psi^\top r_j-\lambda w_j)$, with $r_j$ evaluated at the sampled sites. Since $V_{jt}\succeq\lambda I$ and $V_{jt}^{-1/2}\Psi^\top\Psi V_{jt}^{-1/2}\preceq I$, the latter two terms in the $V_{jt}^{-1}$ norm are bounded by $b_j\sqrt t$ and $\sqrt\lambda B_j$. Cauchy–Schwarz at any test point and addition of its residual give (1), with no further union over designs. The triangle inequality gives the fitted-predictor statement, including for data-dependent centering, scales, length scales, noise weights, and blending. $\square$

## Theorem 2. Time-uniform variance estimation from fresh blocks

**Statement.** For each predetermined cell $\mathcal C$ in A3 sum $k_b,T_b$ over the completed contrast blocks in the cell to obtain $k=K_{\mathcal C}$ and $T_{\mathcal C}$. The pooled root is $R=\max(T_{\rm all}/K_{\rm all},\epsilon_v)$ with $\epsilon_v=10^{-12}$, or one when there are no contrasts. For $k>0$ put
$$
 u_{\mathcal C}=\max(T_{\mathcal C}/k,\epsilon_v),\qquad
 m_{\mathcal C}=\frac{2R u_{\mathcal C}}{R+u_{\mathcal C}}.
$$
Use $m_{\mathcal C}=R$ at $k=0$. The center minimizes the sum of the two Gaussian divergences below. With $\kappa=2$ the unclipped estimate satisfies $\lvert\tilde v_{\mathcal C}/u_{\mathcal C}-1\rvert\le 2/(k+2)$ whenever $T_{\mathcal C}/k\ge\epsilon_v$. Define
$$
 \omega_{\mathcal C}=\sup_{u,x\in\mathcal C}|v(u)-v(x)|,\quad
 \ell_{\mathcal C k}=\log\frac{\pi^2 k^2}{3\delta_v\pi_{\mathcal C}},\quad
 \tilde v_{\mathcal C}=\frac{T_{\mathcal C}+\kappa m_{\mathcal C}}{k+\kappa}.
$$
For $\kappa\ge0$, all completed-block times, admissible cells with $k>0$, and $x\in\mathcal C$, simultaneously with probability at least $1-\delta_v$ under A1 and the Gaussian part of A3,
$$
 |\tilde v_{\mathcal C}-v(x)|\le
 \frac{k\omega_{\mathcal C}+2V_{\max}(\sqrt{k\ell_{\mathcal C k}}+\ell_{\mathcal C k})
       +\kappa |m_{\mathcal C}-v(x)|}{k+\kappa}
 =:\mathcal R_{\mathcal C}(x). \tag{4}
$$
The center may be estimated from the same data. In particular the center contribution for route A is $2|m_{\mathcal C}-v(x)|/(k+2)$. For the bounded working variance of **any** of routes A, B and C, a simultaneous bound is
$$
 |v_{\rm sh}(x)-v(x)|\le |v_{\rm sh}(x)-\tilde v_{\mathcal C}|+\mathcal R_{\mathcal C}(x). \tag{5}
$$
One may minimize this right side over supported cells on the same event. The site version below gives the common guarantee even when the shared fit remains biased. Separately, under the conditional Gaussian law the probability of any accepted split of a constant-variance node in one run is at most $.05$ across all three outputs.

### Proof

**The observation and the fit.** The block identity $\sum_s(Y_s-\bar Y_b)^2=\sum_s(Y_s-\mu)^2-r_b(\bar Y_b-\mu)^2$ gives conditional expectation $k_b v(x_b)$. For Gaussian errors orthogonal contrasts give $T_b/v(x_b)\sim\chi^2_{k_b}$ at positive variance. Zero variance gives $T_b=0$. A singleton contributes no contrast. A pair contributes $D_b=(Y_{b1}-Y_{b2})^2/2$. For a shared scenario with correlated endpoints the expected contrast would subtract their covariance.

**Harmonic center.** For $k>0$ let $u=u_{\mathcal C}$. At $a>0$ the divergence $\mathrm{KL}(\mathcal N(0,m)\Vert\mathcal N(0,a))$ equals $(m/a-1-\log(m/a))/2$. In $s=\log m$ the sum for $a=u,R$ has derivative $e^s(1/u+1/R)/2-1$ and strictly positive second derivative $e^s(1/u+1/R)/2$. Its unique minimum occurs at $m=m_{\mathcal C}$. Since $m/u-1=(R-u)/(R+u)$,
$$
 \frac{\tilde v_{\mathcal C}}u-1
 =\frac{2}{k+2}\frac{R-u}{R+u}
 -\frac{k}{k+2}\left(1-\frac{T_{\mathcal C}}{ku}\right).
$$
The second term vanishes off the floor, proving the relative bound. On the floor the display gives the exact correction because only the center uses the floored average. For example, at $T_{\mathcal C}=0$, $R=\epsilon_v$ and $k=6$, the relative error is $3/4$. At $k=0$ the estimate equals $R$.

**Cell and smooth estimators.** Freeze the empirical centers and the features before fitting. Write $X_v=[D,\Psi]$ for cell indicators and smooth rows, $\zeta=X_v(a,b_\psi)$ for fitted log variances. The objective and Hessian are
$$
\begin{aligned}
 \mathcal L_v
 &=\tfrac12\sum_j(k_j\zeta_j+T_j e^{-\zeta_j})
   +\sum_{\mathcal C}(a_{\mathcal C}+m_{\mathcal C}e^{-a_{\mathcal C}})
   +\tfrac12\|b_\psi\|^2,\\
 \nabla^2\mathcal L_v
 &=\tfrac12 X_v^\top\operatorname{diag}(T_j e^{-\zeta_j})X_v
   +\operatorname{diag}\!\left((m_{\mathcal C} e^{-a_{\mathcal C}})_{\mathcal C},I\right)\succ0 .
\end{aligned}
$$
The derivative of the unpenalized block loss with respect to $\zeta_j$ has conditional expectation zero at the true positive variance for any finite-variance law. The Hessian is positive definite even with dependent design columns. Dropping the nonnegative terms $T_j e^{-\zeta_j}/2$ leaves a lower bound
$$
 \sum_{\mathcal C}\big[(1+K_{\mathcal C}/2)a_{\mathcal C}+m_{\mathcal C}e^{-a_{\mathcal C}}\big]
 +\tfrac12\|b_\psi+\Psi^\top\mathbf k/2\|^2-\tfrac18\|\Psi^\top\mathbf k\|^2 ,
$$
where $\mathbf k$ stacks the block degrees. Each intercept term tends to infinity at either end and has a finite lower bound. The quadratic controls every unbounded smooth direction. Thus the loss is coercive and strictly convex, with a unique minimizer. On the compact initial sublevel the Hessian has eigenvalues bounded above and away from zero. Newton directions are bounded there. On the compact set of unit-step segments along these directions the Hessian is bounded too. Taylor expansion therefore guarantees Armijo acceptance after a uniformly bounded number of halvings, with decrease at least a fixed positive multiple of the squared gradient norm. With unrestricted iterations in exact arithmetic the gradient tends to zero and uniqueness gives convergence. The program uses a finite tolerance, at most 50 Newton iterations and 40 step trials per iteration.

* **A.** Without smooth columns the intercept equation gives $\exp(a_{\mathcal C})=(T_{\mathcal C}+2m_{\mathcal C})/(k+2)$. The working inverse-gamma density is proportional to $v^{-a-1}\exp(-b/v)$ with shape $a=1+(k+2)/2$ and scale $b=(T_{\mathcal C}+2m_{\mathcal C})/2$. Integration gives mean $b/(a-1)=\tilde v_{\mathcal C}$. The two pseudodegrees express empirical shrinkage.
* **B.** A single intercept uses the pooled center. Selected axes provide linear columns and twelve fixed-anchor Matérn features when available. The inverse Hessian supplies a local Gaussian covariance.
* **C.** On at most four active axes, use linear features $\psi=\sqrt{12}(U-.5)$ for a normalized box coordinate and $\psi=\sqrt{12d}(U_{\rm mode}-.5)$ for a cosine coordinate. The latter is $.5$ plus an orthonormal discrete cosine transform (DCT) coefficient of $U-.5$ divided by $\sqrt d$, with up to nine modes available on profiles. Independent continuous uniform box coordinates have covariance $I/12$. Orthonormality gives mode variance $1/(12d)$ after division by $\sqrt d$, so each standardized feature has variance one under this reference.

For C, subtract $\sum_{j\in\mathcal C}k_j\psi_j/K_{\mathcal C}$ from each feature row in its leaf $\mathcal C$. With $D_k=\operatorname{diag}(\mathbf k)$, the resulting rows $\tilde\psi_j$ satisfy $D^\top D_k\tilde\Psi=0$. Equivalently the degree-weighted columns $X_{\rm leaf}=D_k^{1/2}D$ and $X_{\rm smooth}=D_k^{1/2}\tilde\Psi$ satisfy $X_{\rm leaf}^{\top}X_{\rm smooth}=0$. For equal degrees this holds for the unweighted columns as well. Pivoted QR keeps the independent centered columns (absolute diagonal threshold $10^{-10}$), preserving orthogonality. The retained columns form $\Psi$ in the strictly convex objective above. Query rows use the fitted leaf centers and column selection. The slopes are shared across leaves. All routes use an inverse-gamma law of shape two and scale one before the first contrast.

**Forward split test.** Routes A and C may split a noisy channel. At a refresh, search leaves of depth less than two on the union of the active and newly nominated axes, using cuts $.25,.5,.75$. Each child needs at least six contrast degrees from at least two distinct sites. The largest positive improvement in the fitted Gaussian contrast log likelihood, using the harmonic estimates for parent and children, nominates one split. The node, axis, cut and positive child forecasts are then frozen. The tree for that output stays fixed during the panel.

Use only subsequent completed contrast blocks in the nominated node. For each such block $b$ let $v_b$ be its frozen side forecast. At a prefix with $K=\sum_b k_b$, $T=\sum_b T_b>0$, use the seven scales $\mathcal S=\{4^h:h=-3,-2,\ldots,3\}$. The implementation evaluates
$$
\begin{aligned}
 \ell(c)&=\tfrac12\left[K\{1+\log(T/K)-\log c\}
                  -\sum_b k_b\log v_b-\sum_b T_b/(cv_b)\right],\\
 2\log E_{\rm mix}&=2\left[\operatorname{logsumexp}_{c\in\mathcal S}\ell(c)-\log 7\right].
\end{aligned}
$$
Set $E_{\rm mix}=0$ at zero total. For panel $j$ of this output, starting at one, accept at the first prefix with observations on both sides and $2\log E_{\rm mix}>2\log(3j(j+1)/.05)$. Include the entire first block bringing $K$ to at least 16, even on overshoot. Absent a crossing, the panel expires at that block. Crossing or expiry increments the panel count once and clears the pending test. Refreshing on unchanged observations cannot spend again, since a new nomination starts after all existing contrasts.

Condition on the history $\mathcal H_{\rm nom}$ at nomination. Under a common positive Gaussian variance $s$ on the node, the conditional density of the block sum of squares is
$$
 f_{s,k}(t)=\frac{t^{k/2-1}\exp[-t/(2s)]}{(2s)^{k/2}\Gamma(k/2)},\qquad t>0.
$$
For a fixed $c$, take the product $Z_n(c)$ of $f_{cv_b,k_b}(T_b)/f_{s,k_b}(T_b)$ through the next $n$ completed blocks, using factor one outside the panel, for singletons and after termination. Membership, side and block size are predictable. The conditional expectation of each ratio is the integral of its numerator density, hence one. This proves the martingale property even when sites are chosen adaptively using earlier contrasts. The proper mixture $Z_n^{\rm mix}=7^{-1}\sum_{c\in\mathcal S}Z_n(c)$ is a nonnegative martingale starting at one.

For every prefix with $T>0$, the likelihood of a common variance is maximized at $T/K$ by differentiation. Dividing each numerator by this maximized likelihood gives $\exp\{\ell(c)\}$. Consequently $E_{\rm mix}\le Z_n^{\rm mix}$ pointwise at every tested prefix. Ville's inequality yields
$$
 \Pr\!\left(\text{any false crossing on panel }j\mid\mathcal H_{\rm nom}\right)
 \le \Pr\!\left(\sup_n Z_n^{\rm mix}\ge\frac{3j(j+1)}{.05}\,\middle|\,\mathcal H_{\rm nom}\right)
 \le \frac{.05}{3j(j+1)} .
$$
The maximized-denominator statistic needs only domination. Under zero variance every total is zero. At most one attempt uses a given index per output. Averaging over nominations of true nulls and summing over outputs and $\sum_{j\ge1}1/[j(j+1)]=1$ gives the $.05$ per-run bound without independence across outputs. Operational and other non-Gaussian splits are exploratory.

Multiplying all $T_b$ and $v_b$ by the same positive constant leaves every $\ell(c)$ unchanged. Each numerator likelihood is bounded by the supremum over unrestricted positive child variances, so $2\log E_{\rm mix}$ cannot exceed the two-child generalized likelihood-ratio statistic on that prefix.

**Exponential supermartingale.** Let $v_b=v(x_b)$ and $Z_b=T_b-k_bv_b$. For either sign and $0<u<1/(2V_{\max})$, conditional on the information $\mathcal H_{b-}$ before the block,
$$
 \log E[e^{\pm uZ_b}\mid\mathcal H_{b-}]
 =\tfrac{k_b}{2}\{-\log(1\mp 2uv_b)\mp 2uv_b\}
 \le k_b\,\frac{u^2V_{\max}^2}{1-2uV_{\max}}.
$$
The bound follows by summing the absolute log-series terms of orders at least two with $1/l\le1/2$. If $V_{\max}=0$ the deviation vanishes. Multiply the exponential factors after subtracting the displayed upper bound in the exponent, using factor one off the fixed cell. Membership is predictable, so the product is a nonnegative supermartingale with initial value one.

Fix an integer $k>0$. Stop on first reaching or crossing $k$ cell degrees, truncated at a finite block horizon. On the event of reaching exactly $k$ with signed deviation at least $d$, the product there is at least $\exp\{ud-ku^2V_{\max}^2/(1-2uV_{\max})\}$. Its expectation is at most one. With $\ell=\ell_{\mathcal C k}$, take
$$
 u=\frac{\sqrt{\ell}}{V_{\max}(\sqrt{k}+2\sqrt{\ell})},\qquad
 d=2V_{\max}(\sqrt{k\ell}+\ell).
$$
The exponent is $\ell$. Increase the truncation horizon. A skipped count is charged at its actual attained value, and a constant degree count has constant deviation. The two signs cost $2e^{-\ell}$, whose sum over $k\ge1$ is $\delta_v\pi_{\mathcal C}$. Summing over cells proves the stated event. On that event,
$$
 T_{\mathcal C}+\kappa m_{\mathcal C}-(k+\kappa)v(x)
 =\sum_{b\in\mathcal C} Z_b+
   \sum_{b\in\mathcal C} k_b(v_b-v(x))+\kappa(m_{\mathcal C}-v(x)).
$$
The triangle inequality proves (4) and then (5). The discrepancy in (5) includes smooth fitting, data selection and clipping. It is zero for the untruncated cell solution with matching center.

**Non-Gaussian alternatives.** For independent pairs, $E[D_b\mid\mathcal H_{b-}]=v_b$. If responses lie in a known interval of length $M_Y$, then $0\le D_b\le M_Y^2/2$. For a centered variable in an interval of width $w_0$, the second derivative of its log mgf is the variance under exponential tilting, at most $w_0^2/4$ by comparison with the interval midpoint. Two integrations give $u^2w_0^2/8$. Applying the same predictable stopping argument and minimizing $-ud+ku^2w_0^2/8$ replaces the deviation numerator of (4) by $(M_Y^2/2)\sqrt{k\ell/2}$.

If $E[D_b^2\mid\mathcal H_{b-}]\le B_D$ with $B_D>0$, fix the target count $k$ first and truncate each of the first $k$ cell pairs at $u_k=\sqrt{B_D k/\ell}$. Each conditional mean decreases by at most $B_D/u_k$. The centered truncated variable has absolute value at most $u_k$ and conditional variance at most $B_D$. Expanding its exponential using $l!\ge2\cdot3^{l-2}$ for $l\ge2$ bounds the two signed log mgfs by $u^2 B_D/[2(1-u u_k/3)]$ for $0<u<3/u_k$. Taking $u=d/(kB_D+u_k d/3)$ gives tail exponent at least $d^2/[2(kB_D+u_kd/3)]$. Substitution of $d=\sqrt{2kB_D\ell}+2u_k\ell/3$ makes this at least $\ell$. Thus the truncated average differs from the average conditional variance by at most
$$
 \sqrt{2B_D\ell/k}+2u_k\ell/(3k)+B_D/u_k.
$$
Use $k$ times this quantity in (4) with the truncated total and the same count union. If $B_D=0$ all contrasts vanish. This alternative requires a moment bound on the *squared contrast*. Finite response variance alone gives its first moment. In particular a shifted exponential response can give a squared contrast with no positive mgf.

### Site blending and rates

At site $i$ let $k_i^{\rm site}$ be the total contrast degrees there and $\bar D_i$ the corresponding raw contrast total divided by those degrees. For this paragraph write $k=k_i^{\rm site}$. With $\kappa_s=16$ the site estimators on the noisy branch are
$$
 \hat v_i=\frac{k\bar D_i+\kappa_s v_{\rm sh}(x_i)}{k+\kappa_s},\qquad
 \hat\mu_i=\frac{n_i\bar Y_i+\kappa_s\mu_{\rm sh}(x_i)}{n_i+\kappa_s}.
$$
They satisfy
$$
\begin{aligned}
 |\hat v_i-v_i|&\le
 \frac{k|\bar D_i-v_i|+\kappa_s|v_{\rm sh}(x_i)-v_i|}{k+\kappa_s},\\
 |\hat\mu_i-\mu_i|&\le
 \frac{n_i|\bar Y_i-\mu_i|+\kappa_s|\mu_{\rm sh}(x_i)-\mu_i|}{n_i+\kappa_s}.
\end{aligned} \tag{6}
$$
Subtract the target times the denominator and apply the triangle inequality. A zero direct weight omits that term. The shared variance is clipped to $[10^{-12},10^{12}]$ before a zero-channel override. If using the unbounded fit on the right, include its absolute change under clipping in (5). The paid-site GP mean $\bar Y_i-d_i a_i$ is clipped to $[-10^6,10^6]$. On the deterministic branch the mean is $\bar Y_i$, and the variance prediction and stored direct totals for that output are zero. Relative to the raw-total version of (6) include the absolute change in the direct total divided by $k+16$, with the overridden shared prediction in (5). A singleton cell with $\kappa=0$ supplies the direct variance radius in the Gaussian case. Combining it with (5) requires no independence between the terms in (6).

For `NoCrossSiteVar` the full archive supplies the local totals. The shared fit, its split panel, and its nomination model exclude discretionary pairs. The same predetermined-cell argument applies to this predictably selected stream. The response means and counts still use all calls, with noise weights from the shared stream. Holding actions, counts, means and exceedance bits fixed isolates the effect of discretionary pair dispersion. The direct variance blend at that site and scores depending on it can change.

For nested independent pairs at a site, the strong law with $E D_b=v_i$ and bounded sharing gives consistency as $k\to\infty$. For the implemented pooled totals, within any one continuing run the Gaussian bound applies to all completed blocks, including initial triples. Across horizon-specific runs a sufficient condition is $k_i^{\rm site}\gtrsim\sqrt N$ eventually and Gaussian or bounded responses. Allocate errors proportional to $N^{-2}$ to singleton cells at each horizon. The logarithm is $O(\log N)$ because $k_i^{\rm site}\le N$. For bounded responses use the pair bound after removing the finitely many initial triples, whose contribution is $O(1/k_i^{\rm site})$ under the common streams below. Summability gives eventual convergence almost surely. Positive-variance channels eventually have increasing unbounded site SSE under those streams, so the small-SSE inference of determinism ceases. For other tails the pooled assertion needs a law of large numbers for those totals. A prefix law for site means alone does not justify horizon-dependent regrouping into contrasts. Nested mandatory pairs alone suffice for their own estimator.

For $v=v_0\circ\Pi+r_v$ with positive Lipschitz constant $L_v>0$ of $v_0$, the oscillation is at most $L_v\operatorname{diam}(\Pi\mathcal C)+2\|r_v\|_\infty$ by subtraction. In a **pre-saturation** regime on a regular $r_{\rm dim}$-dimensional support partitioned at width $h_{\rm cell}$ (before the finite lattice $\mathcal X$ saturates and allowing the cell count to grow, unlike the implemented depth-$\le 2$ tree capped at four leaves in `V76`), if cell contrast counts are comparable to $K_{\rm df}h_{\rm cell}^{r_{\rm dim}}$ for $K_{\rm df}$ pure-error degrees and $\ell_{\max}$ bounds the logarithms, then apart from the approximation residual and fixed shrinkage with bounded center, (4) has order
$$
 L_v h_{\rm cell}+
 O\!\left(\sqrt{\frac{\ell_{\max}}{K_{\rm df}h_{\rm cell}^{r_{\rm dim}}}}
 +\frac{\ell_{\max}}{K_{\rm df}h_{\rm cell}^{r_{\rm dim}}}\right).
$$
Equating the linear and square-root terms gives pre-saturation width $(\ell_{\max}/K_{\rm df})^{1/(r_{\rm dim}+2)}$ up to constants and cell count of order $(K_{\rm df}/\ell_{\max})^{r_{\rm dim}/(r_{\rm dim}+2)}$. The remaining stochastic term is then of squared order. With only order $\sqrt N$ degrees the budget exponent halves. On any finite lattice $\mathcal X$, once every active site accumulates growing direct contrasts, the site blend (6) governs asymptotic convergence rather than unbounded cell subdivision. More generally, uniform cell consistency follows if the maximum oscillation, log-to-count ratio and relative shrinkage error vanish on all required cells. For almost-sure premises, the probability of failure of convergence is bounded by each positive $\delta_v$ via (4), hence is zero. For a smooth shared fit, (5) also requires vanishing discrepancy from the cell comparator to deduce consistency by this bound. A depth-two tree, four active axes and a panel ending at the first whole block reaching 16 degrees do not force the oscillation or model discrepancy to vanish. A jump across a cell or lack of support can keep the first two terms large. $\square$

## Theorem 3. Feasibility, predictive loss, and direct site decisions

**Statement.** Under a Gaussian physical law feasibility is equivalent to $g_i^{\rm phys}=\mu_3(x_i)+z\sigma_3(x_i)-\tau\le0$. If the mean and variance errors are at most $e_\mu,e_v$, then
$$
 |\hat g_i^{\rm phys}-g_i^{\rm phys}|\le e_\mu+|z|\sqrt{e_v},\qquad
 |\hat g_i^{\rm phys}-g_i^{\rm phys}|\le e_\mu+|z|e_v/(2s_0)
 \quad\text{if }\hat\sigma_3,\sigma_3\ge s_0>0. \tag{7}
$$
For the two prequential Bernoulli experts, every realized sequence satisfies
$$
 L_{\rm mix}=\log 2-\log(e^{-L_G}+e^{-L_T})\le\min(L_G,L_T)+\log 2. \tag{8}
$$
The empirical stress score satisfies $\tilde p_i\le p_z$ before the site override. Under A1 the direct site decisions below make no false positive or false negative override with probability at least $1-\delta_B$, simultaneously over all sampled sites and counts within the run.

### Proof

**Three probabilities.** The physical event is strictly $G>\tau$. Conditional on the unknown site law the probability of that event is $\theta_i$. Conditional on data, $\bar\theta_i=E[\theta_i\mid\mathcal H_t]$ predicts one further call, whereas $p_i^{\mathrm{post}}=\Pr(\theta_i\le\alpha\mid\mathcal H_t)$ classifies the design under a specified belief. The implementation uses a working design score $\tilde p_i$ and then a guarded score $p_i^{\mathrm{grd}}$. At $\alpha=.05$ a point mass at $.04$ and equal masses at $.01,.07$ both give $.04$ predictive exceedance, but give exact design probabilities $p_i^{\mathrm{post}}$ of $1$ and $1/2$, on opposite sides of $c=.75$.

For a physical Gaussian with positive variance, solving $\bar\Phi((\tau-\mu_3)/\sigma_3)\le\alpha$ gives $g_i^{\rm phys}\le0$. With zero variance this reduces to $\mu_3\le\tau$. Let the working conditional law of the latent mean given variance $v$ have Gaussian mean $m_G(v)$ and standard deviation $s_G(v)$. Convolution with the independent next-call error, followed separately by integration of the latent feasibility indicator, gives
$$
 \bar\theta_G=E_v\bar\Phi\!\left(\frac{\tau-m_G(v)}{\sqrt{v+s_G(v)^2}}\right),
 \qquad
 p_z=E_v\Phi\!\left(\frac{\tau-m_G(v)-z\sqrt v}{s_G(v)}\right). \tag{9}
$$
Zero predictive variance uses the strict exceedance indicator. Zero latent variance uses the inclusive feasibility indicator. The working calculation freezes $m_G(v)=m$ and $s_G(v)=s$ across variance nodes, using the fitted mean and spread of Theorem 1. It transforms a shared variance draw by adding the site total divided by $k+16$ and multiplying the shared draw by $16/(k+16)$. Route A uses 32-point Legendre integration over inverse-gamma quantiles. The smooth fits use 64-point Hermite integration of the Gaussian log scale. For a steep feasibility integrand the routine can condition on the latent mean instead. For $z>0$ it integrates the variance cdf up to $((\tau-\mu_3)/z)^2$ on $\mu_3\le\tau$, and for $z<0$ it uses the complementary tail on the opposite side. Both orders follow from integrating the same indicator. For $z=0$ variance drops out of the feasibility test.

**Error transfer.** For nonnegative standard deviations $\sigma_a,\sigma_b$,
$$
 |\sigma_a^2-\sigma_b^2|=(\sigma_a+\sigma_b)|\sigma_a-\sigma_b|
 \ge |\sigma_a-\sigma_b|^2 .
$$
When both exceed the floor, their sum is at least $2s_0$. Substitution and the triangle inequality give (7). A true margin outside the resulting symmetric band has the correct plug-in sign. Under a normal belief with mean $\hat g_i^{\rm phys}$ and spread $s_{\rm margin}$, the test $p_i\ge c$ is equivalent to $\hat g_i^{\rm phys}+\Phi^{-1}(c)s_{\rm margin}\le0$, also at $s_{\rm margin}=0$. For a location-scale law with standardized generalized $(1-\alpha)$ quantile $z_{\rm phys}$, the error in replacing $\mu_3+z_{\rm phys}\sigma_3-\tau$ by $\hat\mu_3+\hat z\hat\sigma_3-\tau$ is bounded by
$$
 e_\mu+|z_{\rm phys}|\sqrt{e_v}+\hat\sigma_3\,|\hat z-z_{\rm phys}|.
$$
For a stress margin compared with the physical Gaussian margin, substituting $z_{\rm phys}=z$ and $\hat z=q$ explicitly adds $|q-z|\sqrt{\hat v}$ to the first bound in (7). For example, the centered unit exponential has $.95$ quantile $-\log(.05)-1$, approximately $1.996$, versus $1.645$ for the standard Gaussian. Equal means and variances can therefore give opposite feasibility labels.

**One-sided empirical predictive stress.** Before a block, freeze its fitted constraint mean $m$, latent spread $s$ and noise variance $\hat v$. The row is $(m,d_*)$ with $d_{\rm pred}=\sqrt{\hat v+s^2}$ and $d_*=\max(10^{-6},d_{\rm pred})$. For each completed singleton with a valid pre-block row, add
$$
 R_j=(G_j-m_j)/d_{*,j}
$$
to a sorted sample. Pairs and triples add no innovations. The initial block uses the placeholder $(1,0)$ and forecasts $(1/2,1/2)$, so it contributes no innovation either. With $M_R$ prior innovations and order statistics indexed from one, set
$$
 q=\begin{cases}
 z,&M_R=0,\\
 \max\{z,\min(6,R_{(\lceil(1-\alpha)M_R\rceil)})\},&M_R>0 .
 \end{cases}
$$
For $d_{\rm pred}>0$ the empirical expert forecasts the strict exceedance using a smoothed empirical survival probability,
$$
 \bar\theta_T=\frac{\bar\theta_G+\#\{j:R_j>(\tau-m)/d_*\}}{1+M_R}.
$$
Ties count as nonexceedances. At zero total scale set $\bar\theta_T=\bar\theta_G$. Each expert forecast is clipped to $[10^{-12},1-10^{-12}]$ for scoring. The row and both forecasts stay fixed throughout the block. In `NoCrossSiteVar` the row and forecasts use the variance stream excluding discretionary pairs. Site-specific design scores still incorporate local contrast information.

For a working site variance draw $V$ define
$$
 p_a=E_V\Phi\!\left(\frac{\tau-m-a\sqrt V}{s}\right),
 \qquad
 \tilde p=p_z+w_T\{\min(p_z,p_q)-p_z\}\le p_z .
$$
At $s=0$ use the indicator of a nonnegative numerator. Because $q\ge z$, the integrand at $q$ is no greater than at $z$. The explicit minimum preserves the inequality even with different numerical integration errors. Equality holds when $q=z$. At a known zero-noise response exactly at threshold the raw exceedance prediction is zero and the design score is one.

**Prequential selector.** Both experts score every call, including within multireplicate blocks. For each observed event bit, the weights $(w_G,w_T)=\operatorname{softmax}(-L_G,-L_T)$ use cumulative losses through the preceding call. A singleton innovation enters only subsequent predictions. For expert $\chi\in\{G,T\}$ let $l_{\chi s}$ be its probability of the observed bit at call $s$, and $\mathcal L_{\chi t}=\prod_{s\le t}l_{\chi s}=e^{-L_\chi}$ through time $t$, with $\mathcal L_{\chi 0}=1$. The mixture probability of this bit is
$$
 \frac{\mathcal L_{G,s-1}l_{Gs}+\mathcal L_{T,s-1}l_{Ts}}{\mathcal L_{G,s-1}+\mathcal L_{T,s-1}}
 =\frac{\mathcal L_{Gs}+\mathcal L_{Ts}}{\mathcal L_{G,s-1}+\mathcal L_{T,s-1}} .
$$
Multiplication telescopes to $(e^{-L_G}+e^{-L_T})/2$. Taking negative logarithms gives (8), with the upper bound obtained by retaining only the larger product. The identity holds pathwise for the clipped predictive probabilities.

**Direct site decisions.** The guard uses a simultaneous Hoeffding bound. Assign rank $j_i$ before the first outcome at site $i$, let $w_i^B=6/(\pi^2 j_i^2)$, and at count $n$ use
$$
 \hat\theta_{in}=E_i/n,\qquad
 b_{in}=\sqrt{\frac{\log(\pi^2 n^2/(3\delta_B w_i^B))}{2n}} .
$$
Site choice fixes the arrival rank before the first response, even when a pending block is reported privately. Conditional on entry, expose an infinite independent stream from the selected site, whether or not all its observations are consumed. The bounded mgf calculation of Theorem 2 with width one gives a two-sided prefix error probability at most
$$
 2e^{-2nb_{in}^2}=\delta_B\frac{6}{\pi^2j_i^2}\frac{6}{\pi^2n^2}.
$$
Summing over counts and then entry ranks costs at most $\delta_B$. On the complementary event, $\hat\theta_{in}+b_{in}\le\alpha$ implies $\theta_i\le\alpha$, and $\hat\theta_{in}-b_{in}>\alpha$ implies $\theta_i>\alpha$. Assign $p_i^{\rm grd}=1$ in the first case, zero in the second, and keep $\tilde p_i$ otherwise. The strict lower test protects equality. An unresolved site on this event has $|\theta_i-\alpha|\le2b_{in}$. At $\delta_B=.05$, even rank one at $n=800$ has radius above $.10$. Thus a positive override at $\alpha=.05$ is impossible through 800 calls, even with zero observed exceedances. A known uniform shift in rates between sampled and evaluation laws can be added to the radius for a shifted-law comparison. $\square$

## Coverage and the strict-antichain report

For a fixed geometry let $H(E)=|\bigcup_{i\in E}R_i|$, using area and taking an empty union to have area zero. The realized objective and the lower envelope for a fixed report are
$$
 U_{\rm cov}(S,F)=\frac{H(S\cap\mathcal F)-cH(S)}{\beta},\qquad
 W(S;p)=\int_{\cup_{i\in S}R_i}\max_{i\in S:\,u\in R_i}q_i\,du. \tag{10}
$$
At a covered target the probability of any feasible covering design is at least the largest covering marginal. A common uniform random variable $U_0$ and labels $\mathbf1\{U_0\le p_i\}$ attain this bound at every target simultaneously. Thus $W$ is the sharp lower expectation for the given marginals. An ineligible negative density can be deleted without decreasing the value. For the **optimum** $W^*$ over the deletion-closed family we may therefore use a pointwise outside option of zero. For a fixed ineligible report (10) retains its negative densities.

A strict antichain has strictly increasing first coordinates and strictly decreasing second coordinates in order. Only points strictly below the reference in both coordinates with $p_i\ge c$ are eligible. Sort by the first coordinate, add sentinels $(-\infty,1)$ and $(1,-\infty)$, and write $l\prec k$ for a strict trade-off in this order. Write $x_i^f,y_i^f$ for objective coordinates in this recurrence. The best score $V_{lr}^{\rm dp}$ between endpoints, clipped at the upper corner $(x_r^f,y_l^f)$, satisfies
$$
 V_{lr}^{\rm dp}=\max\left\{0,\ \max_{l\prec k\prec r}
 \left[V_{lk}^{\rm dp}+q_k(x_r^f-x_k^f)(y_l^f-y_k^f)+V_{kr}^{\rm dp}\right]\right\}. \tag{11}
$$
For a given pivot the west strip can be covered only by the left subreport and the south strip only by the right subreport, with the southwest corner uncovered. In the pivot rectangle the maximum density is at least the pivot's. Concatenating optimized children gives a legal report attaining at least the displayed sum. Conversely choose a maximum-density pivot of an optimal nonempty report. Its rectangle has exactly that density, and the strip values are bounded by the child optima. Empty intervals have value zero. Induction proves (11), including ties omitted by the strict comparisons. A feasible nondominated representative subset, with one copy per distinct vector, preserves every positive-area feasible rectangle in the union. In particular $W^*(F)$ equals feasible union area on binary labels.

## 5. Planning on a fixed slate

**Constraint-aware proposals.** The full-archive report supplies coalesced paid coordinates, guarded scores and deletion values. For a predecision tail weight $w_T$ let $z_{\rm plan}=z+w_T(q-z)$. From each random base the coordinate sweep tries displacements $-1,0,1$ in each coordinate and, for profiles, along scaled cosine directions. Clip to the unit box and snap to the lattice before evaluating the trend screen (full prediction in the intercept-only control). With raw reference $r$, a random simplex direction divided componentwise by $r$ denoted $\lambda_f$, objective predictions $(\mu_f,s_f)$, constraint prediction $(\mu_g,s_g)$ and predicted noise standard deviation $\hat\sigma$, the trial score is
$$
 \log\max\{10^{-12},\lambda_f^\top(r-\mu_f+s_f)\}
 +\log\Phi(h_{\rm scr}),\qquad
 h_{\rm scr}=\frac{\tau-\mu_g-z_{\rm plan}\hat\sigma}{\max(s_g,10^{-10})}.
$$
The best increments are chosen separately and accumulated in direction order. Combined moves enter the global pool along with face, corner and space-filling proposals. Local perturbations alternate between parents from the report (up to 16 highest-scoring paid sites when empty) and parents among the 16 scores closest to $.75$, using all sites if fewer. Round, remove duplicates against the paid archive and earlier proposals, and take up to 768 global and 768 local entries. The combined candidates surviving this step are scored anew.

**Exact area increment and shortlist.** Sort the current strict report by increasing first coordinate as $(x_j,y_j)_{j=1}^{h}$. With $x_0=-\infty$, $y_0=1$, $x_{h+1}=1$ and optimistic normalized corner $l=(\mu_f-s_f)/r$, the additional area is
$$
 \Delta H(l)=\sum_{j=0}^{h}
 [x_{j+1}-\max(x_j,l_1)]_+[y_j-l_2]_+ .
$$
On strip $[x_j,x_{j+1})$ the report covers the interval above $y_j$ up to the reference. The new rectangle contributes only the part below $y_j$ and to the right of $l_1$. These disjoint areas prove the formula used by `added_hv`, also for an empty front or a corner outside the reference.

Take up to 64 proposals by decreasing $\Phi(h_{\rm scr})\Delta H(l)$, breaking ties by larger $h_{\rm scr}$. Recompute full GP predictions, area gains and event scores on this shortlist. Rerank by decreasing $\tilde p\,\Delta H(l)$ and then larger $\tilde p$. Prepend up to four distinct random proposals from the first 768 pool entries, remove duplicates in order and keep at most 16 new sites.

For paid sites take the report $S$ in increasing order of value after deletion, then append all sites by distance of their scores from $.75$. Deduplicate in order and keep at most $\min(47,\max(16,|S|+4))$. Thus at most 63 sites enter the planning slate. Their signed 64-bit discovery masks use bits 0 through 62, leaving the sign bit clear even for the union of all sites. The paid archive used by the reporting dynamic program remains uncapped.

**Marginal anchoring.** Recompute full predictions on the slate. A paid entry uses its coalesced coordinates and guarded score $p_i=p_i^{\rm grd}$. A new entry uses its predicted normalized mean coordinates and $p_i=\tilde p_i$. With the lifted mean covariance $M$ from Theorem 1, the working log-variance covariance $L$ and site variance $\hat v_i$, set
$$
 t_i=\tfrac12 z_{\rm plan}\sqrt{\hat v_i},\qquad D_t=\operatorname{diag}(t),\qquad
 K_g=M+D_t L D_t,\qquad
 g_i^{\rm anc}=-\sqrt{K_{g,ii}}\,\Phi^{-1}\!\big(\operatorname{clip}(p_i,10^{-12},1-10^{-12})\big).
$$
The derivative of $z_{\rm plan}\exp(\zeta/2)$ gives $t_i$ at $\zeta=\log\hat v_i$, with zero tangent at zero noise. Positive semidefiniteness of $L$ implies $D_tLD_t\succeq0$. Independent Gaussian perturbations to the mean and log variance yield $g^{\rm pl}\sim N(g^{\rm anc},K_g)$. Since $K_{g,ii}>0$, $\Pr(g_i^{\rm pl}\le0)=\Phi(-g_i^{\rm anc}/\sqrt{K_{g,ii}})$ equals the clipped score for every entry. The physical margin in (7) and the anchor play different roles. The stress coefficient determines a tangent while the score fixes the marginal.

### Proposition 1. Architecture I and the price of a replication

**Statement.** Under A4 let $\hat S$ maximize (10) on $O(\mathbf n)$ using the exact future marginals $p'$. Write $H_F(E)=H(E\cap\mathcal F)$. Conditional on the current history,
$$
\begin{aligned}
 E[H_F(\mathcal D)-U_{\rm cov}(\hat S,F)]
 &\le D_{\rm miss}(\mathbf n)
 +\frac1\beta\sum_{i\in O(\mathbf n)}A_i E[p'_i(1-p'_i)],\\
 D_{\rm miss}(\mathbf n)&=E[H_F(\mathcal D)-H_F(O(\mathbf n))].
\end{aligned} \tag{12}
$$
In the linear Gaussian planning experiment this loss is bounded by the convex extension
$$
 J(\mathbf n)=D_{\rm miss}(\mathbf n)+
 \frac1{4\beta}\sum_{i\in\mathcal D:\,v_i^g(0)>0}
 A_i e^{-(z_i^g)^2/2}\sqrt{v_i^g(\mathbf n)/v_i^g(0)}. \tag{13}
$$
For any feasible plan and subgradient $\mathbf g_J$ of this objective, or of its sample-average counterpart with the same feasible set,
$$
 J(\mathbf n)-\inf_{\mathbf y\in\mathcal B}J(\mathbf y)
 \le \xi_{\rm lin}
 =\mathbf g_J^\top\mathbf n-\min_{\mathbf y\in\mathcal B}\mathbf g_J^\top\mathbf y . \tag{14}
$$

#### Proof

**A common loss.** Condition on the observations at the end of the plan. By (10), the conditional expected utility of the now fixed report is at least $W^*_{O(\mathbf n)}(p')$. At binary labels the optimum is $H_F(O(\mathbf n))$. For any fixed covering set of a target, an increase of its maximum with outside option zero is bounded by the largest positive increase of its entries, hence by their sum. Apply this to an optimizing report at $F$, evaluating that same report at $p'$ with the outside option. Deleting any newly ineligible sites is allowed. Integrating gives
$$
 W^*_{O(\mathbf n)}(F)-W^*_{O(\mathbf n)}(p')
 \le\beta^{-1}\sum_{i\in O(\mathbf n)} A_i(F_i-p'_i)_+ .
$$
The two values of $F_i$ give $(F_i-p'_i)_+=F_i(1-p'_i)$. Conditional expectation is therefore $p'_i(1-p'_i)$ regardless of dependence between sites. Adding the missed union and averaging proves (12).

**Discovery.** For a label draw and target $u$ let $\mathcal I(u,F)$ be all feasible slate members covering $u$. If this set is empty or meets $O_0$, the discovery charge is zero. Otherwise its charge is
$$
 \left[1-\sum_{i\in\mathcal I(u,F)}(n_i^s+n_i^p)\right]_+ . \tag{15}
$$
For integer counts this is exactly the indicator of a feasible target still missed. Integration and expectation give $D_{\rm miss}$. The same expression is a convex extension to nonnegative fractional counts. It charges overlapping openings only once. With conditional hit probabilities bounded below by deterministic $\pi_{bq}^{\rm hit}$ at funded block $b$ given no previous hit of region $q$, iterating conditional expectations gives miss probability at most $\prod_b(1-\pi_{bq}^{\rm hit})\le\exp(-\sum_b\pi_{bq}^{\rm hit})$. This last statement also holds for adaptive openings satisfying those lower bounds.

**Gaussian relaxation.** In the planning law the margin is $h_i^\top w+d_i^0$. Use a representation with $\Lambda=\Sigma^{-1}\succ0$ on the stochastic factor span. Write the posterior variance and standardized quantities as
$$
 v_i^g(\mathbf n)=h_i^\top(\Lambda+\textstyle\sum_{\mathfrak a} n_{\mathfrak a} I_{\mathfrak a})^{-1}h_i,\qquad
 z_i^g=-\frac{E[g_i^{\rm pl}\mid\mathcal H_t]}{\sqrt{v_i^g(0)}},\qquad
 \rho_i^g=1-\frac{v_i^g(\mathbf n)}{v_i^g(0)} .
$$
Here $n_{\mathfrak a}$ is the count of action type $\mathfrak a$, $I_{\mathfrak a}\succeq0$, and known margins contribute zero. Draw two independent posterior copies of one margin conditional on the future data. Each is marginally distributed as the current margin. Their common conditional mean is Gaussian and has variance $v_i^g(0)-v_i^g(\mathbf n)$ by total variance. Independent Gaussian residuals of deterministic covariance make the copies jointly normal with correlation $\rho_i^g\in[0,1]$. The probability that the first is feasible and the second fails gives, abbreviating $z_i^g$ by $z_0$ and $\rho_i^g$ by $\rho_0$,
$$
 E[p'_i(1-p'_i)]=\Phi(z_0)-\Phi_2(z_0,z_0;\rho_0)
 =\int_{\rho_0}^1\frac{\exp[-z_0^2/(1+s)]}{2\pi\sqrt{1-s^2}}\,ds . \tag{16}
$$
Indeed for the bivariate normal density $\phi_2(u,v;s)$ direct differentiation gives $\partial_s\phi_2=\partial_u\partial_v\phi_2$. Both sides divided by the density are $s/(1-s^2)+(u-sv)(v-su)/(1-s^2)^2$. Integrate over the lower quadrant ending at $(z_0,z_0)$, using Gaussian decay on compact correlation subintervals. The limit at correlation one follows by representing the second standardized draw as $s$ times the first plus $\sqrt{1-s^2}$ times an independent normal. This proves the integral, including its endpoint limit.

The exponential in (16) is at most $e^{-z_0^2/2}$. The remaining integral is $\arccos(\rho_0)/(2\pi)$. For $r_0=1-\rho_0$, $\arccos(1-r_0)=2\arcsin\sqrt{r_0/2}$. The convex function $\arcsin$ lies below its chord from zero to $1/\sqrt2$, giving $\arccos(1-r_0)\le(\pi/2)\sqrt{r_0}$. Hence
$$
 E[p'_i(1-p'_i)]\le
 \frac{e^{-z_0^2/2}}{2\pi}\arccos\rho_0
 \le \frac{e^{-z_0^2/2}}4\sqrt{v_i^g(\mathbf n)/v_i^g(0)} .
$$
Extending this nonnegative risk sum to the entire slate removes the opening indicator and gives (13). For a positive definite information matrix $B_{\rm inf}$,
$$
 \sqrt{h_i^\top B_{\rm inf}^{-1}h_i}
 =\sup_{u\ne0}\frac{|h_i^\top u|}{\sqrt{u^\top B_{\rm inf}u}} .
$$
Cauchy–Schwarz gives the upper bound, attained at $B_{\rm inf}^{-1}h_i$ for nonzero loading. Each ratio is convex in the affine information matrix since the inverse square root is convex. Supremum, nonnegative sums and (15) preserve convexity. A singular site covariance can be factored through lower-dimensional standard normal factors in this argument.

**Site-space allocation.** For the log-variance covariance, let $X_{vi}$ be a query design row, $\hat b_v$ its channel's coefficient vector and $V_b$ the working coefficient covariance. Differentiating the log of the site variance blend with respect to $X_{vi}\hat b_v$ gives the multiplier
$$
 \lambda_i^v=\left(1+\frac{k_i^{\rm site}\bar D_i}{16\exp(X_{vi}\hat b_v)}\right)^{-1}.
$$
The numerator in this fraction is zero for an unpaid site. The covariance used is $L_{il}=\lambda_i^v X_{vi}V_b X_{vl}^\top\lambda_l^v$. The cell model uses the diagonal trigamma of the inverse-gamma shapes for $V_b$, the smooth models use the inverse Hessian, and a zero channel has $L=0$. This is a local propagation formula evaluated before scale clipping.

A Gaussian block of size $r_b$ has mean information $r_b/\nu_i$, and the expected second derivative of the contrast loss is $(r_b-1)/2$. The working experiment replaces these observations by linear Gaussian information of that size. Write $L^{\rm learn}=L$ for the default policy and $L^{\rm learn}=\operatorname{diag}((L_{ii})_i)$ for `NoCrossSiteVar`. Then $K_g^{\rm learn}=M+D_tL^{\rm learn}D_t$ is the initial learning covariance. With $\nu_i$ the working observation variance from the shared stream floored at $10^{-12}$, the posterior covariances are
$$
 M_{\mathbf n}=(I+M\operatorname{diag}((n^s+2n^p)/\nu))^{-1}M,\qquad
 L_{\mathbf n}=(I+L^{\rm learn}\operatorname{diag}(n^p/2))^{-1}L^{\rm learn} .
$$
For a covariance $U_KU_K^\top$ and diagonal information $D_0$, multiplying by $I+U_KU_K^\top D_0$ verifies the equivalent expression $U_K(I+U_K^\top D_0U_K)^{-1}U_K^\top$. This covers rank-deficient factors. Now $v_i^g(\mathbf n)=(M_{\mathbf n})_{ii}+(t_i)^2(L_{\mathbf n})_{ii}$. The weight on its square root is $\omega_i^g=A_i\exp[-(z_i^g)^2/2]/\sqrt{v_i^g(0)}$ because $4\beta=1$, and zero for a known margin. The sign convention for $z_i^g$ disappears after squaring.

Let $\lambda_i^g=\omega_i^g/(2\sqrt{v_i^g(\mathbf n)})$ on stochastic rows and zero on known rows. Let $d_j^{\rm miss}$ be the total mass of currently missed target sets in (15) containing $j$. Choose the zero subgradient at the hinge kink. Differentiating the inverse gives $\partial M_{\mathbf n}/\partial n_j^s=-(M_{\mathbf n})_{\cdot j}(M_{\mathbf n})_{j\cdot}/\nu_j$, and the pair derivative doubles this and adds the log-variance update. Consequently, with $u_j^g=\sum_i\lambda_i^g(M_{\mathbf n})_{ij}^2/\nu_j$,
$$
 (\mathbf g_J)_j^s=-u_j^g-d_j^{\rm miss},\qquad
 (\mathbf g_J)_j^p=-2u_j^g-\tfrac12\sum_i\lambda_i^g(t_i)^2(L_{\mathbf n})_{ij}^2-d_j^{\rm miss}. \tag{17}
$$
The terms $i\ne j$ quantify how a pair at $j$ can improve classification elsewhere. For a finite action, the corresponding diagonal reductions of the mean covariance are $(M_{\mathbf n})_{ij}^2/((M_{\mathbf n})_{jj}+\nu_j/r_b)$. A pair also reduces the log-variance diagonal by $(L_{\mathbf n})_{ij}^2/(2+(L_{\mathbf n})_{jj})$. These rank-one identities explain the greedy gain per call and the removal of newly covered discovery mass.

**Linear certificate.** By the definition of a subgradient, $J(\mathbf y)\ge J(\mathbf n)+\mathbf g_J^\top(\mathbf y-\mathbf n)$. Rearranging and taking the supremum of the excess proves (14). On $\mathcal B=\{\mathbf y\ge0:\sum_i(y_i^s+2y_i^p)\le H_{\rm rem}\}$ the linear minimum is
$$
 H_{\rm rem}\min\{0,\min_i(\mathbf g_J)_i^s,\min_i(\mathbf g_J)_i^p/2\}.
$$
Every call costs at least that minimum per unit of budget in the linear objective, and allocating the entire budget to the cheapest type, or none if all slopes are nonnegative, attains it. Repeat-only allocation restricts these minima to paid sites. With openings only, each unpaid singleton has capacity one. All slopes in (17) are nonpositive. Moving mass to cheaper unsaturated coordinates gives the sum of the smallest $H_{\rm rem}$ such slopes after capping the budget by their count. Integer optima are bounded below by their relaxations, so the same excess bound applies to a feasible integer plan. $\square$

In the implementation, 24 joint Gaussian label draws from the full $K_g$ supply empirical weights for (15). For each draw, sorting both axes and taking cumulative unions of covering masks gives the exact area of every missed covering set on this slate. Averaging over draws approximates the expectation. Holding geometry and labels fixed, if $R_F(E)$ denotes feasible covered targets, the extra discovery credit for a fresh set $E$ caused by omitting paid sites is precisely $|(R_F(E)\cap R_F(D))\setminus R_F(O_0)|$. This follows by subtracting the two new-area measures for $O_0\subseteq D$.

Each decision builds a new greedy allocation with no substitution from an earlier plan. The subgradient gap concerns the empirical objective of that allocation before any exchange. In `NoCrossSiteVar` the diagonal restriction preserves initial marginal variances but removes cross-site log-variance learning. The discovery and learning laws may differ. Convexity and (14) still apply to the combined objective, while the single-joint-law premise of (12) requires a coherent experiment.

### Proposition 2. Architecture II and equal-cost actions

**Statement.** Fix two executable prefixes of the same cost, one or two calls, and a common suffix of whole blocks, possibly empty. The combined cost $H'\le H_{\rm rem}$ must be feasible for both. Fix the alternatives before drawing comparison scenarios. For either plan $\mathbf a=a_{\rm pre}\Vert b_{\rm suf}$ in the Gaussian experiment of A4, let $\Sigma_{\mathbf a}$ be its final conditional covariance. Then
$$
 E[w\mid\mathcal H_t,\text{future observations under }\mathbf a]\mid\mathcal H_t
 \ \sim\ N(E_t w,\Sigma-\Sigma_{\mathbf a}). \tag{18}
$$
With $E_t$ denoting conditional expectation at the decision and $W_t^*$ a common baseline, the integrated knowledge gradient is
$$
 \mathrm{KG}_{H',b_{\rm suf}}(a_{\rm pre})
 =E_t[W^*_{O(\mathbf n)}(p')]-W_t^* . \tag{19}
$$
For a comparison of two plans using $L_{\rm mc}$ independent paired scenarios, the difference of their mean increments is estimated to within
$$
 r_{\rm mc}=2A\sqrt{\log(2/\delta_{\rm mc})/(2L_{\rm mc})} \tag{20}
$$
with conditional probability at least $1-\delta_{\rm mc}$.

#### Proof

Center the observations and stack them as $Y_{\mathbf a}=H_{\mathbf a}(w-E_tw)+\varepsilon_{\mathbf a}$, with independent Gaussian error of covariance $R_{\mathbf a}\succ0$. Write $C_{\mathbf a}=H_{\mathbf a}\Sigma H_{\mathbf a}^\top+R_{\mathbf a}$. The residual of $w-E_tw$ after subtracting $\Sigma H_{\mathbf a}^\top C_{\mathbf a}^{-1}Y_{\mathbf a}$ is jointly normal and uncorrelated with $Y_{\mathbf a}$, hence independent. Its covariance is $\Sigma_{\mathbf a}=\Sigma-\Sigma H_{\mathbf a}^\top C_{\mathbf a}^{-1}H_{\mathbf a}\Sigma$. The subtracted vector is the centered conditional mean with covariance $\Sigma H_{\mathbf a}^\top C_{\mathbf a}^{-1}H_{\mathbf a}\Sigma$. This proves (18) even if the covariance difference is singular.

Projecting onto the margin coordinates gives the future mean vector by adding a zero-mean normal of covariance $K_g^{\rm learn}-K_{g,\mathbf a}$ to the current planning mean, with $K_{g,\mathbf a}=M_{\mathbf n}+D_tL_{\mathbf n}D_t$. Applying $\Phi$ to the negative future mean divided by the final standard deviation gives the updated marginal. A zero standard deviation uses the inclusive sign. Reoptimizing (11) on the opened set yields (19) without generating the individual future calls. A fixed report family and geometry make $W^*$ convex in the marginals by its pointwise maximum representation. Jensen's inequality gives nonnegative expected information value for a coherent update against its matching baseline, also if the old family remains available.

**Two allocation rules.** Ordering a fixed multiset of blocks changes neither its information sum nor its final opened set. Write $J$ here for the empirical objective and $\pi$ for the greedy allocation. Let $r(a)$ be a block's cost and $d(a)$ its site's paid flag before the decision. The default policies order the funded blocks as follows.

* **R3-Immediate.** Use the funded block $a$ with the greatest initial decrease $[J(\varnothing)-J([a])]/r(a)$. The first greedy block already maximizes this quantity over affordable actions, with first occurrence retained on a tie. The comparison suffix is $b_{\rm suf}=\varnothing$. Conditional on the same state, slate and draws, the first decision is invariant to $H_{\rm rem}\ge2$ because both costs are initially available and the comparison prices only the first block.
* **R3-Horizon.** Use deletion priority,
  $$
   a\in\arg\max_{u\in\pi}\frac{J(\pi\setminus\{u\})-J(\pi)}{r(u)} .
  $$
  Remove one occurrence and set $b_{\rm suf}=\pi\setminus\{a\}$ in the remaining order. Repeated occurrences of the same action have identical deletion costs. The funded multiset can affect both the first block and the comparison.

Both rules move $a$ to the front. On every fourth optional decision starting with the first, record $d(a)$ as `funded_repeat` and select
$$
 b\in\arg\min_{u:\ d(u)\ne d(a),\ r(u)=r(a)}J([u]\Vert b_{\rm suf}) .
$$
If no such alternative exists, keep $a$. Otherwise freeze both alternatives and the common suffix before drawing 32 independent standard-normal vectors. For $u\in\{a,b\}$ use the same vectors through the respective covariance roots for $\mathbf a_u=[u]\Vert b_{\rm suf}$. The compared plans cost $H'=r(a)$ for Immediate and $H'=H_{\rm rem}$ for Horizon. With $W_t^*=W^*_{O_0}(p)$ on the paid slate, compute
$$
 \widehat{\mathrm{KG}}(\mathbf a_u)
 =\frac1{32}\sum_{\ell=1}^{32}W^*_{O(\mathbf n(\mathbf a_u))}(p'_{\ell,u})-W_t^* .
$$
Switch when the estimate for $b$ exceeds that for $a$ by more than $h_{\rm sw}=10^{-12}$. Execute only the winning first block and replan at the next discretionary decision. Reordering preserves (14) before exchange. After an exchange to $\pi'$ the corresponding bound under the same empirical objective is $\xi_{\rm lin}+J(\pi')-J(\pi)$.

**Sampling error.** Since $0\le W^*\le A$, the baseline cancels and each paired difference lies in $[-A,A]$. Conditional on the preselected alternatives, the bounded mgf argument of Theorem 2 with width $2A$ gives
$$
 \Pr\!\left(\lvert\hat\Delta-\Delta\rvert>x\mid\mathcal H_t\right)
 \le 2\exp\{-2L_{\rm mc}x^2/(2A)^2\}
$$
for $A>0$ and $x>0$, where $\Delta$ is the expected advantage of $b$ and $\hat\Delta$ is the difference of the paired sample means. At $A=0$ both differences vanish. Solving for $x$ gives (20), equal to $2A\sqrt{\log(2/\delta_{\rm mc})/64}$ at $L_{\rm mc}=32$. On this event, switching loses at most $[r_{\rm mc}-h_{\rm sw}]_+$ against the better alternative and keeping the funded action loses at most $r_{\rm mc}+h_{\rm sw}$. These follow by bounding $\Delta$ from below when switching and from above otherwise.

For $K_{\rm menu}$ preselected comparisons, substitute $\delta_{\rm mc}/K_{\rm menu}$ by a union bound. In a paired comparison of **realized** utilities each level lies in $[-cA/\beta,A]$, so replace $2A$ in (20) by $2A/\beta$. If each approximated plan value differs from its reference value by at most $e_{\rm plan}$, insert and subtract the approximations at the selected and best plans. Their two errors add at most $2e_{\rm plan}$ to the menu regret. This separates integration error from model and geometry error. $\square$

**Budget monotonicity.** Along one nested trajectory with fixed truth, adding paid sites cannot decrease feasible archive hypervolume. With fixed geometry and coherent posterior marginals, the optimized score is a conditional submartingale when past reports remain available, by the convexity argument above. Realized reported utility need not increase. A single eligible rectangle with positive area and a failed label gives lower utility than abstention. Refit scores, changed geometry and independently optimized budgets also fall outside the conditional Jensen comparison.

## Theorem 4. Finite-budget frontier error and finite-lattice recovery

**Statement.** Let $0\le\eta\le\beta$ and set
$$
 C=\{i\in D\cap\mathcal F:p_i\ge1-\eta\},\qquad
 B_{\rm bad}=\{i\in D\setminus\mathcal F:p_i\ge c\},\qquad
 e=\max_{i\in D}\|\hat f_i-f_i\|_\infty .
$$
Coordinates here include any coalescing. Take $e=0$ for an empty archive. Under the geometric conditions of A5, for every realization,
$$
\begin{aligned}
 \Delta_H=H^\star-H(S\cap\mathcal F)
 &\le \underbrace{H^\star-H(D\cap\mathcal F)}_{\text{undiscovered feasible area}}
 +\underbrace{H(D\cap\mathcal F)-H(C)}_{\text{feasible area without high confidence}}\\
 &\quad+2(L_1+L_2)e+\frac{\eta}{\beta}A+\widehat H(B_{\rm bad})+\xi . \tag{21}
\end{aligned}
$$
The realized utility shortfall is exactly
$$
 H^\star-U_{\rm cov}(S,F)=\Delta_H+\frac{c}{\beta}
 \{H(S)-H(S\cap\mathcal F)\}. \tag{22}
$$
For the exact finite front, the area shortfall also bounds inverted generational distance (IGD). Returned-design generational distance (GD) needs additional order information. Under the coupled sampling and separation conditions of A5 with the site decisions of Theorem 3 and the bounded mean blend, the guarded policy eventually returns exactly one representative of every true feasible Pareto vector and no other designs, almost surely.

### Proof

**Witness and upper bound.** Remove empty rectangles from $C$ in the estimated geometry. Discard estimated dominated vectors and choose one representative of each remaining distinct vector. Every discarded positive rectangle lies in some retained rectangle, by finiteness and transitivity of dominance. If two distinct nondominated vectors shared one coordinate, the other coordinate would order them by dominance. Thus the representatives form a strict antichain. Their scores satisfy $p_i\ge 1-\eta\ge c$ and $q_i\ge1-\eta/\beta$. Writing $\widehat W$ for (10) at the estimated coordinates, the report's optimization guarantee gives
$$
 (1-\eta/\beta)\widehat H(C)-\xi
 \le \widehat W(S;p)
 \le \widehat H(S\cap\mathcal F)+\widehat H(B_{\rm bad}). \tag{23}
$$
The right inequality holds because every eligible density is at most one and each selected failure belongs to $B_{\rm bad}$. It remains valid with $S\cap B_{\rm bad}$ in place of $B_{\rm bad}$. Any loss from restricting the feasible report family or truncating the archive must be included in $\xi$ relative to the full optimum.

**Moving coordinates.** For a fixed set $E\subseteq D$ first vary only the first coordinates. At almost every height the active set is unchanged. Its horizontal section is a union of intervals anchored at the same right edge, with length $\max(0,\max_{\rm active}(1-f_{i1}))$, zero if none is active. Each candidate length changes by at most $e$, so the maximum does too, including transitions to empty rectangles. Integrating over height costs at most $L_2e$. Change the second coordinates at the new first coordinates and apply the vertical argument for cost $L_1e$. An enclosing box for the corners can be chosen with the same reference and coordinatewise lower bounds for both geometries and their mixture. Consequently
$$
 |\widehat H(E)-H(E)|\le (L_1+L_2)e . \tag{24}
$$
The estimate uses one strip per coordinate for the entire union. It is independent of the number of sites.

From (23) and $\widehat H(C)\le A$,
$$
 H(C)\le\widehat H(C)+(L_1+L_2)e
 \le H(S\cap\mathcal F)+2(L_1+L_2)e+\eta A/\beta+\widehat H(B_{\rm bad})+\xi .
$$
Insert $H(D\cap\mathcal F)$ and $H(C)$ into the telescoping area difference to get (21). Expanding (10) and using $\beta+c=1$ gives (22). No part of this argument compares optimizers continuously across geometries.

With $\eta=0$ on the direct site event, omitted confidence among feasible sites and eligible failures can only arise at unresolved sites, hence within the site-specific bands of Theorem 3. For nonempty $S$ the constraint violation rate is $\mathrm{CVR}=|S\cap B_{\rm bad}|/|S|$. Many failures can cover little area. If every true Pareto vector has a paid feasible representative within $a_f$ in both coordinates, the same strip proof gives discovery loss at most $(L_1+L_2)a_f$, using the matched representatives as a subset of the archive. Combining with the region miss probabilities following (15) quantifies this implication when accessible neighborhoods have known sampling mass.

**Disjoint missed squares.** Let $\mathcal Y_F=\{f_i:i\in\mathcal F\}$ and let $\mathcal P$ consist of its distinct nondominated vectors. For $z_f\in\mathcal P$ define
$$
 d_{z_f}=\min\left\{\min_{l=1,2}(r_{\star l}-z_{fl}),\
  \min_{y\in\mathcal Y_F\setminus\{z_f\}}\ \max_{l=1,2}(y_l-z_{fl})\right\},
 \qquad d_{\min}=\min_{z_f\in\mathcal P}d_{z_f}.
$$
The empty inner minimum is $+\infty$. Each different feasible vector is strictly worse in at least one coordinate, and the front is finite and interior, so $d_{\min}>0$. Every target in $z_f+[0,d_{z_f})^2$ is covered by $z_f$ and cannot be covered by any other feasible vector. Indeed one coordinate of the competitor exceeds or equals the corresponding upper edge. Two such squares cannot intersect since their two owners would both cover an intersection point. For the omitted distinct vectors $\mathcal M$ these squares lie wholly in the uncovered feasible region. Additivity gives
$$
 |\mathcal M|d_{\min}^2\le\sum_{z_f\in\mathcal M}d_{z_f}^2\le\Delta_H. \tag{25}
$$
For nonempty feasible output, every represented true Pareto vector survives exact dominance pruning. In mean nearest-neighbor Euclidean IGD the corresponding distances vanish, while the others are bounded by $D_f$. Thus
$$
 \mathrm{IGD}\le D_f\min\{1,\Delta_H/(|\mathcal P|d_{\min}^2)\}.
$$
Area and exclusive squares use the same coordinates. If distances use raw objectives, take $D_f$ in raw coordinates. The represented-vector count is unchanged by positive rescaling.

**Returned-design GD.** Let the only feasible vectors be $(0,0)$ and $(0,1/2)$ with both scores one. Estimate them by $(\epsilon,0)$ and $(0,1/2)$ for $0<\epsilon<1$. They form a strict trade-off. Their estimated union has area $1-\epsilon/2$, exceeding both $1-\epsilon$ and $1/2$. The optimum returns both. The true feasible area is one, the shortfall is zero, and the average distance of the two returned designs from the singleton front is $(0+1/2)/2=1/4$. Pruning by true dominance first gives zero GD. The integer witness uses $\epsilon=1/4$.

More generally, each returned feasible design off the true front has some Pareto dominator. If a representative of that dominator is returned and the estimated coordinates preserve the dominance including ties, the two cannot form a strict trade-off. Therefore GD is at most $D_f$ times the fraction of returned feasible designs off the true front lacking such a correctly ordered returned dominator. In particular complete front coverage and preservation of the weak coordinate orders force zero GD.

**Coupled recovery.** For each budget use the same infinite sequence of mandatory sites and two independent streams per site, one of mandatory pairs and one of all other observations. Within each stream use prefixes of independent calls from the stationary law. Choices of optional sites may vary with the horizon. A block at each due square $i_{\rm due}^2$ for $i_{\rm due}\ge6$, $i_{\rm due}^2\le N-2$, spends two calls. Even indices draw uniformly on the integer box, odd indices use structural proposals. For a general lattice the full-support subsequence can consist of independent draws from a fixed distribution assigning each site positive mass. In the box case the even indices are independent with site probability $1/|\mathcal X|$. Their number is asymptotic to $\sqrt N/2$. The strong law for their indicators and finiteness imply that every site receives at least a positive site-dependent multiple of $\sqrt N$ mandatory pairs eventually, almost surely. Reservations and processing a crossed threshold before another optional action ensure the funded sequence is consumed. Thus the full archive eventually equals $\mathcal X$ and $\min_i n_i\to\infty$.

For each site and stream, the prefix strong laws hold simultaneously for means and indicators. Combining any two prefixes of total length $n_i$ preserves these limits. A bounded prefix has vanishing weight, and both long prefixes have small error. For the mean rate, the finite-variance iid law of the iterated logarithm bounds each centered prefix sum of length $l$ almost surely by a random constant times $\sqrt{l\log\log(l+16)}$ for $l\ge1$, with a harmless positive constant inside the logarithms. The sum of the two square-root lengths is at most $\sqrt{2n_i}$. Hence, after positive objective scaling, the direct mean error is $O_{\rm a.s.}(\sqrt{\log\log n_i/n_i})$. Zero-variance streams have zero centered sums. The bounded working term in (6) contributes $O(1/n_i)$. These estimates hold for all horizon-dependent prefix lengths on the same probability-one event.

Put $n_{\min}=\min_i n_i$ once all designs are present. For fixed $c_0>0$ the maximum pre-coalescing error is $o_{\rm a.s.}(\tau_N)$ for $\tau_N=c_0 n_{\min}^{-1/4}$. Sort each objective separately and join adjacent gaps at most $\tau_N$. All observations of the same true level then lie within a single cluster. Unequal true levels have a strictly positive minimum separation whenever more than one level exists, so eventually adjacent different levels never join. Cluster averages converge to the common levels, and the weak coordinate orders, including all ties, are eventually exact. This proves $e\to0$.

The arrival ranks are bounded by $|\mathcal X|$, so the site radii tend uniformly to zero. The indicator laws and the positive finite minimum of $|\theta_i-\alpha|$ force the override to give every binary truth eventually. This uses the strong law across coupled budgets, independently of any particular finite-confidence event. With $\eta=0$, the discovery, confidence and failed-area terms vanish. By (21), $\Delta_H\to0$ almost surely. Eventually it is below $d_{\min}^2$, forcing $\mathcal M=\varnothing$ by (25). Eligibility excludes failed sites. Correct ordering and a strict antichain exclude dominated extras and duplicate objective vectors. Thus feasible hypervolume equals $H^\star$ and GD, IGD and CVR equal zero eventually almost surely. The proof uses bounded mean sharing and the direct site decision, so it does not require consistent extrapolation of the shared variance. $\square$

## Limitations

**Estimation.** Reference projection describes a quadrature distribution. It gives no bound on the residual or conditioning at the sampled sites. Equation (2) measures stabilization error. The deletion and dense inference costs hold the model fixed and exclude repeated fitting, block storage, proposals and simulation. The noise-free numerical diagonal remains in the deletion variance. Data-dependent centers, scales, axes, noise estimates and the blended mean require the discrepancy in (1) for comparison with fixed-feature prediction. The small-SSE detector is a working rule. The harmonic bound controls direct shrinkage only. Cell oscillation can persist, balanced interactions can have zero marginal signal, and a sparse pending node can delay later nominations. The Gaussian concentration and split guarantees require their stated conditional laws. Finite second moments alone give neither, and the split guarantee does not extend to general non-Gaussian or shifted-exponential noise. The clipped pair alternative is analytical. Smooth fits, finite Newton iterations and numerical quadrature introduce approximation error.

**Decisions and allocation.** Singleton innovations combine response noise, mean error and adaptive site selection. One-sided stress cannot exploit lighter tails. Predictive regret gives no guarantee for unresolved admissions. The stress coefficient is a local planning choice. The Gaussian update freezes geometry, features, quantile and weights. The guarded baseline can differ from the clipped one needed for Jensen's inequality. A trend-based shortlist can omit important residual improvements, and the exact corner increment ignores uncertainty in the objective geometry. Discovery is measured relative to the paid slate. The empirical allocation gap, scenario error and exclusion of sites concern different comparisons. The paired switch has a numerical tolerance and no significance guarantee. Neither variant bounds regret under repeated replanning. A long common suffix can reduce differences between the two actions.

**Coverage and evaluation.** Almost-sure recovery requires a finite lattice, well-defined decisions, separated event rates, divergent full-support mandatory sampling and common streams. It gives no finite-budget rate for the tested budgets. Deduplication (`M228–230, M288–291`) and sampling up to four entries (`A208–215`) permit the default policy to use paid sites alone when the candidate pool is empty. `ZeroRep` is a finite-budget control without mandatory pairs. Independent runs across horizons need a separate summability argument. The metric result uses exact reference vectors and the sampled law. Numerical dominance tolerances, approximate reference fronts, out-of-sample estimation and distribution shift can change the evaluated metrics. An empty report has zero area and CVR one. The synthetic distance routines then return infinity.

---

## Technical appendix. Code and formal verification traceability

The following locations refer to the implementation accompanying these proofs in `s_hetmoo_2026/s_hetmoo_scap/`. The abbreviations denote [M, mean_proposals.py](mean_proposals.py), [V, variance_event.py](variance_event.py), [A, acquisition_report.py](acquisition_report.py), [R, runner.py](runner.py), and [T, test_scap_hetkg.py](test_scap_hetkg.py). The imported [D, coverage_dp.py](../s_hetmoo_cov/coverage_dp.py) implements the report and [P, problems.py](../phase0_tan_errata/problems.py) implements evaluation metrics. The original mathematical specification is [SCAP Stage 0 review, sections 2–12A](../../workflow/01_brainstorm/attachments/SCAP_Stage0_Review.md). All Python ranges are inclusive. The prefixes M, V, A and R refer to the R3-Immediate files. The prefix H denotes the alternative `acquisition_report.py` obtained from [the Horizon patch](../../workflow/03_diagnosis/batch_021_scap_hetkg_stage2a_r2_slurm_pilot/attachments/SCAP_R3_Horizon.patch). M, V and R coincide between planners. In the acquisition file, A1–124 are unchanged, H125–143 correspond to A127–145, H144–147 implement deletion priority, and from A147 onward the Horizon line number increases by one. H164 and H166 change the compared plans.

[SCAPTheorems.lean](lean/SCAPTheorems.lean) uses `import Init`. In the table every Lean declaration is in namespace `SCAP`. “Analytical” denotes a derivation in the text. The kernel checks exact finite sums, algebra ordered by integer inequalities and finite grid geometry. The probabilistic theorems, numerical linear algebra and correspondence of source to formulas are mathematical arguments and source inspection. The linked [pytest check](lean/test_lean_scap.py) invokes Lean and validates the complete list of printed dependencies.

| Result or object | Source and precise role | Formal correspondence |
|---|---|---|
| A1, precommitment and event counts | R26–35, R77–112, R133–145. M11–42. R43–54 uses a private model for a pending prefix treated as singletons | Sampling law and predictability are premises. Block identities below |
| A2, reference and kernel | M60–88, M100–120, M127–136. Rounded Sobol nodes, SVD, Matérn projection, Gram solve, empirical center, scale and trend | `projection_leakage` (144–158), `orthogonal_projection_zero_leakage` (160–170). Gaussian conditioning analytical |
| Theorem 1, mean and SSE merge | M22–38. Block centering M29–31, pooled SSE M32–33, count and mean M34–35, fresh contrasts M37–38 | `welford_block_sse_identity` (126–137). Means use a common integer scale |
| Theorem 1, decomposition and (3) | M45–57, M122–136, M167–178. `compressed_nll` includes the contrast term omitted for fixed noise at M170 | `compressed_quadratic_decomposition` (110–121), `centered` (108). Determinants and integration analytical |
| Theorem 1, precision and prediction | M137–183, M185–199, M201–225. Inverse updates, rebuilds, deletion, covariance, trend screen and prediction | Fixed-model inverse and complexity analytical |
| Theorem 1, constraint mixture and covariance | M124–126, M189–191, M201–225. R122–131 supplies shared noise. A46–48, A217–220, A230–234 construct the projected covariance, diagonal lift and positive observation variance | Total variance and positive semidefiniteness analytical |
| Theorem 1, (1), refit discrepancy | M83–98, M122–136, M167–182, M201–225. R113–131 refreshes model and noise weights | Fixed-feature comparator analytical |
| Score, information and axes | V12, V17–33, V174–177, V198–213, V247–250. M185–187 gives the deletion residual in the score | Differentiation and expected information analytical |
| A3, fresh totals and clean stream | M29–41, V215–243, R92–114, R122–131. Local totals precede the exclusion of discretionary pairs from shared fits | `fresh_block_shrinkage_error_bound` (183–206) takes raw totals and degrees |
| Theorem 2, center and route A | V66–68, V72–74, V94–101, V104–118, V244–254. Pooled root, harmonic substitution, two pseudodegrees, inverse gamma | `fresh_block_shrinkage_error_bound` supplies the deterministic algebra of (4). KL, relative bound, concentration and rates analytical |
| Theorem 2, B/C and (5) | V15, V35–57, V104–152, V174–177, V257–262. B anchors, C linear units at V120 and V142–143, smooth ridge, weighted centering, QR, damped Newton, prediction | Convexity, coercivity and discrepancy analytical |
| Split selection and testing | V59–92, V194–196, V251–252. V11 and V155–161 define the seven-scale mixture. V179–193 tests completed prefixes, through the first whole block reaching or exceeding 16 degrees, and charges each panel once | Predictable likelihood ratios, domination, Ville's inequality and error spending analytical |
| Site blends (6) | V219–245, V257–262. M201–215. Shared clipping, site weights and deterministic branches | `section10a_site_blend_error_bound` (208–213), `section10a_mean_blend_error_bound` (215–218) |
| Theorem 3, physical event and (7) | M36, R86–107. [Synthetic law](../benchmarks/synthetic_suite.py) 257–276 evaluates a quantile margin with numerical tolerance and uses Gaussian or shifted exponential errors | `margin_lipschitz_sqrt_and_floor` (222–236). Quantile interpretation analytical |
| Gaussian integrations (9) | V13–14, V94–101, V114–117, V273–316, V353–354, V359. Site variance nodes and both integration orders | Gaussian identities and numerical quadrature analytical |
| Empirical stress and mixture (8) | R86–107, R141–142, R153–154. V324–338 updates singleton innovations and all event losses. V344–347 uses clean rows and forecasts. V352–361 gives the strict tail count, stress cap, score and clipping | One-sided inequality and telescoping product analytical |
| Direct site decisions | V318–321, V340–342, V348–350. R153 counts unresolved admissions | `section11_site_guard_soundness` (238–245). Simultaneous Hoeffding event analytical |
| Scores (10), recurrence (11) | A4, A38–44. D64–118, D121–154, D165–176, D186–250. Strict comparisons, abstention, reconstruction, deletion | `Legal` (492–494) and `W` (496–497) represent eligibility and the scaled envelope. Recurrence and witness existence analytical |
| A4, proposals and slate | A8–27, R65–85 and M233–252 set initial and mandatory sampling. M255–291 generates snapped sweeps and local moves. A184–187 computes incremental area. A195–217 screens, reranks and combines up to 16 fresh and 47 paid sites | Conditional slate and strip argument analytical. Objective-only control at A169–181 and A221–224. Restricted allocations at A235–238 |
| Marginal anchoring | A38–48, A70–83, A198–200, A218–220, A225–234. M189–191, M201–225, V264–271, V344–361 | Projection, independent components and normal quantile identity analytical |
| Proposition 1, (12) | A50–64, A70–94, D98–118. Feasible covering sets, opening status, densities | `architecture1_pointwise_density_change_and_binary_identity` (286–306). Conditional expectation and optimization analytical |
| Discovery (15), relaxation (16), convexity (13) | A46–94. Joint label draws A80–81, exact target cells A50–64, local-only restriction A82–83 | Bivariate normal integral, chord and convex extension analytical |
| Marginal gains (17), priority and gap (14) | A96–148, A235–240 and H104–149. R146–150 averages the pre-comparison gaps. A125–126 and A146–147 use initial gains. H144–148 uses single-occurrence deletions | `convex_subgradient_optimality_gap` (308–317). Gradient and budget linear minimum analytical |
| Proposition 2, (18)–(20) | A46–48, A66–67, A85–94, A150–167, A190–193, A239–247. H151–168, H240–248. R58–59, R79–85, R141–150. A163–165 compares individual blocks and H164–166 compares complete plans with a common suffix on 32 paired draws | Gaussian conditioning, common baseline, paired concentration and decision error analytical |
| A5, Theorem 4, (23)–(24) | A29–44, D112–118, D186–236. Full paid report, normalized coalescing, strict antichain and probability cutoff | `grid_union_sandwich` (476–487), `witnessLower` (499–522), `reportUpper` (524–551) |
| Theorem 4, (21)–(22) | A38–44, R133–139, R182–193, D64–95. Utility uses normalized coordinates, hypervolume uses raw coordinates | `theorem4_pathwise_dp_frontier_inequality` (584–613), `theorem4_utility_shortfall_identity` (616–619) |
| Exclusive squares (25), GD example | R180–193, P130–154, P169–205. T `test_returned_design_gd_includes_dominated_feasible_report` fixes the returned designs. GD includes all feasible returns, while pruned GD and IGD use the nondominated set | `theorem4_disjoint_square_igd_bound` (641–659), `theorem4_gd_counterexample` (670–688). Square ownership and metric conversion analytical |
| Coupled recovery and execution domain | A8–36, A201–220. M201–210, M228–230, M288–291. V318–321, V348–350. R65–69, R77–110, R133–145. R169–178 evaluates operational reports after optimization | Strong laws, iterated-logarithm rate, guarded classification and coalescing analytical. Uses (21) and (25) |
| Kernel dependency reports | `lean/SCAPTheorems.lean` 690–705 | Sixteen `#print axioms` commands, checked by `lean/test_lean_scap.py` |

### Reading the scaled statements

The finite sums use independent integer units for the measured response, probability and area. A common response scale can include the denominators of both block means. For the projection, the formal arrays are $A_Q$ and $K_0A_Q$, and the solve uses coefficient numerators with a positive common denominator. A residual column has projection $\gamma$ times the coefficient numerator after clearing that denominator. For the variance theorem the deviation and center bounds are inputs to a deterministic inequality. For the guard the input is the simultaneous good event at one site and count.

In the density theorem a bit is unscaled and a probability is an integer numerator over a common denominator. Subtracting the cutoff numerator gives the density numerator. In the grid proof distances are measured back from the reference corner, so the extent of a rectangle in one direction is the reference coordinate minus the design coordinate. A nonpositive extent gives no covered cells. The strict witness and its comparison with the selected score are supplied to the pathwise theorem. It derives (23), applies (24) twice and combines the bounds with all terms multiplied by the positive numerator of $\beta$. In the utility identity the probability denominator is the sum of the two numerators. The square theorem sums disjoint cell charges under the uncovered capacities. The GD witness has length unit $1/4$ and area unit $1/16$. Its estimated union occupies 14 cells versus 12 and 8 for the singletons, and its true union occupies all 16 cells. The two distances sum to two length units, so mean GD is exactly $1/4$.
