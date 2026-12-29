# SCAP-HetKG for chance-constrained discrete multiobjective simulation

## Estimation, allocation, and finite-budget frontier recovery

A replication pair has two effects. Its mean informs the response surface, and its difference informs the noise variance. The second effect can change which *other* designs are worth reporting. The opportunity cost is the feasible area that could have been discovered by opening new designs. We express both effects in units of terminal coverage. Theorems 1–3 establish the statistical inputs. Proposition 1 prices openings and replications under one budget, and Proposition 2 compares the reoptimized reports after an opening and a revisit of equal cost. Theorem 4 gives a pathwise guarantee for the report, including when its geometry and scores have both been estimated.

## Master symbol table

Both objectives are minimized. A subscript on a function denotes evaluation at the corresponding site unless it indexes a model, output, block, or time explicitly. Hats denote estimates, primes on probabilities denote updates after a plan, and $[a]_+=\max(a,0)$. The tables use the program's field names for stored quantities. The final appendix gives source locations. Quantities identified as analytical enter a proof or describe a reference experiment. The output index $o$ is one-based here and zero-based in Python. Local notation distinguishes the block index $b$ from the scalar probit shift, the sub-Gaussian scale $R$ in Theorem 1 from the pooled variance in Theorem 2, and the shift variance $C$ from the high-confidence set in Theorem 4.

| Symbol | Meaning | Computational counterpart |
|---|---|---|
| $\mathcal X,x,i,o$ | Finite lattice, design, site index, output index in $\{1,2,3\}$ | `prob`, `x_int`, `Archive.index`, output column |
| $N,t,\mathcal H_t$ | Total call budget, calls observed, available history including randomization used for the next decision | `budget`, `t`, optimizer state |
| $b,x_b,r_b,k_b,T_b$ | Block, its site, size, contrast degrees $r_b-1$, within-block sum of squared deviations for one output | `x,r`, `Archive.blocks` |
| $Y_s,G,\mu_o,v_o,\sigma_o$ | One scalar response at call $s$, third response, physical means, variances and standard deviations $\sqrt{v_o}$ | `Y`, third column, simulator law |
| $m,n_i,\bar Y_i,S_i,E_i$ | Distinct paid sites, site count, mean, all-call centered sum of squares, exceedance count | `len(a.n)`, `n,ybar,S,E` |
| $\tau,\alpha,\theta_i,F_i,\mathcal F$ | Physical threshold, tolerated probability, $\Pr(G>\tau\mid x_i)$, indicator $\mathbf1\{\theta_i\le\alpha\}$, feasible sites | `tau_e,alpha`, event, evaluation labels |
| $\Phi,\phi,\bar\Phi,\Phi_2,z$ | Standard normal cdf, density, survival function, bivariate standard normal cdf, $\Phi^{-1}(1-\alpha)$ | `ndtr,ndtri` and analytical functions |
| $g_i^{\rm phys},\bar\theta_i,p_i^{\mathrm{post}},\tilde p_i,p_i^{\mathrm{grd}}$ | Physical Gaussian margin $\mu_3+z\sigma_3-\tau$, predictive exceedance, exact posterior feasibility, pre-guard mixture, guarded score | First three analytical, then `p` in `Event._scores` and `Event.predict` |
| $\delta_\mu,\delta_v,\delta_B,\delta_{\rm mc}$ | Error allocations for mean, variance, site events and scenario integration | Analytical, except `guard(delta=.05)` |
| $Q,B,K_0,\Gamma,\gamma,K^\perp$ | Quadrature mass matrix, retained basis, base kernel, constraint Gram matrix, stabilization, residual covariance | Uniform masses on `ref`, `basis,_matern,gram`, $10^{-10}$, stabilized and scaled in `_residual` |
| $K,m_0,d_i,D_v,C_y,P,a$ | Prior covariance, center, $v_i/n_i$, diagonal of these noises, site-mean covariance, precision and precision times centered observations | `kernel,center,d`, `diag(d)`, matrix factored in `_factor`, `P,a` |
| $U,U',s_{\rm out},a_{\rm res},p_B$ | Normalized designs, output scale, residual amplitude, retained basis size including intercept | `normalize,scale,amplitude,B.shape[1]` |
| $s_v,I_v,Z,h_\perp$ | Variance score, expected information, nuisance columns, residualized dictionary column | `score_info,nominate` |
| $A_Q,C_U,\Psi_{jt},K_{jt}$ | Weighted reference basis, reference-weighted query cross-kernel, sampled features and their call-level Gram matrix | `QB`, cross-kernel in `_residual` and analytical ridge comparison |
| $j,\rho_j,\varphi_j,w_j,B_j,r_j,b_j$ | Fixed mean model, assigned mass, feature, coefficient and norm bound, approximation residual and uniform bound | Analytical comparison family |
| $\lambda,R,V_{jt},d_{jt},\check\mu_{jt}$ | Ridge penalty, sub-Gaussian scale, regularized feature Gram matrix, leverage norm, fixed ridge prediction | Analytical comparator for `MeanModel.predict` |
| $\mathcal C,\pi_{\mathcal C},K_{\mathcal C},T_{\mathcal C},\kappa$ | Variance cell, predetermined mass, contrast degrees (also $k_{\mathcal C}$), contrast total and weight of center | `_leaf`, analytical mass, `K,T` in `_Channel`, two pseudodegrees |
| $R,u_{\mathcal C},m_{\mathcal C},\epsilon_v$ | Pooled root, floored cell average, harmonic center, lower floor | `root` in `Variance.fit`, `u` and return value in `_center`, $\epsilon_v=10^{-12}$ |
| $V_{\max},\ell_{\mathcal C k},\omega_{\mathcal C},\tilde v_{\mathcal C},\mathcal R_{\mathcal C}(x)$ | Variance envelope, log penalty, within-cell oscillation, untruncated cell estimate, error bound | Analytical bounds and `exp(initial)` in `_Channel` |
| $l,k_j,T_j,v_j,u_*,E$ | Per-output panel number, fresh degrees, total, frozen child forecast, pooled panel estimate and split e-value | `tests[o], k[idx], t[idx], v, null`, `gain` equals $2\log E$ on two-sided panels with $u_*>0$ |
| $f_{s,k},Z_n,\sigma,\mathcal H_{\rm nom}$ | Density of $s\chi^2_k$, likelihood ratio to truth, local panel stopping time, history at nomination | Analytical split proof, `idx` selects the stopped panel |
| $\mathcal L_v,\mathbf k,D,\Psi$ | Variance loss, block degrees, cell indicators, retained smooth columns | `contrast`, `k`, first and remaining columns of `X` in `_Channel` |
| $D_b,M_Y,B_D,u_k$ | Pair contrast, response range length, conditional second-moment bound for the contrast, clipping level | `T` for pairs, analytical extensions |
| $\zeta,\psi,\kappa_s,v_{\rm sh},\mu_{\rm sh}$ | Log variance, smooth features, site weight, bounded shared variance and mean | `eta,smooth`, 16, `v` before site blending, `gp` |
| $k_i^{\rm site},\bar D_i,X_v,a_{\mathcal C},b_\psi$ | Site degrees and contrast average, contrast design matrix, cell intercepts, smooth coefficients | `Variance.K`, raw site total divided by positive degrees, `_Channel.design`, `theta` in `contrast` |
| $\hat v_i,\hat\mu_i,\hat\sigma_i$ | Site variance and mean after blending, fitted noise standard deviation | `Variance.predict`, `MeanModel.predict`, square root of site variance |
| $\Pi,r_v,L_v,h_{\rm cell},r_{\rm dim},K_{\rm df},\ell_{\max}$ | Coordinate map, variance approximation residual, Lipschitz constant, cell width, support dimension, total contrast degrees, maximal log penalty | Analytical rate parameters |
| $e_\mu,e_v,s_0$ | Mean and variance error allowances, positive lower bound for standard deviations | Analytical |
| $z_{\rm phys},\hat z,s_g$ | Physical standardized quantile, estimated quantile, spread of a normal margin belief | Analytical sign comparison |
| $\bar\theta_G,\bar\theta_T,p_G,p_T,L_G,L_T,L_{\rm mix}$ | Gaussian and calibrated probit exceedance forecasts, design scores, cumulative expert losses and mixture loss | `tg,tt,pg,pt,loss[0],loss[1],mix_loss` |
| $m_G,s_G,\mu,s,v,V_\ell,w_\ell$ | Conditional mean location and spread, frozen values, fitted noise variance, site variance nodes and weights | First two analytical, then `mu,sd,v,V,w` in `Event._scores` |
| $d,h,r,y_j,q_j,\lambda_j$ | Predictive scale, clipped signed margin, noise fraction in standard-deviation units, signed exceedance, signed probit index, inverse Mills ratio | `d,rows`, $2$ times `Event.y` minus one, `q,mills` |
| $b,L(b),\hat b,C$ | Shift in noise standard deviations, penalized probit loss, mode, inverse curvature | `probit`, `Event.beta[0]`, `Event.cov[0,0]` |
| $B_T,\hat\theta_{in}$ | Gaussian shift draw, empirical exceedance rate after $n$ visits | Analytical integration and `E/n` in `guard` |
| $l_{\chi s},\mathcal L_{\chi t},w_G,w_T$ | Probability assigned to the observed bit, cumulative product, normalized expert weights | `likelihood`, `exp(-loss)`, `softmax(-loss)` |
| $j_i,w_i^B,b_{in}$ | First-arrival rank, site mass and probability radius at count $n$ | `i+1` in `Event.predict`, `w,b` in `guard` |

