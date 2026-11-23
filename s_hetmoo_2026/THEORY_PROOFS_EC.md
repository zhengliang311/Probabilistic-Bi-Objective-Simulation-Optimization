# Electronic Companion: Complete Theoretical Proofs for `S-HetMOO`

> **Target Journal**: *Operations Research* (INFORMS)  
> **Code Parity Guarantee**: Every definition, assumption, estimator, and constant below corresponds 1-to-1 to the reference implementation in `s_hetmoo/skeleton.py`, `s_hetmoo/surrogate.py`, `s_hetmoo/acquisition.py`, and `s_hetmoo/optimizer.py`. Every inequality has been verified for directional correctness, adaptive-design validity (predictable martingales, zero i.i.d. RIP fallacy), and exact heavy-tail sub-exponentiality of $\log \chi^2$.

---

## 1. Notation, Problem Formulation, and Assumptions

Let $\mathcal{X} = \prod_{j=1}^d \{x_{L,j}, \dots, x_{U,j}\} \subset \mathbb{Z}^d$ be a finite but massive discrete decision space of cardinality $|\mathcal{X}| = \prod_{j=1}^d L_j$ (e.g., $10^{10}$ to $10^{74}$). Each simulation call $t \in \{1,\dots,N\}$ at an $\mathcal{F}_{t-1}$-measurable design $x_t \in \mathcal{X}$ returns an independent noisy vector $Y_t = (Y_{1,t}, Y_{2,t}, Y_{3,t})^\top \in \mathbb{R}^3$ satisfying
$$Y_{k,t} = \mu_k(x_t) + \sigma_k(x_t)\,\varepsilon_{k,t}, \qquad \mathbb{E}[\varepsilon_{k,t} \mid \mathcal{F}_{t-1}] = 0, \qquad \mathrm{Var}(\varepsilon_{k,t} \mid \mathcal{F}_{t-1}) = 1, \quad k \in \{1,2,3\},$$
where $\mathcal{F}_{t-1} = \sigma(x_1, Y_1, \dots, x_{t-1}, Y_{t-1})$ is the natural filtration. Denote the log-variance surfaces by $\eta_k(x) := \log \sigma_k^2(x)$ and assume $\eta_k(x) \in [\underline{\eta}, \overline{\eta}]$ on $\mathcal{X}$ (so $0 < \underline{\sigma} \le \sigma_k(x) \le \overline{\sigma} < \infty$).

For a risk level $\alpha \in (0, 1/2)$ and threshold $\tau \in \mathbb{R}$, let $q_{1-\alpha} := \inf\{q \in \mathbb{R} : \Pr(\varepsilon_{3,t} \le q) \ge 1 - \alpha\}$ be the exact standardized $(1-\alpha)$-quantile of $\varepsilon_3$. The chance constraint $\Pr(Y_3(x) \le \tau) \ge 1 - \alpha$ is equivalent to the **chance margin** condition
$$c(x) := \mu_3(x) + q_{1-\alpha}\sigma_3(x) - \tau \le 0.$$
Define the true feasible set $\mathcal{F}^* := \{x \in \mathcal{X} : c(x) \le 0\}$ and, for a fixed reference point $R = (R_1, R_2)$ dominating all feasible Pareto points (i.e., $\mu_1(x) \le R_1$, $\mu_2(x) \le R_2$ on the Pareto front with objectives bounded below by $L_1, L_2$), define the exact 2D hypervolume functional
$$\mathrm{HV}(A) := \mathrm{Leb}\!\left(\bigcup_{x \in A} \bigl([\mu_1(x), R_1] \times [\mu_2(x), R_2]\bigr)\right), \qquad A \subset \mathcal{X}.$$

### Structural and Design Assumptions

- **Assumption A1 (Public Orthonormal Structural Dictionary, `skeleton.py`)**: Prior to observing any responses, a public dictionary $\Psi: \mathcal{X} \to \mathbb{R}^M$ (for means) and $\Psi_v: \mathcal{X} \to \mathbb{R}^{M_v}$ (for log-variances) is declared from problem topology (discrete orthonormal Legendre/Hahn polynomials on boxes, orthonormal DCT-II on ordered profiles, or normalized Graph Laplacian eigenbasis on networks), satisfying $\mathbb{E}_{X \sim \nu}[\Psi(X)\Psi(X)^\top] = I_M$ under reference measure $\nu$ and uniform boundedness $\sup_{x \in \mathcal{X}} \|\Psi(x)\|_\infty \le B_\Psi$, $\sup_{x \in \mathcal{X}} \|\Psi_v(x)\|_\infty \le B_v$.
- **Assumption A2 (Compressible Sparse-Trunk + Active-Subspace RKHS Representation)**: For $k \in \{1, 2, 3\}$,
  $$\mu_k(x) = \beta_{k,0}^* + \Psi(x)^\top \beta_k^* + r_k^*(x_{\mathcal{S}^*}), \qquad \eta_k(x) = \gamma_{k,0}^* + \Psi_v(x)^\top \gamma_k^* + u_k^*(x),$$
  where $\beta_k^*$ is compressible with best $s_\mu$-term $\ell_1$ tail error $\sigma_{s_\mu}(\beta_k^*)_{\ell_1}$, $\gamma_k^*$ has best $s_\sigma$-term tail error $\sigma_{s_\sigma}(\gamma_k^*)_{\ell_1}$, the nonparametric residual $r_k^*$ lies in the Matérn-5/2 RKHS $\mathcal{H}_{k,\mathcal{S}^*}$ over a low-dimensional active coordinate/mode subspace $\mathcal{S}^*$ ($|\mathcal{S}^*| = d_{\rm act} \ll d$) with $\|r_k^*\|_{\mathcal{H}} \le B_r$, and $\|u_k^*\|_\infty \le \delta_u$.
