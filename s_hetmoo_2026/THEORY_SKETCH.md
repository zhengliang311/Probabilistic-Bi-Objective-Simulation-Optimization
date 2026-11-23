# Phase 3 Theoretical Architecture (1-to-1 Matched to `s_hetmoo/` Code)

> Every assumption, estimator, and constant below corresponds directly to an implemented function in `s_hetmoo/skeleton.py`, `s_hetmoo/surrogate.py`, `s_hetmoo/acquisition.py`, and `s_hetmoo/optimizer.py`. Zero hand-waving, zero mismatched plug-in assumptions.

---

## 1. Problem Setup & Structural Assumptions

- **Discrete domain**: $\mathcal{X} = \prod_{j=1}^d \{x_{L,j}, \dots, x_{U,j}\} \subset \mathbb{Z}^d$, $|\mathcal{X}| = \prod_{j=1}^d L_j \gg N$.
- **Stochastic simulator**: At step $t \in \{1,\dots,N\}$, querying $x_t \in \mathcal{X}$ returns independent
  $$Y_{k,t} = \mu_k(x_t) + \sigma_k(x_t)\,\varepsilon_{k,t}, \qquad k \in \{1,2,3\}, \quad \mathbb{E}[\varepsilon_{k,t}]=0, \quad \mathrm{Var}(\varepsilon_{k,t})=1.$$
- **Chance-constrained bi-objective optimization**:
  $$\min_{x \in \mathcal{X}} \bigl(\mu_1(x), \mu_2(x)\bigr) \quad \text{s.t.} \quad \Pr\bigl(Y_3(x) \le \tau\bigr) \ge 1 - \alpha \iff c(x) := \mu_3(x) + q_{1-\alpha}\sigma_3(x) - \tau \le 0.$$
- **Assumption A1 (Public Orthonormal Structural Skeleton)**: Dictionary $\Psi(x) \in \mathbb{R}^M$ (and $\Psi_v(x) \in \mathbb{R}^{M_v}$) is fixed prior to seeing responses, satisfies $\sup_{x \in \mathcal{X}} \|\Psi(x)\|_\infty \le B_\Psi$ and reference-measure orthonormality $\mathbb{E}_\nu[\Psi(X)\Psi(X)^\top] = I_M$ (`skeleton.py`).
- **Assumption A2 (Compressible / Structured Decomposition)**:
  $$\mu_k(x) = \Psi(x)^\top \beta_k^* + r_k^*(x), \qquad \eta_k(x) := \log \sigma_k^2(x) = \gamma_{k,0}^* + \Psi_v(x)^\top \gamma_k^* + u_k^*(x),$$
  where $\beta_k^*$ is $(s_\mu, \sigma_{s_\mu}(\beta_k^*)_{\ell_1})$-compressible, $\gamma_k^*$ is $(s_\sigma, \sigma_{s_\sigma}(\gamma_k^*)_{\ell_1})$-compressible, residual $r_k^*$ lies in the Matérn-5/2 RKHS on the active subspace $\mathcal{H}_{k,\hat{S}}$ with $\|r_k^*\|_{\mathcal{H}} \le B_r$, and $\|u_k^*\|_\infty \le \delta_u$.
- **Assumption A3 (Sub-Exponential / Gaussian Pure-Error Tail)**: For Stage-1 anchors ($m_a$ distinct designs, $r_0 \ge 2$ replicates each), $\log S_{k,i}^2 - c_{r_0} - \eta_k(x_i)$ is centered sub-exponential with variance $\psi_1(\frac{r_0-1}{2})$ and Orlicz parameters $(\nu_{r_0}, b_{r_0})$ (exact for Gaussian noise via $\log\chi^2_{r_0-1}$, generalized under moment condition for skewed noise).
- **Assumption A4 (Empirical Restricted Eigenvalue via Christoffel Leverage Design)**: Stage-1 greedy D-optimal / Christoffel sampling (`select_christoffel_anchors`) yields empirical restricted eigenvalue $\kappa_{\rm RE}(s) > 0$ on $H_{m_a}$ with high probability whenever $m_a \gtrsim s B_\Psi^2 \log(M/\delta)$.

---

## 2. Four Core *Operations Research* Results

### Theorem 1 (Pure-Error Log-Variance & Weighted Sparse-Trunk Mean Recovery)
Under Assumptions A1–A4 with $m_a$ Stage-1 anchors ($r_0 \ge 2$ replicates each) and adaptive predictable Stage-2 sampling:
1. **Zero-Mean-Contamination Log-Variance Bound** (implemented in `_fit_log_variances`): With probability at least $1 - \delta$,
   $$\|\hat{\eta}_k - \eta_k\|_{\infty, \mathcal{R}} \;\le\; C_1 \sqrt{\frac{\psi_1\!\left(\tfrac{r_0-1}{2}\right) s_\sigma \log(M_v/\delta)}{m_a \kappa_{\rm RE,v}^2}} \;+\; C_2 \frac{\sigma_{s_\sigma}(\gamma_k^*)_{\ell_1}}{\sqrt{s_\sigma}} \;+\; \|u_k^*\|_{\infty, \mathcal{R}}.$$
   - **Remark 1 (Quantitative Separation vs $r_0 = 1$ Zero Replication)**: When $r_0 = 1$, squared residuals $e_t^2 = (Y_{k,t} - \hat{\mu}_{k,t-1}(x_t))^2$ satisfy $\mathbb{E}[e_t^2 \mid \mathcal{F}_{t-1}] = \sigma_k^2(x_t) + (\mu_k(x_t) - \hat{\mu}_{k,t-1}(x_t))^2$, injecting an irreducible positive bias floor $\log\bigl(1 + \text{bias}^2/\sigma_k^2\bigr)$ that prevents consistent variance support recovery whenever mean misspecification is non-negligible. Using $r_0 = 3$ cuts log-$\chi^2$ noise variance by $3\times$ ($\pi^2/6 = 1.645$ vs $\pi^2/2 = 4.935$) AND eliminates mean contamination identically.