| Symbol | Meaning | Computational counterpart |
|---|---|---|
| $f_i,\hat f_i,r_\star,R_i,A_i$ | Scaled true and estimated objective vectors, reference $(1,1)$, anchored rectangle $[f_i,r_\star)$, area | `hv_ref` normalization, `f,geom,area` |
| $L_1,L_2,A$ | Widths and area $L_1L_2$ of an enclosing rectangle | Analytical, includes any negative coordinates |
| $D,S,H(E),\widehat H(E),H^\star$ | Paid archive, report, true and estimated union areas of a set $E$, $H(\mathcal F)$ | `a,sol.indices`, hypervolume |
| $p_i,\beta,c,q_i,U_{\rm cov},W,W^*$ | Current score, risk parameter $1/4$, cutoff $1-\beta$, density $(p_i-c)/\beta$, realized utility, sharp lower expectation and its optimum | `p,beta_risk`, `1-beta`, `q,u_cov,evaluate_sharp_w,solve` |
| $H_F,\mathcal I(u,F),V_{lr}^{\rm dp}$ | Feasible union area, feasible covering set of a target, optimal interval score | `discovery` cells and the imported selector's `inside` |
| $\mu_{\rm scr},s_{\rm scr},\sigma_{\rm scr}$ | Screening mean, its standard error, working noise standard deviation | Third-output `mu,sd` from `screen` and `sigma` in `choose` |
| $\mathcal D,O_0,O(\mathbf n),H_{\rm rem}$ | Fixed planning slate, paid members, paid members after allocation, discretionary call budget | `X,paid,opened,H` |
| $\mathbf n=(n_i^s,n_i^p)_i,\mathcal B,D_{\rm miss},J$ | Singleton and pair counts, relaxed budget set, expected missed area, convex objective | `n,b` in `Plan.state`, budget in `greedy`, `discovery,Plan.value` |
| $w,\Lambda,\Sigma,h_i,d_i^0,I_{\mathfrak a}$ | Gaussian planning factors, precision, covariance, margin loading and offset, information of action type $\mathfrak a$ | Analytical factor representation of `Plan` |
| $g_i^{\rm pl},g_i,v_i^g(\mathbf n),z_i^g,\rho_i^g$ | Random planning margin, its anchored mean, posterior margin variance, standardized negative mean, correlation of posterior copies | Affine law, `Plan.g`, `v` in `value`, negative of `z` in `Plan.__init__`, analytical correlation |
| $X_{vi},\hat b_v,V_b,\lambda_i^v$ | Query design row, fitted log-variance coefficients and covariance, site derivative | `X, c.theta, c.cov` and row rescaling in `log_cov` |
| $z_*,t_i,D_t,\nu_i$ | Shifted quantile coefficient, log-variance tangent, tangent diagonal, positive mean-observation variance | `z` in `choose`, `Plan.t`, analytical diagonal, `Plan.noise` |
| $M,L,K_g,M_{\mathbf n},L_{\mathbf n}$ | Projected mean and log-variance covariances, planning margin covariance, posterior component covariances | `Plan.M`, `L` before any local restriction, `Plan.K`, `Plan.state` |
| $\mathbf g_J,\xi_{\rm lin}$ | Allocation subgradient and linear optimality gap | `gradient,gap` |
| $\omega_i^g,\lambda_i^g,d_i^{\rm miss},u_i^g$ | Risk weight, derivative weight, missed mass incident to a site, marginal mean-information benefit | `Plan.w` and `w,disc,mean` in `gradient` |
| $\pi,a_{\rm pre},b_{\rm suf},r(a),d(a)$ | Funded plan, fixed prefix, common suffix, block cost and prior paid flag | `plan`, `[first]` or `[alt]`, empty suffix in `compare`, `1 + a // m`, `paid[a % m]` with `m = Plan.m` |
| $\mathbf a,H_{\mathbf a},R_{\mathbf a},C_{\mathbf a},\Sigma_{\mathbf a},K_{g,\mathbf a}$ | Evaluated plan, observation matrix, error and observation covariances, final factor and margin covariances | `actions`, analytical observation law, `post` for final margin covariance |
| $H',W_t^*,\mathrm{KG},L_{\rm mc}$ | Evaluated cost, common paid-slate baseline, expected optimized increment, scenario count | Cost of first block, `incumbent`, average of `Plan.kg`, 32 rows of `normals` |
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