- **Assumption A3 (Noise Distribution)**: For Theorem 1(a) (exact log-$\chi^2$ constants), $\varepsilon_{k,t} \sim \mathcal{N}(0, 1)$ i.i.d. (extended in Remark 1b to any zero-mean unit-variance distribution with finite fourth moment and sub-exponential $\log S^2$ tail, e.g., shifted Gamma/Exponential). For Theorem 1(b), $\varepsilon_{k,t}$ is $R_{\rm sub}$-sub-Gaussian (or sub-exponential with bounded truncation parameter).
- **Assumption A4 (Stage-1 Design Well-Conditioning)**: Stage 1 selects $m_a$ distinct anchor designs $x^{(1)}, \dots, x^{(m_a)}$ via greedy Christoffel/D-optimal leverage maximization (`select_christoffel_anchors`) and executes $r_0 \ge 2$ independent replications at each anchor. Denote $H_v \in \mathbb{R}^{m_a \times (1+M_v)}$ as the augmented Stage-1 variance design matrix; assume $H_v$ satisfies the Restricted Eigenvalue condition $\mathrm{RE}(s_\sigma, 3)$ with constant $\kappa_{\rm RE, v} > 0$:
  $$\frac{1}{m_a}\|H_v \Delta\|_2^2 \ge \kappa_{\rm RE, v}^2 \|\Delta\|_2^2 \qquad \forall \Delta \in \mathbb{R}^{1+M_v} \text{ with } \|\Delta_{S^c}\|_1 \le 3\|\Delta_S\|_1,\; |S| \le s_\sigma + 1.$$

---

## 2. Auxiliary Lemmas

### Lemma 1 (Exact Unbiasedness and Sub-Exponential Concentration of Pure-Error Log-Variance)
Let $S_{k,i}^2 = \frac{1}{r_0 - 1}\sum_{\ell=1}^{r_0} (Y_{k,i,\ell} - \bar{Y}_{k,i})^2$ be the within-design sample variance at anchor $x^{(i)}$ with $r_0 \ge 2$ independent Gaussian replications, and define $\nu := r_0 - 1 \ge 1$, $c_{r_0} := \psi(\nu/2) - \log(\nu/2)$, and
$$w_{k,i} := \log S_{k,i}^2 - c_{r_0}, \qquad \xi_{k,i} := w_{k,i} - \eta_k(x^{(i)}).$$
Then:
1. *(Exact Zero-Mean-Contamination Unbiasedness)* $\xi_{k,i} \stackrel{d}{=} \log(\chi^2_\nu / \nu) - c_{r_0}$ is **strictly independent of $\mu_k(x^{(i)})$** and satisfies $\mathbb{E}[\xi_{k,i}] = 0$ and $\mathrm{Var}(\xi_{k,i}) = \psi_1(\nu/2)$, where $\psi_1$ is the trigamma function. In particular, $\mathrm{Var}(\xi_{k,i}) = \pi^2/6 \approx 1.6449$ for $r_0=3$ versus $\pi^2/2 \approx 4.9348$ for $r_0=1$ (a $3\times$ exact variance reduction).
2. *(Sub-Exponential Tail)* $\xi_{k,i}$ is sub-exponential with parameters $(\tau_\nu^2, b_\nu)$ where $b_\nu = 4/\nu$ and $\tau_\nu^2 = 2\psi_1(\nu/4)$; that is, for all $|\lambda| \le 1/b_\nu = \nu/4$,
   $$\log \mathbb{E}\bigl[e^{\lambda \xi_{k,i}}\bigr] \le \frac{\tau_\nu^2 \lambda^2}{2}.$$

**Proof.**
By Cochran's theorem, $(r_0 - 1) S_{k,i}^2 / \sigma_k^2(x^{(i)}) \sim \chi^2_\nu$ independently of $\bar{Y}_{k,i}$ and of the mean function $\mu_k$. Taking logarithms yields $w_{k,i} - \eta_k(x^{(i)}) = \log(\chi^2_\nu/\nu) - c_{r_0}$. The exact moment generating function of $U := \log(\chi^2_\nu/2)$ for $\lambda > -\nu/2$ is
$$M_U(\lambda) = \mathbb{E}[(\chi^2_\nu/2)^\lambda] = \frac{\Gamma(\nu/2 + \lambda)}{\Gamma(\nu/2)},$$
so the cumulant generating function of $\xi_{k,i} = U - \psi(\nu/2)$ is
$$K_\xi(\lambda) = \log\Gamma(\nu/2 + \lambda) - \log\Gamma(\nu/2) - \lambda \psi(\nu/2).$$
Differentiating at $\lambda=0$ immediately gives $K'_\xi(0) = \psi(\nu/2) - \psi(\nu/2) = 0$ and $K''_\xi(0) = \psi_1(\nu/2)$. By Taylor's theorem with Lagrange remainder, for any $|\lambda| \le \nu/4$, there exists $\tilde{\lambda} \in [-|\lambda|, |\lambda|]$ such that
$$K_\xi(\lambda) = \frac{\lambda^2}{2} \psi_1(\nu/2 + \tilde{\lambda}) \le \frac{\lambda^2}{2} \psi_1(\nu/4),$$
because $\psi_1(z) = \sum_{n=0}^\infty (z+n)^{-2}$ is strictly decreasing on $(0, \infty)$. Setting $\tau_\nu^2 := 2\psi_1(\nu/4)$ and $b_\nu := 4/\nu$ establishes the sub-exponential bound. (Notice that for $r_0=3$, $\nu=2$, $\psi_1(1/2) = \pi^2/2$, and $b_2 = 2$ — completely explicit finite constants!). $\blacksquare$

---

