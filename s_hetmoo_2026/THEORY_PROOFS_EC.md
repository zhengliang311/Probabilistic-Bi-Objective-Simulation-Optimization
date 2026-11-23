# Corrected proof record

The authoritative mathematical text is `paper/S_HetMOO_Electronic_Companion.tex`. This note records its interpretation and implementation dependencies. It replaces the former claim of an end-to-end proof for the practical algorithm.

## Fixed-count Gaussian anchor targets

At a prespecified design and replication count `r`, write `nu=r-1`. Cochran's theorem gives `nu*S²/sigma² ~ chi²_nu` independently of the sample mean. For `xi=log(S²)-digamma(nu/2)+log(nu/2)-log(sigma²)`,

`K_xi(lambda) = log Gamma(nu/2+lambda)-log Gamma(nu/2)-lambda*digamma(nu/2)`.

Consequently `E[xi]=0`, `Var(xi)=trigamma(nu/2)`, and, for `|lambda| <= nu/4`, Taylor's theorem and monotonicity of trigamma imply `K_xi(lambda) <= lambda²*trigamma(nu/4)/2`. A looser sub-exponential parameter pair `(2*trigamma(nu/4), 4/nu)` is also valid. Neither non-Gaussian finite fourth moments nor response-dependent counts imply this exact law.

For an independent mean predictor with local standardized mean error squared `theta`, the single-response squared residual has the noncentral chi-square mixture `chi²_(1+2J)`, `J ~ Poisson(theta/2)`. Its central-correction bias equals the strictly positive Poisson average of `digamma(1/2+J)-digamma(1/2)` whenever `theta>0`. This establishes contamination for that residual target, not irreducible failure of every zero-replication procedure.

## Replication factor

Let `z=(r-1)/2` and `g(t)=t/(1-exp(-t))`. The trigamma integral and integration by parts give

`phi(r)=(2z+1)*trigamma(z)=2+integral_0^infinity exp(-z*t)*(2*g'(t)+g(t)) dt`.

Since `g(t)>0` and `g'(t)>0` for `t>0`, this expression is strictly decreasing in `z`, with limit 2. The exact two-to-three factor reduction is 50 percent. Integer budget rounding and spatial design quality are separate from this scalar proxy; three replications are not universally optimal.

## Auxiliary Lasso result

For fixed `H` with entries bounded by `B`, exactly `s`-sparse `gamma`, and the anchor errors above, set `t=log(2p/delta)` and `u=B*(tau*sqrt(2t/m)+2*b*t/m)`. A Bernstein/union bound yields `||H'xi/m||_infinity <= u` with probability at least `1-delta`. The Lasso with loss `||w-Hgamma||²/(2m)` and penalty `lambda=2u` then satisfies the usual cone condition. Assuming `||HDelta||²/m >= kappa²||Delta||²` on that cone, the basic inequality gives

`||gammahat-gamma||_2 <= 3*lambda*sqrt(s)/kappa²`,

`||gammahat-gamma||_1 <= 12*lambda*s/kappa²`.

Thus a fixed dictionary bounded by `B` has uniform prediction error at most `12*B*lambda*s/kappa²`. This uniform statement follows explicitly from the coefficient bound; it is not obtained by treating an `L²` bound as a supremum bound. The assumption is not inferred from greedy log-determinant selection, and the estimator is not forward EBIC.

## Full universal kriging

For residual covariance `K=K_f+D`, trend matrix `H`, and positive trend precision `Lambda`, marginalize the trend to obtain `C=K+H Lambda^-1 H'`. Woodbury gives `Q=C^-1`. Gaussian conditioning yields LOO residual `(Qy)_i/Q_ii` and LOO observation variance `1/Q_ii`. The full latent covariance at observed points is `V=D-DQD`.

If aggregate noise changes from `d_i` to `d_i+delta_i`, Sherman--Morrison yields

`V_ii - Vnew_ii = -delta_i*(1-d_i*Q_ii)^2/(1+delta_i*Q_ii)`.

The denominator is positive whenever the updated covariance is positive definite. This is nonnegative when noise decreases. Use the actual stored observation noise including any fixed numerical nugget and floor. With ideal `d_i=sigma_i²/n_i` and no fixed aggregate nugget, the same decrease equals `V_ii²/(sigma_i²+V_ii)`. Fixed-parameter identities do not include re-selection of features or re-estimation of noise/kernel parameters after the response is observed.

## Chance margin and empirical quantile

Adding and subtracting `muhat+qhat*sigma` proves

`|chat-c| <= |muhat-mu| + |qhat|*sigma*(exp(|etahat-eta|/2)-1) + sigma*|qhat-q|`.

For residuals transformed by a common `a*z+b` with `a>0`, empirical centering and standardization remove `a,b`. Design-dependent mean errors do not have this form in general. For an independent, unfiltered calibration sample, a standard empirical-CDF concentration bound plus a positive local density gives a conditional quantile error bound. The actual LOO subset is adaptive and dependent, with a skewness rule, shrinkage, level adjustment, and clipping; the independent-sample result therefore is not its coverage guarantee.

## Feasible-HV decomposition

Let `V` be visited designs; assume margin error at most `epsilon_c` on `V`. For terminal buffer `a>=epsilon_c`, define `I={c<=-(a+epsilon_c)}` and `B=I intersect V`. Suppose the admissible set `D` includes `B` and is contained in `{x in V: chat(x)<=-a}`. Every point of `D` is feasible. Let returned `A` be a subset of `D`, and let `delta_sel=HVhat(D)-HVhat(A)>=0`.

Assume uniform objective errors `epsilon_1,epsilon_2` on `V`, evaluating hypervolume in the same bounded objective rectangle. Its two-dimensional monotone-set translation bound is `L=(R2-L2)*epsilon_1+(R1-L1)*epsilon_2`. Adding and subtracting `HV(I)`, `HV(B)`, and predicted HV gives

`HV(F*)-HV(A) <= [HV(F*)-HV(I)] + [HV(I)-HV(B)] + delta_sel + 2L`.

This retains the interior discovery gap explicitly. Covering only the unrestricted Pareto set is insufficient. A positive terminal buffer can exclude boundary Pareto points even when estimation errors vanish on a finite domain. The practical posterior threshold/fallback is not asserted to satisfy the theorem's conservative admission premise.

## Empirical claims requiring corrected results

The original pure-error/pooled/R1 observations, spectral permutation and traffic counterexamples remain archived, but affected numerical effect sizes and ranks must be recomputed after the identified code repairs. R1 is implementable and belongs in comparisons. Removal of both adaptive replication and terminal allocation is a joint intervention. Mean risk across designs does not certify each returned design. Independent out-of-sample simulation is a post-optimization empirical evaluation with its own cost, not a budget-free safety certificate.