**A3. Variance information.** For the Gaussian bound, conditional replications are Gaussian with $0\le v(x)\le V_{\max}<\infty$. The candidate cells have positive predetermined masses summing to at most one, covering every transform, cut and path reused on past outcomes. A new outcome-dependent map may instead be frozen and evaluated on fresh data with its own allocation. The two pair alternatives below require, respectively, a known bounded response range or a known bound on the conditional second moment of the pair contrast. Correct deterministic declarations are assumed when using exact zero variance. Site blends use bounded working predictions and fixed positive weight. Error allocations are divided among outputs, families and epochs whenever simultaneous claims are made.

**A4. Planning experiment.** Conditional on the current history, the slate and rectangles are fixed, each call is charged once, and a plan is open loop. For the expected-loss statement there is a joint law of the labels and future observations with exact posterior marginals. The Gaussian refinement uses Gaussian factors $w$, fixed affine margins $g_i^{\rm pl}=h_i^\top w+d_i^0$ and labels $F_i=\mathbf1\{g_i^{\rm pl}\le0\}$ under that law. Linear Gaussian observation blocks have deterministic information and positive definite noise covariances. Their errors are mutually independent and independent of $w$. For scenario guarantees the menu and suffix have been fixed before the independent comparison draws. Dependence across alternatives within a draw is permitted.

**A5. Geometry and recovery.** The pathwise result requires a finite archive, positive objective scaling, common lower coordinate bounds for true and estimated corners defining the box up to the reference, and an eligible strict-antichain report within $\xi\ge0$ of the full optimum. Empty rectangles contribute zero. The metric conversion uses a nonempty exact finite feasible front strictly inside the reference corner. For almost-sure recovery also assume $\theta_i\ne\alpha$ at every site, common independent simulation streams across budgets as specified below, divergent full-support mandatory sampling, well-defined optional decisions, no report cap, and $\xi_N\to0$. The pathwise result itself has no sampling or calibration requirement.

## Theorem 1. Reference-orthogonal mean estimation after compression

**Statement.** Under A1–A2 the declared reference identifies a unique trend coefficient, and the exactly conditioned residual has zero projection on every retained basis column. For the fixed scalar Gaussian experiment, the full observation likelihood reduces exactly to site counts, means and centered sums of squares. Given the summaries, dense site inference costs $O(m^3)$ operations and $O(m^2)$ storage. With precision available, all fixed-model leave-one-design-out predictions cost at most $O(m^2)$. Under the concentration premises of A2, with probability at least $1-\delta_\mu$, simultaneously over models, times and test designs,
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

For a query block with cross-covariance $K_{\rm cross}$ to the archive, the same Gaussian residual calculation gives conditional mean $m_0+K_{\rm cross}a$ and covariance $K_{\rm query}-K_{\rm cross}PK_{\rm cross}^\top$, where $K_{\rm query}$ is its prior covariance. At paid noisy sites $KP=I-D_vP$ gives mean $\bar Y-D_va$ and covariance $D_v-D_vPD_v$. These are the GP quantities before mean blending. The fitted working standard deviations retain the GP covariance formula.

**Variance nomination.** Differentiating the *log* likelihood in $\log v_i$ uses $\partial_i C_y=d_i e_i e_i^\top$ for coordinate vector $e_i$ and $\partial_iP=-P(\partial_i C_y)P$. The score and fixed-design information are
$$
 (s_v)_i=\tfrac12[S_i/v_i-(n_i-1)+d_i(a_i^2-P_{ii})],\qquad
 I_v=\tfrac12[\operatorname{diag}(n_i-1)+D_v(P\circ P)D_v].
$$
Indeed the contrast variance contribution uses $\operatorname{Var}(S_i/v_i)=2(n_i-1)$, and Gaussian fourth moments give $\operatorname{Cov}(a_i^2,a_l^2)=2P_{il}^2$. The two parts are independent in this calculation. The dictionary removes the current nuisance span by $h_\perp=h-Z(Z^\top I_vZ)^\dagger Z^\top I_vh$. The ratio $(h_\perp^\top s_v)^2/(h_\perp^\top I_v h_\perp)$ ranks informative columns with positive denominator. In the implementation (`V20–32, V186–201`), a column score is evaluated only when $h_\perp^\top I_v h_\perp > 10^{-12}$ (otherwise set to zero), each coordinate axis receives the maximum score across its five dictionary columns, only axes with axis-maximum score $> 10^{-14}$ are retained, and at most four axes are nominated per refresh. The split search uses their union with the current axes (`V182–184`). The held-out residual already occurs in the score. No additional observation is created.

**Uniform prediction bound.** On a finite lattice work in the finite span of the features. Stack the chosen rows in $\Psi_{jt}$, so $K_{jt}=\Psi_{jt}\Psi_{jt}^\top$, $V_{jt}=\lambda I+\Psi_{jt}^\top\Psi_{jt}$ for $\lambda>0$, $d_{jt}(x)=\|\varphi_j(x)\|_{V_{jt}^{-1}}$ and $\check\mu_{jt}(x)=\varphi_j(x)^\top V_{jt}^{-1}\Psi_{jt}^\top Y$. Here $\|u\|_{M_0}^2=u^\top M_0u$. The normal equations also compress exactly since $\Psi_{jt}^\top\Psi_{jt}=\sum_i n_i\varphi_j(x_i)\varphi_j(x_i)^\top$ and $\Psi_{jt}^\top Y=\sum_i n_i\bar Y_i\varphi_j(x_i)$. Suppress $j,t$ in the following calculation. For noise vector $\varepsilon$ and fixed vector $u$, predictability and A2 make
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
* **C.** Within each supported cell subtract $\sum_{j\in\mathcal C}k_j\psi_j/K_{\mathcal C}$ from each smooth row. This gives zero degree-weighted cell sums. Pivoted QR selects independent columns for the joint fit. Equation (5) retains the discrepancy of this entire surface from a constant cell estimate. All three routes use an inverse-gamma law of shape two and scale one before the first contrast.

**Forward split test.** For A and C on a noisy channel with splitting enabled, the search uses raw coordinates and, for profiles, additional cosine coordinates. Candidate cuts are $.25,.5,.75$. Each child must have at least six degrees from at least two distinct sites. Fit the parent and both children by the harmonic formula. A positive in-sample improvement can nominate one split. The node, cut and two fitted child variances are then frozen. No other split changes that output's tree while the test is pending.

Only subsequent eligible blocks visiting the nominated node enter the panel. It ends at the first **whole** block bringing its cumulative degrees to at least 16, including any overshoot. Let $l$ be one plus the number of completed panels for this output. Every completed panel advances the counter, including a one-sided or all-zero panel. Let $v_j>0$ be the frozen forecast for the side of block $j$, and set $u_*=\sum_j T_j/\sum_j k_j$ on the panel. Accept only if both sides occur, $u_*>0$ and
$$
 2\log E
 =\sum_j\left[k_j\log(u_*/v_j)+T_j(1/u_*-1/v_j)\right]
 >2\log\!\left(\frac{3l(l+1)}{.05}\right).