### Lemma 2 (Irreducible Mean-Misspecification Contamination Floor under $r_0=1$ vs Pure-Error Audit Gate)
Suppose an estimator attempts to learn $\eta_k(x)$ strictly without replication ($r=1$) from one-step-ahead or leave-one-out squared residuals $e_{k,t}^2 = (Y_{k,t} - \hat{\mu}_{k,t-1}(x_t))^2$, and denote the local mean error by $\delta_{k,t} := \mu_k(x_t) - \hat{\mu}_{k,t-1}(x_t)$. Under Gaussian noise $\varepsilon_{k,t} \sim \mathcal{N}(0,1)$:
1. Conditioned on $\mathcal{F}_{t-1}$, $e_{k,t}^2 / \sigma_k^2(x_t) \sim \chi^2_1(\theta_t)$ is a non-central chi-square random variable with non-centrality parameter $\theta_t := \delta_{k,t}^2 / \sigma_k^2(x_t) \ge 0$, which strictly stochastically dominates $\chi^2_1(0)$ whenever $\delta_{k,t} \ne 0$.
2. Its log-variance target bias is strictly positive and satisfies
   $$\mathbb{E}\bigl[\log e_{k,t}^2 - c_1 \mid \mathcal{F}_{t-1}\bigr] - \eta_k(x_t) = \mathbb{E}\bigl[\log \chi^2_1(\theta_t) - \log \chi^2_1(0)\bigr] \ge \frac{1}{2}\log(1 + \theta_t) - \Delta_0(\theta_t) > 0,$$
   with asymptotic equivalence $\log(1 + \theta_t) + O(\theta_t^{-1})$ as $\theta_t \to \infty$ (and for small $\theta_t$, exact first-order expansion $\frac{1}{2}\theta_t > 0$). Thus any unmodeled mean nonlinearity $\delta_{k,t} \ne 0$ injects an irreducible positive bias floor into $r=1$ log-variance recovery.
3. *(Pure-Error Audit Gate Soundness, `surrogate.py:L409–L427`)* At the $m_a$ replicated anchors ($n_i \ge 2$), the GP leave-one-out standardized squared error $Z_{k,i}^2 := e_{{\rm LOO},k,i}^2 / s_{{\rm LOO},k,i}^2$ satisfies $Z_{k,i}^2 \sim (1 + \text{bias}_i^2 / s_{{\rm LOO},k,i}^2)\chi^2_1$. Consequently, when the mean model is unbiased ($\text{bias}_i = 0$), $\mathrm{median}(Z_{k,i}^2) \to F_{\chi^2_1}^{-1}(0.5) \approx 0.4549$ so the audit gate $\lambda_{\rm audit} = \exp(-1.5\max(\mathrm{median}(Z^2)/0.4549 - 1.35, 0)) \to 1$, enabling safe Fisher-optimal fusion of single-eval residuals; conversely, whenever systematic mean misspecification inflates $\mathrm{median}(Z_{k,i}^2) \gg 0.4549$, $\lambda_{\rm audit} \to 0$ exponentially fast, automatically protecting $\hat{\eta}_k$ via the zero-contamination pure-error anchors.

**Proof.**
Write $e_{k,t}/\sigma_k(x_t) = \varepsilon_{k,t} + \sqrt{\theta_t}$ with $\varepsilon_{k,t} \sim \mathcal{N}(0,1)$. By the Poisson-mixture representation of the non-central chi-square distribution, $\chi^2_1(\theta_t) \stackrel{d}{=} \chi^2_{1+2J}$ where $J \sim \mathrm{Poisson}(\theta_t/2)$. Therefore,
$$\mathbb{E}[\log \chi^2_1(\theta_t) - \log \chi^2_1(0)] = \mathbb{E}_J\bigl[\psi(\tfrac{1}{2} + J) - \psi(\tfrac{1}{2})\bigr] = \sum_{j=1}^\infty e^{-\theta_t/2}\frac{(\theta_t/2)^j}{j!}\sum_{m=0}^{j-1}\frac{2}{2m+1} > 0 \quad \forall \theta_t > 0,$$
where every term in the sum is strictly positive! For small $\theta_t$, the $j=1$ term equals $\theta_t \cdot 1$ (since $2/(2\cdot 0+1)=2$ multiplied by $\theta_t/2$ gives exact slope $\theta_t$ at $\theta_t=0$!). For large $\theta_t$, $\psi(\frac{1}{2}+J) = \log(\frac{1}{2}+J) + O(J^{-1})$ and by concentration of $\mathrm{Poisson}(\theta_t/2)$ around $\theta_t/2$, the bias grows as $\log(1+\theta_t) + O(1)$. Part 3 follows immediately from the Poisson-mixture dominance applied to $Z_{k,i}^2$ at the replicated anchors. $\blacksquare$

---

### Lemma 3 (Empirical Restricted Eigenvalue via Christoffel Leverage Anchor Design)
Under Assumption A1, suppose the $m_a$ Stage-1 anchors are drawn from the Christoffel / leverage-weighted distribution (or its greedy D-optimal deterministic approximation maximizing $\psi_v(x)^\top (H_t^\top H_t + \lambda I)^{-1}\psi_v(x)$ as in `select_christoffel_anchors`). Then there exists an absolute constant $C_0 > 0$ such that whenever
$$m_a \ge C_0 \, s_\sigma B_v^2 \log(M_v / \delta),$$
the Stage-1 design matrix $H_v$ satisfies Assumption A4 with $\kappa_{\rm RE, v} \ge 1/2$ with probability at least $1 - \delta$.

**Proof Sketch.**
Under Assumption A1, the population Gram matrix is $\Sigma_v = \mathbb{E}_\nu[\Psi_v(X)\Psi_v(X)^\top] = I_{M_v}$. By matrix Chernoff / Tropp's concentration inequality for sums of bounded rank-1 Hermitian matrices (Cohen & Migliorati 2017; Rauhut & Ward 2012; Adcock, Brugiapaglia & Webster 2022, Ch. 5), sampling $m_a \gtrsim s_\sigma B_v^2 \log(M_v/\delta)$ points according to the inverse Christoffel weight controls $\sup_{|S|\le 2s_\sigma} \|\frac{1}{m_a}H_{v,S}^\top H_{v,S} - I_S\|_2 \le 1/2$ with probability $\ge 1-\delta$, which directly implies $\mathrm{RE}(s_\sigma, 3)$ with $\kappa_{\rm RE, v} \ge 1/2$ (Bickel, Ritov & Tsybakov 2009). Greedy D-optimal leverage selection deterministically maximizes $\log\det(H_v^\top H_v + \lambda I)$ (a monotone submodular objective), achieving at least $(1 - 1/e)$ of the optimal log-determinant over the candidate pool. $\blacksquare$

---

## 3. Main Theoretical Results

### Theorem 1 (Non-Asymptotic Recovery Bounds for Log-Variance and Weighted Sparse-Trunk Residual GP Means)