2. **Inverse-Variance Weighted Sparse-Trunk + Residual GP Mean Bound** (implemented in `_fit_mean_models`): Conditioned on the predictable sequence $\mathcal{F}_{t-1}$ (using self-normalized martingale concentration, Abbasi-Yadkori et al. 2011 / Chowdhury & Gopalan 2017, avoiding any i.i.d. RIP fallacy on adaptive samples!), with probability $\ge 1-\delta$:
   $$|\hat{\mu}_k(x) - \mu_k(x)| \;\le\; \beta_t(\delta) \, s_{\mu,k,t}(x) \;+\; \epsilon_{\rm compress, k},$$
   where $s_{\mu,k,t}(x)$ is the Universal Kriging posterior standard deviation using Woodbury-aggregated weights $n_i / \hat{\sigma}_k^2(x_i)$ and $\beta_t(\delta) = O\bigl(\sqrt{s_\mu \log(M/\delta) + \gamma_t(\hat{S})}\bigr)$, with effective RKHS information gain $\gamma_t(\hat{S})$ depending only on the **compressed active subspace dimension** $|\hat{S}| \ll d$!

### Theorem 2 (Chance-Margin Error Propagation & Shrinkage Residual Quantile Calibration)
For any $x \in \mathcal{R}$, the estimated chance margin $\hat{c}(x) = \hat{\mu}_3(x) + \hat{q}_{1-\alpha}\exp(\hat{\eta}_3(x)/2) - \tau$ satisfies:
$$|\hat{c}(x) - c(x)| \;\le\; |\hat{\mu}_3(x) - \mu_3(x)| \;+\; \hat{q}_{1-\alpha}\sigma_3(x)\left(e^{|\hat{\eta}_3(x)-\eta_3(x)|/2} - 1\right) \;+\; \sigma_3(x)|\hat{q}_{1-\alpha} - q_{1-\alpha}|.$$
Moreover, when $\hat{q}_{1-\alpha}$ is estimated via the LOO standardized residual conformal quantile on single-observation low-epistemic designs (`_calibrate_tail_quantile`), under symmetric Gaussian noise $\hat{q}_{1-\alpha} \to z_{1-\alpha}$ with zero asymptotic efficiency loss, while under right-skewed location-scale noise ($q_{1-\alpha} > z_{1-\alpha}$), $|\hat{q}_{1-\alpha} - q_{1-\alpha}| = O_p(n_e^{-1/2} + \epsilon_{\rm mean}/\underline{\sigma}_3)$.

### Theorem 3 (Large-Discrete Feasible Hypervolume Simple Regret Decomposition)
Let $A_{\rm final} \subset \mathcal{X}$ be the terminal recommended front of `S-HetMOO` after $N$ evaluations and let $\mathcal{F}^* = \{x \in \mathcal{X}: c(x) \le 0\}$. Under the bounded hypervolume Lipschitz constant $L_{\rm HV}$ on $[0, R]$, the true feasible hypervolume simple regret decomposes as:
$$\text{HV}(\mathcal{F}^*) - \text{HV}\bigl(A_{\rm final} \cap \mathcal{F}^*\bigr) \;\le\; \Delta_{\rm boundary}(\epsilon_c) \;+\; \Delta_{\rm TR\text{-}search} \;+\; 2 L_{\rm HV}\max_{x \in A_{\rm final} \cup P^*} \bigl(\epsilon_{\mu,1}(x) + \epsilon_{\mu,2}(x)\bigr),$$
where the statistical error terms scale with $\tilde{O}\!\left(\sqrt{\frac{(s_\mu + s_\sigma)\log M + \gamma_N(\hat{S})}{N}}\right)$ — **logarithmic in ambient dimension $d$ and independent of $|\mathcal{X}| = L^d$** — rather than $O(\sqrt{|\mathcal{X}|/N})$.

### Proposition 4 (Closed-Form Explore-vs-Replicate Decision Threshold in Heteroscedastic Grey Zone)
Consider a frontier candidate $x_i$ in the chance-boundary grey zone with current replicate count $n_i$, posterior mean variance $s_{\mu,3}^2(x_i)$, noise variance $\sigma_3^2(x_i)$, and Woodbury rank-1 diagonal inverse entry $K_{ii}^{-1}$. Adding one replication at $x_i$ reduces epistemic constraint variance by exactly
$$\Delta s_{\mu,3}^2(x_i) = \frac{\sigma_3^2(x_i)}{n_i(n_i+1)} \cdot \frac{\bigl(1 - \tfrac{\sigma_3^2(x_i)}{n_i}K_{ii}^{-1}\bigr)^2}{1 - \tfrac{\sigma_3^2(x_i)}{n_i(n_i+1)}K_{ii}^{-1}},$$
and strictly dominates exploring a new point $x_{\rm new}$ under our unified decision-risk criterion whenever the frontier marginal HV stake $\Delta\text{HV}(x_i)$, boundary entropy $H_2(P_{\rm feas}(x_i))$, and relative uncertainty reduction exceed $\text{EHVI}(x_{\rm new})\cdot P_{\rm feas}(x_{\rm new})$.