$$

Condition on the history at nomination, including the chosen node and forecasts. Under the null of common variance $s>0$ on this node, the conditional density of $T_j$ at $t>0$ is
$$
 f_{s,k_j}(t)=\frac{t^{k_j/2-1}\exp[-t/(2s)]}{(2s)^{k_j/2}\Gamma(k_j/2)} .
$$
At each future block the site, eligibility, side and degrees are predictable. Use factor $f_{v_j,k_j}(T_j)/f_{s,k_j}(T_j)$ for a panel visit and one for skipped blocks. The conditional expectation of each ratio given the full pre-block history is the integral of $f_{v_j,k_j}$, hence one. The product $Z_n$ over the next $n$ blocks is therefore a nonnegative martingale starting at one. A terminated experiment can be extended by factors of one.

Let $\sigma$ be the first crossing of 16 local degrees, infinite if never reached. For a two-sided panel with $u_*>0$ the likelihood $\prod_j f_{a,k_j}(T_j)$ over $a>0$ is maximized at $a=u_*$ by differentiation. The numerator $\prod_j f_{v_j,k_j}(T_j)$ divided by this maximized likelihood gives the displayed $E$ and is at most $Z_\sigma$. Assign $E=0$ on incomplete, one-sided, or all-zero panels. For every integer $n\ge0$, bounded stopping gives $\mathbb E[Z_{\sigma\wedge n}\mid\mathcal H_{\rm nom}]=1$. Since $E\le\liminf_n Z_{\sigma\wedge n}$ also on noncompletion, conditional Fatou gives $\mathbb E[E\mid\mathcal H_{\rm nom}]\le1$. Conditional Markov bounds the false acceptance probability by $.05/[3l(l+1)]$. A zero-variance null yields only zeros and cannot pass. For each output no new attempt can begin until the pending one completes, so each $l$ identifies at most one attempt. Averaging over nomination histories and summing over all three outputs and $l\ge1$ costs at most $.05$, since $\sum_l1/[l(l+1)]=1$. Independence across outputs is unnecessary. This split error allocation is separate from the site decisions below.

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

For nested independent pairs at a site, the strong law with $E D_b=v_i$ and bounded sharing gives consistency as $k\to\infty$. For the implemented pooled totals, within any one continuing run the Gaussian bound applies to all completed blocks, including initial triples. Across horizon-specific runs a sufficient condition is $k_i^{\rm site}\gtrsim\sqrt N$ eventually and Gaussian or bounded responses. Allocate errors proportional to $N^{-2}$ to singleton cells at each horizon. The logarithm is $O(\log N)$ because $k_i^{\rm site}\le N$. For bounded responses use the pair bound after removing the finitely many initial triples, whose contribution is $O(1/k_i^{\rm site})$ under the common streams below. Summability gives eventual convergence almost surely. Positive-variance channels eventually have increasing unbounded site SSE under those streams, so the small-SSE inference of determinism ceases. For other tails the pooled assertion needs a law of large numbers for those totals. Nested mandatory pairs alone suffice for their own estimator.

For $v=v_0\circ\Pi+r_v$ with positive Lipschitz constant $L_v>0$ of $v_0$, the oscillation is at most $L_v\operatorname{diam}(\Pi\mathcal C)+2\|r_v\|_\infty$ by subtraction. In a **pre-saturation** regime on a regular $r_{\rm dim}$-dimensional support partitioned at width $h_{\rm cell}$ (before the finite lattice $\mathcal X$ saturates and allowing the cell count to grow, unlike the implemented depth-$\le 2$ tree capped at four leaves in `V75`), if cell contrast counts are comparable to $K_{\rm df}h_{\rm cell}^{r_{\rm dim}}$ for $K_{\rm df}$ pure-error degrees and $\ell_{\max}$ bounds the logarithms, then apart from the approximation residual and fixed shrinkage with bounded center, (4) has order
$$
 L_v h_{\rm cell}+
 O\!\left(\sqrt{\frac{\ell_{\max}}{K_{\rm df}h_{\rm cell}^{r_{\rm dim}}}}
 +\frac{\ell_{\max}}{K_{\rm df}h_{\rm cell}^{r_{\rm dim}}}\right).
$$
Equating the linear and square-root terms gives pre-saturation width $(\ell_{\max}/K_{\rm df})^{1/(r_{\rm dim}+2)}$ up to constants and cell count of order $(K_{\rm df}/\ell_{\max})^{r_{\rm dim}/(r_{\rm dim}+2)}$. The remaining stochastic term is then of squared order. With only order $\sqrt N$ degrees the budget exponent halves. On any finite lattice $\mathcal X$, once every active site accumulates growing direct contrasts, the site blend (6) governs asymptotic convergence rather than unbounded cell subdivision. More generally, uniform cell consistency follows if the maximum oscillation, log-to-count ratio and relative shrinkage error vanish on all required cells. For almost-sure premises, the probability of failure of convergence is bounded by each positive $\delta_v$ via (4), hence is zero. A jump across a cell or lack of support can keep the first two terms large. $\square$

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
Under A1 the direct site decisions below make no false positive or false negative override with probability at least $1-\delta_B$, simultaneously over all sampled sites and counts within the run.

### Proof

**Three probabilities.** The physical event is strictly $G>\tau$. Conditional on the unknown site law the probability of that event is $\theta_i$. Conditional on data, $\bar\theta_i=E[\theta_i\mid\mathcal H_t]$ predicts one further call, whereas $p_i^{\mathrm{post}}=\Pr(\theta_i\le\alpha\mid\mathcal H_t)$ classifies the design under a specified belief (approximated in operation by the pre-guard mixture score $\tilde p_i$ and safeguarded by the Section 11 score $p_i^{\mathrm{grd}}$). At $\alpha=.05$ a point mass at $.04$ and equal masses at $.01,.07$ both give $.04$ predictive exceedance, but give exact design probabilities $p_i^{\mathrm{post}}$ of $1$ and $1/2$, on opposite sides of $c=.75$.

For a physical Gaussian with positive variance, solving $\bar\Phi((\tau-\mu_3)/\sigma_3)\le\alpha$ gives $g_i^{\rm phys}\le0$. With zero variance this reduces to $\mu_3\le\tau$. Let the working conditional law of the latent mean given variance $v$ have Gaussian mean $m_G(v)$ and standard deviation $s_G(v)$. Convolution with the independent next-call error, followed separately by integration of the latent feasibility indicator, gives
$$
 \bar\theta_G=E_v\bar\Phi\!\left(\frac{\tau-m_G(v)}{\sqrt{v+s_G(v)^2}}\right),
 \qquad
 p_G=E_v\Phi\!\left(\frac{\tau-m_G(v)-z\sqrt v}{s_G(v)}\right). \tag{9}