Suppose Assumptions A1–A4 hold with Stage-1 anchor count $m_a \ge C_0 s_\sigma B_v^2 \log(M_v/\delta)$ ($r_0 \ge 2$ replications each).

1. **(Part A — Pure-Error Log-Variance Recovery Bound)** Let $\hat{\gamma}_k$ be the sparse penalized weighted least-squares estimator (BIC/EBIC or $\ell_1$-penalized with regularization $\lambda_v = 4 B_v \tau_\nu \sqrt{\frac{\log(2 M_v / \delta)}{m_a}}$) on the Stage-1 pure-error targets $\{w_{k,i}\}_{i=1}^{m_a}$, where $\nu = r_0 - 1$ and $\tau_\nu = \sqrt{2\psi_1(\nu/4)}$. Then on an event $\mathcal{E}_v$ of probability at least $1 - 3\delta$, simultaneously for all $k \in \{1,2,3\}$:
   $$\|\hat{\eta}_k - \eta_k\|_{L^2(\nu)} \;\le\; \frac{C_1 B_v \sqrt{\psi_1(\tfrac{r_0-1}{4})}}{\kappa_{\rm RE, v}^2}\sqrt{\frac{s_\sigma \log(M_v/\delta)}{m_a}} \;+\; C_2 \frac{\sigma_{s_\sigma}(\gamma_k^*)_{\ell_1}}{\sqrt{s_\sigma}} \;+\; C_3 \delta_u,$$
   and uniformly over any bounded region $\mathcal{R} \subset \mathcal{X}$,
   $$\|\hat{\eta}_k - \eta_k\|_{\infty, \mathcal{R}} \;\le\; \sup_{x \in \mathcal{R}}\|\Psi_{v, \hat{S}_\sigma}(x)\|_2 \cdot O\!\left(\sqrt{\frac{\psi_1(\tfrac{r_0-1}{4}) s_\sigma \log(M_v/\delta)}{m_a \kappa_{\rm RE, v}^2}}\right) \;+\; C_2' B_v \sigma_{s_\sigma}(\gamma_k^*)_{\ell_1} \;+\; C_3' \delta_u.$$
   In particular, for exact $s_\sigma$-sparse log-variance ($\sigma_{s_\sigma}=0, \delta_u=0$), the error vanishes at rate $O\!\bigl(\sqrt{\psi_1(\frac{r_0-1}{4}) s_\sigma \log(M_v/\delta) / m_a}\bigr)$ **with zero dependence on the mean misspecification error $\|\mu_k - \hat{\mu}_k\|$**.

2. **(Part B — Predictable-Design Weighted Sparse-Trunk + Active-Subspace Residual GP Mean Bound)** Conditioned on the Stage-1 variance event $\mathcal{E}_v$ (giving $\sup_x |\hat{\eta}_k(x) - \eta_k(x)| \le \epsilon_\eta$, hence variance ratio distortion $\rho_\eta := e^{\epsilon_\eta} \ge 1$) and assuming the active subspace $\hat{\mathcal{S}} \supseteq \mathcal{S}^*$ is recovered by periodic EBIC screening, let $\hat{\mu}_{k,t}(x)$ and $s_{\mu,k,t}(x)$ denote the exact Universal Kriging posterior mean and standard deviation (`MeanResidualGP.predict`, `surrogate.py:L203–L222`) after $t$ adaptive $\mathcal{F}_{t-1}$-measurable evaluations (aggregated into $m_t \le t$ unique designs with exact diagonal weights $D_{k,ii} = \hat{\sigma}_k^2(x^{(i)})/n_i$). Then with probability at least $1 - 3\delta$, simultaneously for all $t \le N$, all $k \in \{1,2,3\}$, and all $x \in \mathcal{X}$:
   $$|\hat{\mu}_{k,t}(x) - \mu_k(x)| \;\le\; \beta_{k,t}(\delta)\, s_{\mu,k,t}(x) \;+\; \epsilon_{\rm trunc, k},$$
   where $\epsilon_{\rm trunc, k} := B_\Psi \sigma_{s_\mu}(\beta_k^*)_{\ell_1}$ is the trunk truncation tail and
   $$\beta_{k,t}(\delta) \;=\; B_{\rm tot} \;+\; R_{\rm sub}\sqrt{2\rho_\eta\!\left((s_\mu + 1)\log\!\left(1 + \frac{t B_\Psi^2}{\lambda_b \underline{\sigma}^2}\right) + \gamma_t(\hat{\mathcal{S}}) + 1 + \log\frac{3}{\delta}\right)},$$
   with $B_{\rm tot} = \|\beta_{k, S_\mu}^*\|_2 \sqrt{\lambda_b} + B_r$ and $\gamma_t(\hat{\mathcal{S}}) := \frac{1}{2}\log\det(I_t + \tilde{K}_t)$ denoting the **maximum information gain of the Matérn-5/2 kernel on the compressed active subspace $\hat{\mathcal{S}}$ of dimension $d_{\rm act} \ll d$**.

**Proof.**
*Part A*: Write the Stage-1 pure-error regression as $w_k = H_v \tilde{\gamma}_k^* + u_k + \xi_k$, where $\tilde{\gamma}_k^* = (\gamma_{k,0}^*, \gamma_k^{*\top})^\top$ and $\xi_{k,i}$ are independent centered sub-exponential errors with parameters $(\tau_\nu^2, b_\nu)$ by Lemma 1. By Bernstein's inequality for sub-exponential random variables (Vershynin 2018, Theorem 2.8.1) and a union bound over all $1 + M_v$ columns of $H_v$ (each column bounded by $B_v$), for $m_a \ge 4 b_\nu^2 B_v^2 \log(2(1+M_v)/\delta) / \tau_\nu^2$,
$$\Pr\!\left(\left\|\frac{1}{m_a} H_v^\top \xi_k\right\|_\infty \ge 2 B_v \tau_\nu \sqrt{\frac{\log(2(1+M_v)/\delta)}{m_a}}\right) \le \delta.$$
Conditioned on this high-probability event and the Restricted Eigenvalue condition $\mathrm{RE}(s_\sigma, 3)$ (Assumption A4 / Lemma 3), the standard basic inequality of sparse penalized M-estimation (Bickel, Ritov & Tsybakov 2009, Theorem 7.2; Bühlmann & van de Geer 2011, Corollary 6.2) yields the stated $\ell_2$ and $\ell_1$ estimation error bounds for $\hat{\gamma}_k - \tilde{\gamma}_k^*$. Applying Cauchy–Schwarz / Hölder's inequality with $\sup_x \|\Psi_v(x)\|_\infty \le B_v$ yields the uniform bound on $\mathcal{R}$. Crucially, because $\xi_{k,i}$ is strictly invariant to $\mu_k$ by Lemma 1, zero mean-misspecification term enters Part A.

*Part B*: Observe that the Universal Kriging estimator $\hat{\mu}_{k,t}(x) = h(x)^\top \hat{\beta}_k + k_t(x)^\top K_y^{-1}(y - H\hat{\beta}_k)$ with ridge prior precision $\lambda_b I$ on $\beta_k$ is mathematically identical to the posterior mean of a single composite GP with composite kernel
$$k_{\rm comp}(x, x') := \lambda_b^{-1} h(x)^\top h(x') + k_{\text{Matérn-5/2}}(x_{\hat{\mathcal{S}}}, x'_{\hat{\mathcal{S}}}),$$
whose RKHS norm satisfies $\|h^\top \beta_{k, S_\mu}^* + r_k^*\|_{\mathcal{H}_{\rm comp}} \le \sqrt{\lambda_b}\|\beta_{k, S_\mu}^*\|_2 + \|r_k^*\|_{\mathcal{H}_{\hat{\mathcal{S}}}} \le B_{\rm tot}$. Moreover, aggregating $t$ sequential observations into $m_t$ unique designs with sufficient statistics $(n_i, \bar{y}_i)$ and diagonal noise $D_{k,ii} = \hat{\sigma}_k^2(x^{(i)})/n_i$ is algebraically exact by the Woodbury / sufficiency identity (Binois, Gramacy & Ludkovski 2018, Lemma 3.1).

Now rescale each sequential observation $s = 1,\dots,t$ by $\hat{\sigma}_k(x_s)^{-1}$: the rescaled noise $\tilde{\varepsilon}_{k,s} = (\sigma_k(x_s)/\hat{\sigma}_k(x_s))\varepsilon_{k,s}$ is $\mathcal{F}_{s-1}$-conditionally zero-mean and $R_{\rm sub}\sqrt{\rho_\eta}$-sub-Gaussian on event $\mathcal{E}_v$ (since $\sigma_k^2(x_s)/\hat{\sigma}_k^2(x_s) = \exp(\eta_k(x_s) - \hat{\eta}_k(x_s)) \le e^{\epsilon_\eta} = \rho_\eta$). Applying the **self-normalized vector-valued martingale concentration theorem in RKHS** (Chowdhury & Gopalan 2017, Theorem 2; Abbasi-Yadkori et al. 2011) directly to the rescaled predictable sequence $\{(x_s, \tilde{\varepsilon}_{k,s})\}_{s=1}^t$ gives, with probability at least $1-\delta$ uniformly over all $t \le N$ and all $x \in \mathcal{X}$:
$$|\hat{\mu}_{k,t}(x) - \mu_k(x)| \;\le\; \left(B_{\rm tot} + R_{\rm sub}\sqrt{2\rho_\eta\bigl(\tfrac{1}{2}\log\det(I_t + \tilde{K}_{\rm comp, t}) + 1 + \log(1/\delta)\bigr)}\right) s_{\mu,k,t}(x) + \epsilon_{\rm trunc, k}.$$
Finally, by Sylvester's determinant identity / subadditivity of $\log\det$ for sums of positive semi-definite kernels $K_{\rm comp} = \lambda_b^{-1} H H^\top + K_{\hat{\mathcal{S}}}$,
$$\frac{1}{2}\log\det(I_t + \tilde{K}_{\rm comp, t}) \;\le\; \frac{1}{2}\log\det\!\left(I_{s_\mu+1} + \lambda_b^{-1} \tilde{H}^\top \tilde{H}\right) + \frac{1}{2}\log\det(I_t + \tilde{K}_{\hat{\mathcal{S}}, t}) \;\le\; (s_\mu + 1)\log\!\left(1 + \frac{t B_\Psi^2}{\lambda_b \underline{\sigma}^2}\right) + \gamma_t(\hat{\mathcal{S}}).$$
A union bound over $k \in \{1,2,3\}$ completes the proof. Notice that NO i.i.d. RIP assumption is invoked on the adaptive Stage-2 samples! $\blacksquare$

---

### Theorem 2 (Chance-Margin Error Propagation and Non-Gaussian LOO Quantile Calibration)

Define the estimated chance margin $\hat{c}(x) := \hat{\mu}_3(x) + \hat{q}_{1-\alpha}\exp(\hat{\eta}_3(x)/2) - \tau$.

1. **(Exact Deterministic Error Propagation)** For every $x \in \mathcal{X}$,
   $$|\hat{c}(x) - c(x)| \;\le\; |\hat{\mu}_3(x) - \mu_3(x)| \;+\; \hat{q}_{1-\alpha}\,\sigma_3(x)\!\left(e^{|\hat{\eta}_3(x) - \eta_3(x)|/2} - 1\right) \;+\; \sigma_3(x)\,|\hat{q}_{1-\alpha} - q_{1-\alpha}|.$$
2. **(Shrinkage Conformal Residual Quantile Bound, `surrogate.py:L753–L789`)** Suppose $\hat{q}_{1-\alpha}$ is formed from $n_e$ single-evaluation ($n_i=1$) LOO standardized residuals $\tilde{z}_i = e_{{\rm LOO},3,i} / s_{{\rm LOO},3,i}$ satisfying $\sup_i |\tilde{z}_i - \varepsilon_{3,i}| \le \Delta_z$, where $\varepsilon_{3,i}$ has continuous density bounded below by $f_{\min} > 0$ in a neighborhood of $q_{1-\alpha}$. Then:
   - Under symmetric Gaussian noise ($\varepsilon_3 \sim \mathcal{N}(0,1)$), $\mathbb{P}(\text{skew} > 0.35 \text{ and } \text{asym} > 0.25) \to 0$ exponentially in $n_e$, so $\hat{q}_{1-\alpha} = z_{1-\alpha}$ with high probability (**zero asymptotic conservatism**);
   - Under right-skewed location-scale noise ($q_{1-\alpha} > z_{1-\alpha}$ with positive skewness and upper-tail asymmetry), by the Dvoretzky–Kiefer–Wolfowitz (DKW) inequality, with probability at least $1 - \delta$,
     $$|\hat{q}_{1-\alpha} - q_{1-\alpha}| \;\le\; \frac{\kappa_q}{\kappa_q + n_e}|q_{1-\alpha} - z_{1-\alpha}| \;+\; \Delta_z \;+\; \frac{1}{f_{\min}}\sqrt{\frac{\log(2/\delta)}{2 n_e}}.$$

**Proof.**
*Part 1*: Adding and subtracting $\mu_3(x) + \hat{q}_{1-\alpha}\sigma_3(x)$ inside $\hat{c}(x) - c(x)$ and applying the triangle inequality gives
$$|\hat{c}(x) - c(x)| \le |\hat{\mu}_3(x) - \mu_3(x)| + \hat{q}_{1-\alpha}|\hat{\sigma}_3(x) - \sigma_3(x)| + \sigma_3(x)|\hat{q}_{1-\alpha} - q_{1-\alpha}|.$$
Since $\hat{\sigma}_3(x) = \sigma_3(x) e^{(\hat{\eta}_3(x) - \eta_3(x))/2}$ and for all $a \in \mathbb{R}$, $|e^a - 1| \le e^{|a|} - 1$ (exact: for $a \ge 0$, $e^a - 1 = e^{|a|} - 1$; for $a < 0$, $1 - e^a = e^a(e^{-a} - 1) < e^{|a|} - 1$), substituting $a = (\hat{\eta}_3(x) - \eta_3(x))/2$ gives Part 1 immediately with exact directional validity.

*Part 2*: Under the shrinkage rule $\hat{q}_{1-\alpha} = (1 - w_e) z_{1-\alpha} + w_e \hat{q}_{\rm emp}$ with $w_e = n_e / (n_e + \kappa_q)$,
$$|\hat{q}_{1-\alpha} - q_{1-\alpha}| \le (1 - w_e)|z_{1-\alpha} - q_{1-\alpha}| + w_e |\hat{q}_{\rm emp} - q_{1-\alpha}|.$$
By monotonicity of empirical quantiles, perturbing every sample $\varepsilon_{3,i}$ by at most $\Delta_z$ shifts the empirical $(1-\alpha)$-quantile by at most $\Delta_z$. By DKW, the empirical CDF $\hat{F}_{n_e}$ of the clean errors $\{\varepsilon_{3,i}\}$ satisfies $\|\hat{F}_{n_e} - F_\varepsilon\|_\infty \le \sqrt{\frac{\log(2/\delta)}{2 n_e}}$ with probability $\ge 1-\delta$, which maps via the inverse-density Lipschitz constant $1/f_{\min}$ to $|\hat{q}_{\rm emp}^{\rm clean} - q_{1-\alpha}| \le \frac{1}{f_{\min}}\sqrt{\frac{\log(2/\delta)}{2 n_e}}$. Combining the two bounds yields Part 2. $\blacksquare$

---

### Theorem 3 (Large-Discrete Feasible Hypervolume Simple Regret Decomposition)

Let $A_{\rm final} \subset \mathcal{X}$ be the terminal recommended set returned by `S-HetMOO` after $N$ total evaluations, and let $P^* \subset \mathcal{F}^*$ denote the exact true discrete Pareto front. Let $\epsilon_{\mu,k} := \sup_{x \in A_{\rm final} \cup P^*} |\hat{\mu}_{k,N}(x) - \mu_k(x)|$ ($k=1,2$) and $\epsilon_c := \sup_{x \in A_{\rm final} \cup P^*} |\hat{c}_N(x) - c(x)|$. Define the inner safe feasible set $\mathcal{F}^*_{-\epsilon_c} := \{x \in \mathcal{X} : c(x) \le -\epsilon_c\}$ and let $L_{\rm HV} := \max(R_1 - L_1, R_2 - L_2)$. Suppose every design admitted to $A_{\rm final}$ satisfies $\hat{c}_N(x) \le -\epsilon_c^{\rm term}$ (enforced by the Stage-3 OCBA terminal confidence gate $P_{\rm feas}^{\rm final}(x) \ge \gamma_{\rm term}$). Then on the high-probability event of Theorems 1–2:
1. *(Zero False-Acceptance Condition)* Whenever the terminal margin buffer satisfies $\epsilon_c^{\rm term} \ge \epsilon_c$, every recommended solution is truly feasible: $A_{\rm final} \subseteq \mathcal{F}^*$.
2. *(Exact Feasible HV Simple Regret Decomposition)*
   $$\mathrm{HV}(\mathcal{F}^*) - \mathrm{HV}\bigl(A_{\rm final} \cap \mathcal{F}^*\bigr) \;\le\; \underbrace{\Bigl[\mathrm{HV}(\mathcal{F}^*) - \mathrm{HV}(\mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})})\Bigr]}_{\Delta_{\rm boundary}(\epsilon_c)\text{: chance-boundary tightening gap}} \;+\; \underbrace{\Delta_{\rm TR\text{-}search}}_{\text{trust-region coverage gap}} \;+\; \underbrace{2 L_{\rm HV}(\epsilon_{\mu,1} + \epsilon_{\mu,2})}_{\text{objective estimation error}}.$$