$$
Zero predictive variance uses the strict exceedance indicator. Zero latent variance uses the inclusive feasibility indicator. The working calculation freezes the fitted mean and uncertainty across variance nodes. It transforms a shared variance draw by adding the site total divided by $k+16$ and multiplying the shared draw by $16/(k+16)$. Route A uses 32-point Legendre integration over inverse-gamma quantiles. The smooth fits use 64-point Hermite integration of the Gaussian log scale. For a steep feasibility integrand the routine can condition on the latent mean instead. For $z>0$ it integrates the variance cdf up to $((\tau-\mu_3)/z)^2$ on $\mu_3\le\tau$, and for $z<0$ it uses the complementary tail on the opposite side. Both orders follow from integrating the same indicator. For $z=0$ variance drops out of the feasibility test.

**Error transfer.** For nonnegative standard deviations $\sigma_a,\sigma_b$,
$$
 |\sigma_a^2-\sigma_b^2|=(\sigma_a+\sigma_b)|\sigma_a-\sigma_b|
 \ge |\sigma_a-\sigma_b|^2 .
$$
When both exceed the floor, their sum is at least $2s_0$. Substitution and the triangle inequality give (7). A true margin outside the resulting symmetric band has the correct plug-in sign. Under a normal belief with mean $\hat g_i^{\rm phys}$ and spread $s_g$, the test $p_i\ge c$ is equivalent to $\hat g_i^{\rm phys}+\Phi^{-1}(c)s_g\le0$, also at $s_g=0$. For a location-scale law with standardized generalized $(1-\alpha)$ quantile $z_{\rm phys}$, the error in replacing $\mu_3+z_{\rm phys}\sigma_3-\tau$ by $\hat\mu_3+\hat z\hat\sigma_3-\tau$ is bounded by
$$
 e_\mu+|z_{\rm phys}|\sqrt{e_v}+\hat\sigma_3\,|\hat z-z_{\rm phys}|.
$$
The last term explicitly charges quantile error. For example, the centered unit exponential has $.95$ quantile $-\log(.05)-1$, approximately $1.996$, versus $1.645$ for the standard Gaussian. Equal means and variances can therefore give opposite feasibility labels.

**Calibrated probit expert.** Freeze the fitted constraint mean $\mu$, its standard error $s$ and working noise variance $v$ before each block. For each observation $j$ in that block store the same two features and the individual sign
$$
 d=\max(10^{-6},\sqrt{v+s^2}),\qquad
 h=\operatorname{clip}((\mu-\tau)/d,-6,6),\qquad
 r=\sqrt v/d,\qquad y_j=2\mathbf 1\{G_j>\tau\}-1 .
$$
Only the scalar shift $b$ in noise standard deviations is fitted. At openings with $s\gg\sqrt v$, $r$ is small. Put $q_j=y_j(h_j+r_j b)$ and $\lambda_j=\phi(q_j)/\Phi(q_j)$. Differentiation of the penalized negative log likelihood gives
$$
\begin{aligned}
 L(b)&=\tfrac12 b^2-\sum_j\log\Phi(q_j),\\
 L'(b)&=b-\sum_j y_j r_j\lambda_j,\\
 L''(b)&=1+\sum_j r_j^2\lambda_j(\lambda_j+q_j)\ge1.
\end{aligned}
$$
Indeed $\phi(q)+q\Phi(q)=\int_{-\infty}^q(q-u)\phi(u)\,du>0$. The loss is strictly convex and coercive since $L(b)\ge b^2/2$. Its unique minimizer $\hat b$ has inverse curvature $C=1/L''(\hat b)\in(0,1]$. Log CDFs and the corresponding log density ratio give the numerical Newton derivatives. The initial mode and variance are zero and one.

In the Laplace approximation let $B_T\sim N(\hat b,C)$ independent of a standard normal $Z$. For positive noise, integrating $\Pr(Z\le h+r B_T)$ yields the one-call forecast
$$
 \bar\theta_T=\Phi\!\left(\frac{h+r\hat b}{\sqrt{1+r^2 C}}\right).
$$
At zero noise the Gaussian forecast is used. At each transformed variance node $V_\ell$, take the independent working latent mean $\mu+sZ$ and integrate the condition $\mu+sZ+(z+B_T)\sqrt{V_\ell}\le\tau$. Summing with the variance weights gives the design score
$$
 p_T=\sum_\ell w_\ell
 \Phi\!\left(\frac{\tau-\mu-(z+\hat b)\sqrt{V_\ell}}{\sqrt{s^2+V_\ell C}}\right).
$$
A zero denominator uses the indicator of a nonnegative numerator. In particular $s=v=0$ at a deterministic response gives design score one at equality and raw exceedance forecast zero. The design calculation uses the physical threshold and each variance node directly.

**Prequential selector.** Both experts issue single-call forecasts before a block, clipped to $[10^{-12},1-10^{-12}]$. The initial placeholder row is $(h,r)=(1,0)$ with two forecasts of $1/2$. It adds a constant to $L(b)$. The row and both forecasts stay fixed within the block. In `NoCrossSiteVar` the row and forecasts for updating the experts use the shared variance stream, while the design score retains the site's own variance information. The weights update after each observed indicator. For expert $\chi\in\{G,T\}$ let $l_{\chi s}$ be its probability of the observed bit at call $s$, and $\mathcal L_{\chi t}=\prod_{s\le t}l_{\chi s}=e^{-L_\chi}$ through time $t$, with $\mathcal L_{\chi 0}=1$. The mixture probability of this bit is
$$
 \frac{\mathcal L_{G,s-1}l_{Gs}+\mathcal L_{T,s-1}l_{Ts}}{\mathcal L_{G,s-1}+\mathcal L_{T,s-1}}
 =\frac{\mathcal L_{Gs}+\mathcal L_{Ts}}{\mathcal L_{G,s-1}+\mathcal L_{T,s-1}} .
$$
Multiplication telescopes, and the larger final product alone gives (8). The pre-override design score is $\tilde p_i=w_G p_G+w_T p_T$ with $(w_G,w_T)=\operatorname{softmax}(-L_G,-L_T)$. The loss identity concerns the predictive Bernoulli sequence.

**Direct site decisions.** The guard uses a simultaneous Hoeffding bound. Assign rank $j_i$ before the first outcome at site $i$, let $w_i^B=6/(\pi^2 j_i^2)$, and at count $n$ use
$$
 \hat\theta_{in}=E_i/n,\qquad
 b_{in}=\sqrt{\frac{\log(\pi^2 n^2/(3\delta_B w_i^B))}{2n}} .
$$
Conditional on site entry, expose an infinite stream of independent site outcomes, whether or not all are consumed. The bounded mgf calculation of Theorem 2 with width one gives a two-sided prefix error probability at most $2e^{-2nb_{in}^2}$. Sum over counts and then entry ranks to obtain $\delta_B$. On the complementary event, $\hat\theta_{in}+b_{in}\le\alpha$ implies $\theta_i\le\alpha$, and $\hat\theta_{in}-b_{in}>\alpha$ implies $\theta_i>\alpha$. Assign score one in the first case, zero in the second, and keep the working score otherwise. The strict lower test protects equality. Any unresolved site on this event has $|\theta_i-\alpha|\le2b_{in}$. A known uniform shift in rates between sampled and evaluation laws can be added to the radius for a shifted-law comparison. $\square$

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

**Candidate selection.** The full-archive report supplies coalesced paid coordinates, guarded scores and deletion values. The report also binds the fitted `Event` to the mean model. On the paid side interleave selected sites in order of decreasing deletion loss (increasing value after deletion) with sites closest to $c=.75$, append the rest of the boundary ordering, remove duplicates in order and keep at most 16. Local proposals alternate centers on the predicted objective front with draws from the 16 paid sites closest to $.75$ or all sites if fewer. Global and local proposals are rounded and deduplicated against the entire archive.

Set $z_*=\Phi^{-1}(1-\alpha)+w_T\hat b$. Rank new candidates for proximity to the decision boundary using the inexpensive criterion
$$
 \left|\frac{\mu_{\rm scr}+z_*\sigma_{\rm scr}-\tau}
                {\max(s_{\rm scr},10^{-10})}+\Phi^{-1}(.75)\right| ,
$$
where $\mu_{\rm scr},s_{\rm scr}$ come from the mean screen and $\sigma_{\rm scr}$ is the noise standard deviation. The new side combines up to four random entries from the first 768 proposals, the six nearest boundary entries when available, and a randomized objective lower-confidence ordering. Deduplicate and retain at most 16. Recompute full predictions on this combined slate. A paid entry takes its probability $p_i$ directly from the guarded report. A candidate takes its $p_i$ from the same `Event` with no direct site override.

**Marginal anchoring.** Write $M$ for the symmetric positive-semidefinite projection of the fitted GP constraint covariance plus $10^{-24}I$, and $L$ for the working log-variance covariance. With site variance estimate $\hat v_i$, set
$$
 t_i=\tfrac12 z_*\sqrt{\hat v_i},\qquad D_t=\operatorname{diag}(t),\qquad
 K_g=M+D_t L D_t,\qquad
 g_i=-\sqrt{K_{g,ii}}\,\Phi^{-1}\!\big(\operatorname{clip}(p_i,10^{-12},1-10^{-12})\big).
$$
The derivative of $z_*\exp(\zeta/2)$ gives $t_i$ at $\zeta=\log\hat v_i$, with zero tangent at zero noise. Independent Gaussian perturbations to the mean and log variance yield $g^{\rm pl}\sim N(g,K_g)$. Since $K_{g,ii}>0$, $\Pr(g_i^{\rm pl}\le0)=\Phi(-g_i/\sqrt{K_{g,ii}})$ equals the clipped score for every paid and unpaid entry. The anchored location $g_i$ is distinct from the physical margin in (7). For fixed scores and geometry the weighted shift determines the tangent.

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
Extending this nonnegative risk sum to the entire slate removes the opening indicator and gives (13). For positive definite $M_0$,
$$
 \sqrt{h_i^\top M_0^{-1}h_i}
 =\sup_{u\ne0}\frac{|h_i^\top u|}{\sqrt{u^\top M_0u}} .
$$
Cauchy–Schwarz gives the upper bound, attained at $M_0^{-1}h_i$ for nonzero loading. Each ratio is convex in the affine information matrix since the inverse square root is convex. Supremum, nonnegative sums and (15) preserve convexity. A singular site covariance can be factored through lower-dimensional standard normal factors in this argument.

**Site-space allocation.** For the log-variance covariance, let $X_{vi}$ be a query design row, $\hat b_v$ its channel's coefficient vector and $V_b$ the working coefficient covariance. Differentiating the log of the site variance blend with respect to $X_{vi}\hat b_v$ gives the multiplier
$$
 \lambda_i^v=\left(1+\frac{k_i^{\rm site}\bar D_i}{16\exp(X_{vi}\hat b_v)}\right)^{-1}.
$$
The numerator in this fraction is zero for an unpaid site. The covariance used is $L_{il}=\lambda_i^v X_{vi}V_b X_{vl}^\top\lambda_l^v$. The cell model uses the diagonal trigamma of the inverse-gamma shapes for $V_b$, the smooth models use the inverse Hessian, and a zero channel has $L=0$. This is a local propagation formula evaluated before scale clipping.

A Gaussian block of size $r_b$ has mean information $r_b/\nu_i$, and the expected second derivative of the contrast loss is $(r_b-1)/2$. The working experiment replaces these observations by linear Gaussian information of that size. With $\nu_i$ the working observation variance from the shared stream floored at $10^{-12}$, the posterior covariances are
$$
 M_{\mathbf n}=(I+M\operatorname{diag}((n^s+2n^p)/\nu))^{-1}M,\qquad
 L_{\mathbf n}=(I+L\operatorname{diag}(n^p/2))^{-1}L .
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

In the implementation 24 joint Gaussian label draws supply empirical weights for the exact rectangular cells in (15). The greedy plan competes with a feasible retained continuation when available. In `NoCrossSiteVar` the discovery draws use the full $K_g$. Only future variance learning replaces $L$ by $\operatorname{diag}(L_{ii})$ in both the initial and updated planning covariance for the observation experiment. This leaves the initial marginals unchanged. The resulting objective combines two different joint laws. Its empirical convexity and subgradient bound still hold.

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

Projecting onto the margin coordinates gives the future mean vector by adding a zero-mean normal of covariance $K_g-K_{g,\mathbf a}$ to the current planning mean, with $K_{g,\mathbf a}=M_{\mathbf n}+D_tL_{\mathbf n}D_t$. Applying $\Phi$ to the negative future mean divided by the final standard deviation gives the updated marginal. A zero standard deviation uses the inclusive sign. Reoptimizing (11) on the opened set yields (19) without generating the individual future calls. A fixed report family and geometry make $W^*$ convex in the marginals by its pointwise maximum representation. Jensen's inequality gives nonnegative expected information value for a coherent update against its matching baseline, also if the old family remains available.

**Immediate comparison.** Ordering a fixed multiset of blocks leaves both its information sum and its final opened set unchanged. Given the funded plan $\pi$, move the action with largest initial decrease of $J$ per call among funded blocks to the front, irrespective of payment class. A funded repeat can therefore precede an opening. Denote this first block by $a$. At every fourth optional decision starting with the first, the default policy chooses
$$
 b\in\arg\min_{u:\ d(u)\ne d(a),\ r(u)=r(a)}J([u]),