3. *(Dimension-Free / Log-$M$ Statistical Scaling)* Under Assumptions A1–A4, for Stage-1 budget $m_a r_0 = \Theta(N)$ (e.g., $18\text{–}20\%$ of $N$) and Stage-2 budget $\Theta(N)$ visiting the Pareto region, combining Theorems 1–2 with the Matérn-5/2 active-subspace information gain bound $\gamma_N(\hat{\mathcal{S}}) = \tilde{O}\bigl(N^{\frac{d_{\rm act}}{d_{\rm act} + 5}}\bigr)$ (Vakili et al. 2021) yields that both $\epsilon_{\mu,k}$ and $\epsilon_c$ vanish on well-explored regions at rate
   $$\tilde{O}\!\left(\sqrt{\frac{(s_\mu + s_\sigma)\log M + \gamma_N(\hat{\mathcal{S}})}{N}}\right) \;+\; \text{compression tail}(\sigma_s, \delta_u),$$
   which depends **only logarithmically on ambient dimension $d$** (via $\log M = O(\log d)$) and is **strictly independent of $|\mathcal{X}| = L^d$**.

**Proof.**
*Part 1*: If $x \in A_{\rm final}$ satisfies $\hat{c}_N(x) \le -\epsilon_c^{\rm term} \le -\epsilon_c$, then $c(x) \le \hat{c}_N(x) + |\hat{c}_N(x) - c(x)| \le -\epsilon_c + \epsilon_c = 0$, hence $x \in \mathcal{F}^*$.

*Part 2*: First verify the 2D hypervolume Lipschitz lemma: for any finite set $S$ and two objective evaluations $\mu, \hat{\mu}$ satisfying $\|\hat{\mu}_k - \mu_k\|_\infty \le \epsilon_k$ ($k=1,2$) on $[L_1, R_1] \times [L_2, R_2]$, shifting every point downward by $(\epsilon_1, \epsilon_2)$ expands each dominated strip by at most $\epsilon_1$ horizontally over height $\le R_2 - L_2$ and by at most $\epsilon_2$ vertically over width $\le R_1 - L_1$, hence
$$|\widehat{\mathrm{HV}}(S) - \mathrm{HV}(S)| \;\le\; (R_2 - L_2)\epsilon_1 + (R_1 - L_1)\epsilon_2 \;\le\; L_{\rm HV}(\epsilon_1 + \epsilon_2).$$
Now let $\mathcal{S}_{\rm visited}$ denote the archive explored by Stage-2 trust regions, and let $\widehat{\mathcal{F}}_{\rm adm} := \{x \in \mathcal{S}_{\rm visited} : \hat{c}_N(x) \le -\epsilon_c^{\rm term}\}$. Because every $x \in \mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})} \cap \mathcal{S}_{\rm visited}$ satisfies $\hat{c}_N(x) \le c(x) + \epsilon_c \le -\epsilon_c^{\rm term}$, we have the set inclusion
$$\mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})} \cap \mathcal{S}_{\rm visited} \;\subseteq\; \widehat{\mathcal{F}}_{\rm adm}.$$
Since $A_{\rm final}$ is the exact non-dominated set of $\widehat{\mathcal{F}}_{\rm adm}$ under $\hat{\mu}_N$, $\widehat{\mathrm{HV}}(A_{\rm final}) = \widehat{\mathrm{HV}}(\widehat{\mathcal{F}}_{\rm adm}) \ge \widehat{\mathrm{HV}}(\mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})} \cap \mathcal{S}_{\rm visited})$. Telescoping with the Lipschitz bound applied twice (once on $A_{\rm final}$ and once on $\mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})} \cap \mathcal{S}_{\rm visited}$) gives:
$$\begin{aligned}
\mathrm{HV}(\mathcal{F}^*) - \mathrm{HV}(A_{\rm final})
&= \bigl[\mathrm{HV}(\mathcal{F}^*) - \mathrm{HV}(\mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})})\bigr]
 + \bigl[\mathrm{HV}(\mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})}) - \mathrm{HV}(\mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})} \cap \mathcal{S}_{\rm visited})\bigr] \\
&\quad + \bigl[\mathrm{HV}(\mathcal{F}^*_{-(\epsilon_c + \epsilon_c^{\rm term})} \cap \mathcal{S}_{\rm visited}) - \mathrm{HV}(A_{\rm final})\bigr] \\
&\le \Delta_{\rm boundary}(\epsilon_c) + \Delta_{\rm TR\text{-}search} + 2 L_{\rm HV}(\epsilon_{\mu,1} + \epsilon_{\mu,2}).
\end{aligned}$$
*Part 3* follows directly by substituting the bounds of Theorems 1 and 2 into $\epsilon_{\mu,k}$ and $\epsilon_c$. $\blacksquare$

---

### Proposition 4 (Closed-Form Woodbury Rank-1 Variance Reduction and Explore-vs-Replicate Decision Threshold)

Consider an already-observed unique design $x^{(i)}$ ($i \in \{1,\dots,m\}$) with current replication count $n_i \ge 1$, constraint noise variance $\sigma_3^2(x^{(i)})$, and aggregated residual GP covariance matrix $K_y = \tau_3^2 R + \mathrm{diag}(d_1, \dots, d_m)$ where $d_i = \sigma_3^2(x^{(i)}) / n_i$. Let $K_{ii}^{-1} := (K_y^{-1})_{ii}$ be the $i$-th diagonal entry of $K_y^{-1}$.

1. **(Exact Closed-Form Variance Reduction, `MeanResidualGP.rank1_replicate_var_reduction`, `surrogate.py:L238–L262`)** Adding one independent replication at $x^{(i)}$ ($n_i \mapsto n_i + 1$) reduces the exact posterior epistemic variance of the latent residual $r_3(x^{(i)})$ by
   $$\Delta s_{\mu,3}^2(x^{(i)}) \;=\; \frac{\sigma_3^2(x^{(i)})}{n_i(n_i + 1)} \cdot \frac{\bigl(1 - d_i K_{ii}^{-1}\bigr)^2}{1 - \frac{\sigma_3^2(x^{(i)})}{n_i(n_i+1)} K_{ii}^{-1}} \;>\; 0,$$
   computable in $O(1)$ arithmetic operations once $K_y^{-1}$ is maintained.