$$
where $d(u)$ indicates prior payment at that site and $r(u)$ is the block cost. Record $d(a)$ as `funded_repeat`. If no alternative exists the original order is kept. Otherwise the evaluated plans are $[a]$ and $[b]$ with **empty suffix**, including when only one discretionary call remains. The current baseline is $W_t^*=W^*_{O_0}(p)$ on the paid part of the slate. The same 32 independent standard-normal vectors drive both alternatives through their respective covariance roots. For $u\in\{a,b\}$ the estimate is
$$
 \widehat{\mathrm{KG}}([u])
 =\frac1{32}\sum_{\ell=1}^{32} W^*_{O([u])}(p'_{\ell,u})-W_t^* .
$$
Switch exactly when the estimate for $b$ exceeds that for $a$ plus $h_{\rm sw}=10^{-12}$. Execute only the winner. The unpriced remainder $\pi_{2:}$ is retained provisionally for the next replan. Equation (14) as logged applies to $\pi$ before this comparison. For the changed full plan $\pi'$ a bound under the same empirical objective is $\xi_{\rm lin}+J(\pi')-J(\pi)$.

**Sampling error.** Since $0\le W^*\le A$, the baseline cancels and each paired difference lies in $[-A,A]$. Conditional on the preselected alternatives, the bounded mgf argument of Theorem 2 with width $2A$ gives
$$
 \Pr\!\left(\lvert\hat\Delta-\Delta\rvert>x\mid\mathcal H_t\right)
 \le 2\exp\{-2L_{\rm mc}x^2/(2A)^2\}
$$
for $A>0$ and $x>0$, where $\Delta$ is the expected advantage of $b$ and $\hat\Delta$ is the difference of the paired sample means. At $A=0$ both differences vanish. Solving for $x$ gives (20), equal to $2A\sqrt{\log(2/\delta_{\rm mc})/64}$ at $L_{\rm mc}=32$. On this event, switching loses at most $[r_{\rm mc}-h_{\rm sw}]_+$ against the better alternative and keeping the funded action loses at most $r_{\rm mc}+h_{\rm sw}$. These follow by bounding $\Delta$ from below when switching and from above otherwise.

For $K_{\rm menu}$ preselected comparisons, substitute $\delta_{\rm mc}/K_{\rm menu}$ by a union bound. In a paired comparison of **realized** utilities each level lies in $[-cA/\beta,A]$, so replace $2A$ in (20) by $2A/\beta$. If each approximated plan value differs from its reference value by at most $e_{\rm plan}$, insert and subtract the approximations at the selected and best plans. Their two errors add at most $2e_{\rm plan}$ to the menu regret. This separates integration error from model and geometry error. $\square$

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

**Estimation.** Reference projection describes a quadrature distribution. It gives no bound on the residual or conditioning at the sampled sites. Equation (2) measures stabilization error. Deletion and dense inference costs hold the model fixed and exclude repeated fitting, block storage, proposals and simulation. The noise-free numerical diagonal remains in the deletion variance. Data-dependent centers, scales, axes, noise estimates and the blended mean require the discrepancy in (1) for comparison with fixed-feature prediction. The small-SSE detector is a working rule. The harmonic bound controls direct shrinkage only. Cell oscillation can persist, balanced interactions can have zero marginal signal, and a sparse pending node can delay later nominations. The Gaussian concentration and split guarantees require their stated conditional laws. Finite second moments alone give neither, and the split guarantee does not extend to general non-Gaussian or shifted-exponential noise. The clipped pair alternative is analytical. Smooth fits, finite Newton iterations and numerical quadrature introduce approximation error.

**Decisions and allocation.** Predictive regret gives no admission or tail-calibration guarantee. A single quantile shift can absorb mean bias and has limited ability to model tail shape. The guard leaves unresolved admissions model-dependent. The weighted tangent is an approximation to a mixture quantile. Planning freezes geometry, features, shift uncertainty and weights. Future Gaussian updates differ from refitting the event experts. The mixed local-only experiment needs separate treatment in any claim requiring a common joint law. The guarded paid-slate baseline may differ from the matching clipped Gaussian baseline used for Jensen's inequality. The positive sample-mean switch with numerical tolerance is a decision rule without a significance guarantee. The empirical optimization gap, paired integration error and cost of excluding designs concern distinct comparisons. The comparison holds block size fixed. Neither revisit frequency nor improvement under repeated replanning follows from (19).

**Coverage and evaluation.** Almost-sure recovery requires a finite lattice, well-defined decisions, separated event rates, divergent full-support mandatory sampling and common streams. It gives no finite-budget rate for the tested budgets. Deduplication (`M223–225, M281–284`) and sampling up to four entries (`A214–215`) permit the default policy to use paid sites alone when the candidate pool is empty. `ZeroRep` is a finite-budget control without mandatory pairs. Independent runs across horizons need a separate summability argument. The metric result uses exact reference vectors and the sampled law. Numerical dominance tolerances, approximate reference fronts, out-of-sample estimation and distribution shift can change the evaluated metrics. An empty report has zero area and CVR one. The synthetic distance routines then return infinity.

---

## Technical appendix. Code and formal verification traceability

The following locations refer to the implementation accompanying these proofs in `s_hetmoo_2026/s_hetmoo_scap/`. The abbreviations denote [M, mean_proposals.py](mean_proposals.py), [V, variance_event.py](variance_event.py), [A, acquisition_report.py](acquisition_report.py), [R, runner.py](runner.py), and [T, test_scap_hetkg.py](test_scap_hetkg.py). The imported [D, coverage_dp.py](../s_hetmoo_cov/coverage_dp.py) implements the report and [P, problems.py](../phase0_tan_errata/problems.py) implements evaluation metrics. The original mathematical specification is [SCAP Stage 0 review, sections 2–12A](../../workflow/01_brainstorm/attachments/SCAP_Stage0_Review.md).

[SCAPTheorems.lean](lean/SCAPTheorems.lean) uses `import Init`. In the table every Lean declaration is in namespace `SCAP`. “Analytical” denotes a derivation in the text. The kernel checks exact finite sums, algebra ordered by integer inequalities and finite grid geometry. The probabilistic theorems, numerical linear algebra and correspondence of source to formulas are mathematical arguments and source inspection. The linked [pytest check](lean/test_lean_scap.py) invokes Lean and validates the complete list of printed dependencies.

| Result or object | Source and precise role | Formal correspondence |
|---|---|---|
| A1, precommitment and event counts | R26–35, R77–112, R133–145. M10–41. R43–54 uses a private model for a pending prefix treated as singletons | Sampling law and predictability are premises. Block identities below |
| A2, reference and kernel | M59–87, M99–119, M127–135. Rounded Sobol nodes, SVD, Matérn projection, Gram solve, empirical center, scale and trend | `projection_leakage` (144–158), `orthogonal_projection_zero_leakage` (160–170). Gaussian conditioning analytical |
| Theorem 1, mean and SSE merge | M21–37. Block centering M28–31, pooled SSE M32, count and mean M33–34, fresh contrasts M36–37 | `welford_block_sse_identity` (126–137). Means use a common integer scale |
| Theorem 1, decomposition and (3) | M44–56, M121–135, M166–177. `compressed_nll` includes the contrast term omitted for fixed noise at M169 | `compressed_quadratic_decomposition` (110–121), `centered` (108). Determinants and integration analytical |
| Theorem 1, precision and prediction | M136–181, M184–220. Inverse updates, rebuilds, deletion, covariance, trend screen and prediction | Fixed-model inverse and complexity analytical |
| Theorem 1, (1), refit discrepancy | M82–97, M121–135, M166–181, M200–220. R113–131 refreshes model and noise weights | Fixed-feature comparator analytical |
| Score, information and axes | V11, V16–32, V155–156, V186–201, V234–238. M184–186 gives the deletion residual in the score | Differentiation and expected information analytical |
| A3, fresh totals and clean stream | M28–40, V203–243, R92–114, R122–131. Local totals precede the exclusion of discretionary pairs from shared fits | `fresh_block_shrinkage_error_bound` (183–206) takes raw totals and degrees |
| Theorem 2, center and route A | V65–73, V103–117, V232–243. Pooled root, harmonic substitution, two pseudodegrees, inverse gamma | `fresh_block_shrinkage_error_bound` supplies the deterministic algebra of (4). KL, relative bound, concentration and rates analytical |
| Theorem 2, B/C and (5) | V14, V34–56, V103–112, V118–147, V245–250. Frozen centers, smooth ridge, weighted centering, QR, damped Newton, prediction | Convexity, coercivity and discrepancy analytical |
| Split selection and testing | V58–91, V150–184, V239–242. Child support, positive nomination gain, node-local panel, counter, e-value threshold and route exclusions | Martingale, truncation, Fatou and conditional error allocation analytical |
| Site blends (6) | V207–231, V245–250. M200–210. Shared clipping, site weights and deterministic branches | `section10a_site_blend_error_bound` (208–213), `section10a_mean_blend_error_bound` (215–218) |
| Theorem 3, physical event and (7) | M35, R86–107. [Synthetic law](../benchmarks/synthetic_suite.py) 257–276 evaluates a quantile margin with numerical tolerance and uses Gaussian or shifted exponential errors | `margin_lipschitz_sqrt_and_floor` (222–236). Quantile interpretation analytical |
| Gaussian integrations (9) | V12–13, V93–100, V113–116, V261–304, V348–351. Site variance nodes and both integration orders | Gaussian identities and numerical quadrature analytical |
| Probit shift and mixture (8) | V43–56, V312–324, V330–362. R86–107, R141–142, R153–154. V342–343 uses the shared stream for training rows and single-call forecasts | Convexity, Gaussian integration and telescoping product analytical |
| Direct site decisions | V306–309, V326–328, V344–346. R153 counts unresolved admissions | `section11_site_guard_soundness` (238–245). Simultaneous Hoeffding event analytical |
| Scores (10), recurrence (11) | A4, A38–44. D64–118, D121–154, D165–176, D186–250. Strict comparisons, abstention, reconstruction, deletion | `Legal` (492–494) and `W` (496–497) represent eligibility and the scaled envelope. Recurrence and witness existence analytical |
| A4, slate and actions | A8–27, A195–223, M223–284, R65–85. M267–272 and A211–217 use the $.75$ boundary | Conditional slate experiment. Objective-only control at A180–192, A224–227 and constrained actions at A237–240 |
| Marginal anchoring | A38–44, A46–48, A70–83, A208, A228–236. M188–190, M200–220, V252–259, V330–362 | Projection, independent components and normal quantile identity analytical |
| Proposition 1, (12) | A50–64, A70–94, D98–118. Feasible covering sets, opening status, densities | `architecture1_pointwise_density_change_and_binary_identity` (286–306). Conditional expectation and optimization analytical |
| Discovery (15), relaxation (16), convexity (13) | A46–94. Joint label draws A80–81, exact target cells A50–64, local-only restriction A82–83 | Bivariate normal integral, chord and convex extension analytical |
| Marginal gains (17), retained plan and gap (14) | A96–159, A241–252. R146–150 aggregates pre-comparison gaps | `convex_subgradient_optimality_gap` (308–317). Gradient and budget linear minimum analytical |
| Proposition 2, (18)–(20) | A46–48, A66–67, A85–94, A157–178, A195–199, A241–252. R58–59, R79–85, R141–150. Equal-cost immediate actions of opposite payment class use 32 paired draws | Gaussian conditioning, common baseline, paired concentration and decision error analytical |
| A5, Theorem 4, (23)–(24) | A29–44, D112–118, D186–236. Full paid report, normalized coalescing, strict antichain and probability cutoff | `grid_union_sandwich` (476–487), `witnessLower` (499–522), `reportUpper` (524–551) |
| Theorem 4, (21)–(22) | A38–44, R133–139, R182–193, D64–95. Utility uses normalized coordinates, hypervolume uses raw coordinates | `theorem4_pathwise_dp_frontier_inequality` (584–613), `theorem4_utility_shortfall_identity` (616–619) |
| Exclusive squares (25), GD example | R180–193, P130–154, P169–205. T `test_returned_design_gd_includes_dominated_feasible_report` fixes the returned designs. GD includes all feasible returns, while pruned GD and IGD use the nondominated set | `theorem4_disjoint_square_igd_bound` (641–659), `theorem4_gd_counterexample` (670–688). Square ownership and metric conversion analytical |
| Coupled recovery and execution domain | A8–36, A204–220. M200–209, M223–225, M281–284. V306–309, V344–346. R65–69, R77–110, R133–145. R169–178 evaluates operational reports after optimization | Strong laws, iterated-logarithm rate, guarded classification and coalescing analytical. Uses (21) and (25) |
| Kernel dependency reports | `lean/SCAPTheorems.lean` 690–705 | Sixteen `#print axioms` commands, checked by `lean/test_lean_scap.py` |

### Reading the scaled statements

The finite sums use independent integer units for the measured response, probability and area. A common response scale can include the denominators of both block means. For the projection, the formal arrays are $A_Q$ and $K_0A_Q$, and the solve uses coefficient numerators with a positive common denominator. A residual column has projection $\gamma$ times the coefficient numerator after clearing that denominator. For the variance theorem the deviation and center bounds are inputs to a deterministic inequality. For the guard the input is the simultaneous good event at one site and count.

In the density theorem a bit is unscaled and a probability is an integer numerator over a common denominator. Subtracting the cutoff numerator gives the density numerator. In the grid proof distances are measured back from the reference corner, so the extent of a rectangle in one direction is the reference coordinate minus the design coordinate. A nonpositive extent gives no covered cells. The strict witness and its comparison with the selected score are supplied to the pathwise theorem. It derives (23), applies (24) twice and combines the bounds with all terms multiplied by the positive numerator of $\beta$. In the utility identity the probability denominator is the sum of the two numerators. The square theorem sums disjoint cell charges under the uncovered capacities. The GD witness has length unit $1/4$ and area unit $1/16$. Its estimated union occupies 14 cells versus 12 and 8 for the singletons, and its true union occupies all 16 cells. The two distances sum to two length units, so mean GD is exactly $1/4$.