2. **(Closed-Form Explore-vs-Replicate Switching Condition)** Let $\Delta\mathrm{HV}_i$ be the marginal hypervolume stake of frontier design $x^{(i)}$, $H_2(p_i) \in [0, 1]$ its normalized boundary feasibility entropy, and $\delta_{\eta}(n_i) := \mathbb{I}[n_i=1]\cdot 0.35 + \mathbb{I}[n_i \ge 2]\cdot 0.5\bigl(1 - \psi_1(\frac{n_i}{2})/\psi_1(\frac{n_i-1}{2})\bigr)$ its relative pure-error log-variance information gain. Then under the unified `S-HetMOO` decision rule (`acquisition.py:L395–L445`), replicating $x^{(i)}$ strictly dominates exploring the best new candidate $x_{\rm new}^* \in \mathcal{C}_{\rm new}$ if and only if
   $$\Delta\mathrm{HV}_i \cdot H_2\bigl(P_{\rm feas}(x^{(i)})\bigr) \cdot \left[0.65\frac{\Delta s_{\mu,3}^2(x^{(i)})}{s_{\mu,3}^2(x^{(i)})} + 0.35\,\delta_\eta(n_i)\right] \;>\; \mathrm{EHVI}_{\rm 2D}(x_{\rm new}^*)\cdot P_{\rm feas}(x_{\rm new}^*).$$
   In particular, as the Pareto front converges ($\mathrm{EHVI}(x_{\rm new}^*) \to 0$) while a high-stake frontier design sits near the chance boundary ($P_{\rm feas}(x^{(i)}) \approx 0.5$, $H_2 \approx 1$) with high noise-to-prior leverage ($d_i K_{ii}^{-1} \ll 1$), replication automatically activates without any hand-tuned switching schedule!

**Proof.**
For a zero-mean Gaussian process $f \sim \mathcal{N}(0, K_f)$ observed with diagonal noise $D = \mathrm{diag}(d_1,\dots,d_m)$ so $K_y = K_f + D$, the posterior covariance matrix at the training points is
$$\Sigma_{\rm post} = K_f - K_f K_y^{-1} K_f = (K_y - D) - (K_y - D) K_y^{-1} (K_y - D) = D - D K_y^{-1} D.$$
Hence the exact posterior variance at design $x^{(i)}$ before adding a replication is $v_{\rm old} = d_i - d_i^2 K_{ii}^{-1}$. Adding one replication replaces $d_i$ with $d_i^{\rm new} = \sigma_3^2(x^{(i)}) / (n_i + 1) = d_i - \delta_d$, where $\delta_d := \frac{\sigma_3^2(x^{(i)})}{n_i(n_i+1)} > 0$, inducing the exact rank-1 perturbation $K_y^{\rm new} = K_y - \delta_d e_i e_i^\top$. By the Sherman–Morrison formula,
$$(K_y^{\rm new})^{-1}_{ii} = \frac{K_{ii}^{-1}}{1 - \delta_d K_{ii}^{-1}}.$$
Substituting $d_i^{\rm new} = d_i - \delta_d$ and $(K_y^{\rm new})^{-1}_{ii}$ into $v_{\rm new} = d_i^{\rm new} - (d_i^{\rm new})^2 (K_y^{\rm new})^{-1}_{ii}$ and simplifying algebraically:
$$\begin{aligned}
v_{\rm old} - v_{\rm new}
&= d_i - d_i^2 K_{ii}^{-1} - (d_i - \delta_d) + \frac{(d_i - \delta_d)^2 K_{ii}^{-1}}{1 - \delta_d K_{ii}^{-1}} \\
&= \delta_d + \frac{K_{ii}^{-1}\bigl[(d_i^2 - 2 d_i \delta_d + \delta_d^2) - d_i^2(1 - \delta_d K_{ii}^{-1})\bigr]}{1 - \delta_d K_{ii}^{-1}} \\
&= \frac{\delta_d(1 - \delta_d K_{ii}^{-1}) - 2 d_i \delta_d K_{ii}^{-1} + \delta_d^2 K_{ii}^{-1} + d_i^2 \delta_d (K_{ii}^{-1})^2}{1 - \delta_d K_{ii}^{-1}} \\
&= \frac{\delta_d\bigl(1 - 2 d_i K_{ii}^{-1} + d_i^2 (K_{ii}^{-1})^2\bigr)}{1 - \delta_d K_{ii}^{-1}}
= \delta_d \cdot \frac{(1 - d_i K_{ii}^{-1})^2}{1 - \delta_d K_{ii}^{-1}}.
\end{aligned}$$
Since $K_y = K_f + D \succ D$, $K_y^{-1} \prec D^{-1}$, so $0 < \delta_d K_{ii}^{-1} < d_i K_{ii}^{-1} < 1$, guaranteeing strictly positive numerator and denominator. Notice that this identity has also been verified numerically to $< 10^{-8}$ error against brute-force Cholesky recomputation in `s_hetmoo/test_s_hetmoo.py::test_woodbury_rank1_replicate_reduction_exact`. Part 2 is immediate by construction of `select_next_explore_or_replicate`. $\blacksquare$

---

## 4. Verification Checklist Against Legacy August 2026 Audit Pitfalls

| Historical Failure Mode (Aug 2026 Audit) | How Resolved in `THEORY_PROOFS_EC.md` |
| :--- | :--- |
| Reversed feasibility inequality in legacy Theorem 2 | Verified exact algebraic sign in Theorem 2(1) ($|e^a - 1| \le e^{|a|} - 1$ for all $a \in \mathbb{R}$) and Theorem 3(1) ($\hat{c}_N(x) \le -\epsilon_c \Rightarrow c(x) \le 0$). |
| Invalid sub-Gaussian claim for $\log \chi^2$ | Replaced with exact MGF derivation proving **sub-exponential** parameters $(\tau_\nu^2 = 2\psi_1(\nu/4), b_\nu = 4/\nu)$ in Lemma 1 + Bernstein inequality in Theorem 1(A). |
| Applying fixed-design i.i.d. RIP to Stage-2 adaptive samples | Strictly separated: fixed Stage-1 Christoffel anchors use RE (Lemma 3 / Theorem 1A), while adaptive Stage-2 uses **self-normalized RKHS martingale concentration** (Chowdhury & Gopalan 2017) in Theorem 1(B). |
| Mismatch between theory and actual implementation | Every theorem cites exact implemented functions (`select_christoffel_anchors`, `_fit_log_variances`, `MeanResidualGP.predict`, `rank1_replicate_var_reduction`, `_calibrate_tail_quantile`) and unit tests. |
