# Symbol, Formula, and Acronym Audit Report (`OR-v7`)

Automated traceability audit verifying strict 1-to-1 symbol bijection, complete mathematical formula catalog, and acronym hygiene across the Main Manuscript and Electronic Companion.

## Executive Summary Counts
- **Master Mathematical Symbols & Sub/Superscript Groups Audited:** `55` (strict 1-to-1 bijection; **0 symbol collisions**).
- **Displayed & Numbered Mathematical Equations/Expressions Audited:** `27` total (`16` in Main Manuscript [all in Sections 3--4; **0 in Introduction**], `11` in Electronic Companion).
- **Technical Acronyms Audited Across Text, Tables & Figures:** `52` (**0 overlapping or misexpanded acronyms**; VEPM verified as *Variance Estimation Parametric Model*).

### Major Legacy Symbol Collisions Resolved in `OR-v7`
1. `$\xi$` split cleanly into `$\xi$` (simulation random stream), `$u_{k,i}$` (centered pure-error log-variance noise), and `$\Upsilon_{\mathrm{day}}$` (daily ED demand surge).
2. `$A$` / `$\mathcal{F}$` split cleanly into `$\widehat{\mathcal{P}}$` (returned Pareto set, eliminating all `$|A|$` table collisions), `$\mathcal{A}_{t_3}$` (Stage-3 active finalists), `$\mathcal{F}^*$` (true chance-feasible set), `$M_k$` (trend posterior precision matrix), and `$A_G$` (graph adjacency matrix).
3. `$B$` / `$V$` split cleanly into `$B_\psi$` (dictionary envelope), `$R_{\mathrm{TR}}$` (trust-region count), `$V_k$` (UK latent posterior covariance), `$\mathcal{U}_{\mathrm{vis}}$` (visited set), `$\mathcal{I}_{\mathrm{vis}}$` (visited safe interior), and `$\mathcal{V}_{\mathrm{veto}}$` (Stage-3 vetoed set).
4. `$\tau$` split cleanly into `$\tau$` (chance-constraint threshold), `$\kappa_{\mathrm{SE},\nu}^2$` (sub-exponential proxy), `$\varsigma_k^2$` (residual GP signal variance), `$\vartheta_{\mathrm{dom}}$` (domain type), and `$\kappa_{\mathrm{epi}}$` (epistemic filter).
5. `$\gamma$` / `$\theta$` / `$\psi$` / `$\omega$` split cleanly into `$\theta_k$` (log-variance coefficients), `$\gamma_{\mathrm{term}}$` (admission threshold), `$c_{\mathrm{eBIC}}$` (eBIC penalty), `$p_{\mathrm{veto}}$` (binomial veto threshold), `$\delta_{\mathrm{nc}}$` (noncentrality parameter), `$\hat{s}_{\mathrm{proj},k}$` (projection slope), `$\varphi_v,\varphi_\mu$` (dictionary bases), `$\psi,\psi_1$` (digamma/trigamma), `$\omega_{k,i}$` (inverse-trigamma weights), and `$W_g^{\mathrm{GH}}$` (Gauss--Hermite weights).

## 1. Master Symbol Bijection Inventory
| # | Symbol | First-Use Location | Authentic Mathematical / Physical Meaning | Collision Status |
|---:|---|---|---|---|
| 1 | $\mathcal{X}$ | Main Sec. 3.1 | Finite $d$-dimensional integer decision lattice $\prod_{j=1}^d \{x_{L,j},\dots,x_{U,j}\}$ | Unique (Main & EC) |
| 2 | $d$ | Main Sec. 3.1 | Dimension of the discrete decision vector $x \in \mathcal{X}$ | Unique (Main & EC) |
| 3 | $x, x_i, x^*$ | Main Sec. 3.1 | Decision vector; $i$-th unique visited design; true Pareto-optimal design | Unique (Main & EC) |
| 4 | $x_{L,j}, x_{U,j}$ | Main Sec. 3.1 | Lower and upper integer bounds of decision coordinate $j \in \{1,\dots,d\}$ | Unique (Main & EC) |
| 5 | $\xi$ | Main Sec. 3.1 | Independent simulation random stream driving a single replication | Unique (Reserved strictly for RNG stream) |
| 6 | $Y_k(x,\xi)$ | Main Sec. 3.1 | Simulated response on channel $k\in\{1,2,3\}$ ($k=1,2$ objectives; $k=3$ constraint) | Unique (Main & EC) |
| 7 | $\mu_k(x), \hat{\mu}_k(x)$ | Main Sec. 3.1--3.2 | True expected response and UK posterior mean on channel $k$ | Unique (Main & EC) |
| 8 | $\sigma_k^2(x), \hat{\sigma}_k^2(x)$ | Main Sec. 3.1--3.2 | True and estimated intrinsic simulation variance on channel $k$ | Unique (Main & EC) |
| 9 | $\eta_k(x), \hat{\eta}_k(x)$ | Main Sec. 3.1--3.2 | True and predicted log-variance surface $\log\sigma_k^2(x)$ on stochastic channel $k$ | Unique (Main & EC) |
| 10 | $\varepsilon_k(x,\xi)$ | Main Sec. 3.1 | Zero-mean unit-variance standardized simulation innovation on channel $k$ | Unique (Main & EC) |
| 11 | $\tau, \tau_W$ | Main Sec. 3.1 | Chance-constraint threshold on $Y_3$ (and raw physical threshold before strictly increasing map $g$) | Unique (Reserved strictly for threshold) |
| 12 | $\alpha$ | Main Sec. 3.1 | Allowable physical constraint violation probability ($\alpha=0.05$) | Unique (Main & EC) |
| 13 | $N, N_1, N_2, N_3$ | Main Sec. 3.1, 4 | Total optimization budget and Stage-1/2/3 evaluation allocations ($N_1+N_2+N_3=N$) | Unique (Main & EC) |
| 14 | $p(x), \hat{p}_{\mathrm{OOS}}(x)$ | Main Sec. 3.1, 5.2 | True physical violation probability $\mathbb{P}(Y_3>\tau)$ and 1,000-scenario OOS estimate | Unique (Main & EC) |
| 15 | $\mathcal{F}^*$ | Main Sec. 3.1 | True chance-feasible design set $\{x\in\mathcal{X}: p(x)\le\alpha\}$ | Unique (Main & EC) |
| 16 | $\mathcal{P}^*, \widehat{\mathcal{P}}$ | Main Sec. 3.1 | True chance-feasible Pareto front and algorithm-returned Pareto recommendation set | Unique (Replaces legacy |A|) |
| 17 | $q(x), \hat{q}_{1-\alpha}, z_{1-\alpha}$ | Main Sec. 3.1 | True standardized $(1-\alpha)$-quantile, empirically calibrated working quantile, and Gaussian quantile $\Phi^{-1}(1-\alpha)$ | Unique (Main & EC) |
| 18 | $c(x), \hat{c}(x)$ | Main Sec. 3.1, 4.3 | True and estimated upper-tail chance margin $\mu_3(x)+q(x)\sigma_3(x)-\tau$ | Unique (Main & EC) |
| 19 | $\Phi(\cdot)$ | Main Sec. 3.1 | Standard normal cumulative distribution function | Unique (Main & EC) |
| 20 | $\vartheta_{\mathrm{dom}}$ | Main Sec. 3.2 | Public domain structural geometry type $\in\{\text{box},\text{profile},\text{graph}\}$ | Unique (Distinct from $\tau$) |
| 21 | $P_{j,1}, P_{j,2}, P_{j,3}$ | Main Sec. 3.2 | Discrete Gram--Schmidt orthonormal polynomials (degrees 1--3) on coordinate $j$ | Unique (Main & EC) |
| 22 | $\varphi_v(x), \varphi_\mu(x)$ | Main Sec. 3.2 | Public zero-mean variance ($\mathbb{R}^{p_v}$) and mean ($\mathbb{R}^{p_\mu}$) dictionary feature vectors | Unique (Distinct from digamma $\psi$) |
| 23 | $A_G$ | Main Sec. 3.2 | Public facility graph adjacency matrix | Unique (Distinct from trend precision $M_k$) |
| 24 | $\mathcal{D}_t, m, n_i$ | Main Sec. 3.2 | Simulation archive at step $t$, count of unique visited designs, and replication count at $x_i$ | Unique (Main & EC) |
| 25 | $\bar{Y}_{k,i}, \mathrm{SSE}_{k,i}$ | Main Sec. 3.2 | Within-design sample mean and sum of squared deviations at $x_i$ on channel $k$ | Unique (Main & EC) |
| 26 | $H_k, h_k(x), \beta_k$ | Main Sec. 3.2 | Mean trend design matrix ($m\times p_k$), trend vector at $x$, and linear trend coefficient vector | Unique (Main & EC) |
| 27 | $z_k(x), d_{\mathrm{sub}}$ | Main Sec. 3.2 | Compressed active-subspace projection and its dimension ($d_{\mathrm{sub}}\le 8$) | Unique (Main & EC) |
| 28 | $K_{f,k}, k_{f,k}(x), \varsigma_k^2, \ell_k$ | Main Sec. 3.2 | Mat\'ern-5/2 residual GP covariance matrix/vector, signal variance, and lengthscale | Unique (Distinct from $\tau$) |
| 29 | $\Lambda_k, D_k, d_{k,i}, d_{\min}$ | Main Sec. 3.2 | Trend prior precision, diagonal working noise matrix, entries $\max(\hat{\sigma}_k^2/n_i, d_{\min})$, floor | Unique (Main & EC) |
| 30 | $K_k, M_k, Q_k$ | Main Sec. 3.2 | Total covariance $K_{f,k}+D_k$, trend precision $H_k^\top K_k^{-1}H_k+\Lambda_k$, and full-UK precision matrix | Unique (Main & EC) |
| 31 | $\hat{v}_{\mu,k}(x), \hat{v}_{\eta,k}(x)$ | Main Sec. 3.2--3.3 | Posterior epistemic variance of mean $\mu_k(x)$ and log-variance $\eta_k(x)$ | Unique (Main & EC) |
| 32 | $W_g^{\mathrm{GH}}, \zeta_g^{\mathrm{GH}}$ | Main Sec. 3.3 | 7-point Gauss--Hermite quadrature weights and nodes ($g=1,\dots,7$) | Unique (Distinct from $\omega_{k,i}$) |
| 33 | $\widehat{P}_{\mathrm{feas}}(x), \widehat{P}_{\mathrm{hyb}}(x)$ | Main Sec. 3.3, EC A.4 | Quadrature working chance-feasibility probability (pure surrogate and Stage-3 hybrid) | Unique (Main & EC) |
| 34 | $\mathcal{R}, \mathcal{S}$ | Main Sec. 4.1 | Disjoint index sets of replicated designs ($n_i\ge 2$) and singleton designs ($n_j=1$) | Unique (Main & EC) |
| 35 | $m_0, m_{\mathrm{pe}}, m_{\mathrm{sc}}, r_0$ | Main Sec. 4.1 | Stage-1 total unique designs, replicated pure-error anchors, spatial scouts, and initial reps ($r_0=3$) | Unique (Main & EC) |
| 36 | $\mathcal{L}_0, \ell_{\mathrm{lev},t}(x), \lambda_0$ | Main Sec. 4.1 | Stage-1 stratified LHD pool ($1{,}600$), ridge leverage score, and leverage ridge penalty ($0.25$) | Unique (Main & EC) |
| 37 | $\psi(\cdot), \psi_1(\cdot), \Gamma(\cdot)$ | Main Sec. 4.1, EC B.1 | Digamma, trigamma, and Gamma special functions | Unique (Reserved strictly for special funcs) |
| 38 | $\nu_i, \tilde{\nu}_i, \nu_0, c_r$ | Main Sec. 4.1--4.2 | Pure-error degrees of freedom $n_i-1$, EB-moderated df $\nu_i+\nu_0$, prior df ($0.08$), bias shift | Unique (Main & EC) |
| 39 | $S_{k,i}^2, w_{k,i}, u_{k,i}$ | Main Sec. 4.1--4.2 | Within-design sample variance, bias-corrected log-variance target, and centered error $w_{k,i}-\eta_k(x_i)$ | Unique (Distinct from $\xi$) |
| 40 | $\kappa_{\mathrm{SE},\nu}^2, b_\nu$ | Main Sec. 4.1 | Sub-exponential variance proxy $2\psi_1(\nu/4)$ and scale $4/\nu$ of log-Gamma error $u$ | Unique (Distinct from $\tau$) |
| 41 | $\phi(r)$ | Main Sec. 4.1 | Per-evaluation log-variance noise factor $r\psi_1((r-1)/2)$ | Unique (Main & EC) |
| 42 | $\delta_{\mathrm{nc}}, c_{\mathrm{res}}, b(\delta_{\mathrm{nc}})$ | Main Sec. 4.2 | Noncentral-$\chi^2_1$ noncentrality parameter, residual bias shift, and strictly positive bias function | Unique (Distinct from $\theta_k$) |
| 43 | $\omega_{k,i}, n_{\mathrm{eff}}$ | Main Sec. 4.2 | Inverse-trigamma regression precision weights and Kish effective sample size | Unique (Main & EC) |
| 44 | $s_{0,k}^2, s_{\mathrm{geom},k}^2, \mathcal{C}_k$ | Main Sec. 4.2, EC A.2 | Quiet empirical-Bayes prior variance, geometric anchor scale, and zero-variation tie set | Unique (Main & EC) |
| 45 | $\theta_k, \hat{\theta}_k, \Sigma_{\theta,k}, \widehat{J}_{v,k}$ | Main Sec. 4.2, EC A.2 | Log-variance regression coefficients, Bayesian ridge posterior, and selected variance feature indices | Unique (Distinct from $\gamma_{\mathrm{term}}$) |
| 46 | $\hat{s}_{\mathrm{proj},k}, \kappa_{\mathrm{audit},k}, \kappa_{\mathrm{epi}}$ | Main Sec. 4.2, EC A.2 | 1-df $\mathcal{S}\to\mathcal{R}$ projection slope, anchor calibration trust factor, epistemic filter threshold | Unique (Main & EC) |
| 47 | $c_{\mathrm{eBIC}}, \rho_k, \delta_{\mathrm{post},k}$ | Main Sec. 4.2, EC A.2 | Extended BIC penalty constant, variance shrinkage weight $\in[0,1]$, post-pooling Total-SSE shift | Unique (Main & EC) |
| 48 | $B_\psi, J_v^*, s_v^*, \kappa_{\mathrm{RE}}, \lambda_{\mathrm{Lasso}}$ | Main Sec. 4.2, EC B.3 | Dictionary envelope bound, true variance support, sparsity, RE constant, and auxiliary Lasso penalty | Unique (Distinct from $R_{\mathrm{TR}}$) |
| 49 | $w_{\mathrm{hyb},i}, \tilde{s}_{3,i}^2, \mu_{3,i}^{\mathrm{hyb}}, \sigma_{3,i}^{2,\mathrm{hyb}}, v_{\mu,3,i}^{\mathrm{hyb}}$ | Main Sec. 4.3 | Stage-3 empirical safeguard blend weight, moderated variance, and conservative hybrid moments | Unique (Main & EC) |
| 50 | $K, k_i, G_{\mathrm{bin}}, p_{\mathrm{veto}}, k^\star(n), D_{\mathrm{KL}}$ | Main Sec. 4.3, EC A.4 | Constraint exceedance count, binomial veto indicator, threshold ($0.30$), max clean count, binary KL divergence | Unique (Main & EC) |
| 51 | $R_{\mathrm{TR}}, r_{\mathrm{TR},b}, \alpha_{\mathrm{cEHVI}}, \alpha_{\mathrm{rep}}$ | Main Sec. 4.4, EC A.3 | Number of trust regions ($4$), region radii, constrained EHVI score, and replication acquisition score | Unique (Main & EC) |
| 52 | $e_{-i,k}, v_{-i,k}^{\mathrm{LOO}}, V_k, \delta_{k,i}$ | Main Sec. 4.4, EC B.3 | Full-UK LOO residual, LOO observation variance, latent posterior covariance $D_k-D_k Q_k D_k$, rank-1 noise change | Unique (Main & EC) |
| 53 | $\mathcal{A}_{t_3}, \mathcal{V}_{\mathrm{veto}}, q_{\max}, \gamma_{\mathrm{term}}, \varepsilon_{\mathrm{tie}}$ | Main Sec. 4.4, EC A.4 | Stage-3 active finalists, vetoed set, finalist cap ($12$), admission threshold ($0.72$), tie tolerance ($10^{-8}$) | Unique (Main & EC) |
| 54 | $\mathcal{U}_{\mathrm{vis}}, \mathcal{I}, \mathcal{I}_{\mathrm{vis}}, \mathcal{C}_{\mathrm{adm}}, a_{\mathrm{buf}}, \delta_{\mathrm{sel}}, \epsilon_c, \epsilon_k$ | Main Sec. 4.4, EC B.4 | Visited designs, safe interior, visited interior, admitted set, margin buffer, selection gap, uniform error bounds | Unique (Main & EC) |
| 55 | $\Upsilon_{\mathrm{day}}, W_{90}, P_{\mathrm{grid},h}$ | Main Sec. 5.2, EC C.1 | ED daily demand-surge multiplier, daily 90th-percentile patient wait, and hourly microgrid feeder import | Unique (Operational models only) |

## 2. Complete Formula & Displayed Expression Inventory
| # | Source File | Label | Expression Preview |
|---:|---|---|---|
| 1 | `main_sec1_to_4.tex` | `eq:problem` | `\begin{equation} \min_{x\in\Xcal}\;\big(\mu_1(x),\,\mu_2(x)\big) \qquad\text{subject to}\qquad \Prob\big(Y_3(x,\xi)\le\tau\big)\ge...` |
| 2 | `main_sec1_to_4.tex` | `eq:loc_scale` | `\begin{equation} Y_k(x,\xi)=\mu_k(x)+\sigma_k(x)\,\varepsilon_k(x,\xi), \qquad \E[\varepsilon_k(x,\xi)]=0,\quad \mathrm{Var}(\vare...` |
| 3 | `main_sec1_to_4.tex` | `eq:chance_margin` | `\begin{equation} c(x)\;\coloneqq\;\mu_3(x)+q(x)\,\sigma_3(x)-\tau\;\le\;0. \label{eq:chance_margin} \end{equation}` |
| 4 | `main_sec1_to_4.tex` | `eq:uk_model` | `\begin{equation} \bar{Y}_k \;=\; H_k\beta_k + f_k + e_k, \qquad \beta_k\sim\mathcal{N}(0,\Lambda_k^{-1}),\quad f_k\sim\mathcal{N}(...` |
| 5 | `main_sec1_to_4.tex` | `eq:uk_precision` | `\begin{equation} Q_k \;=\; K_k^{-1}-K_k^{-1}H_k M_k^{-1}H_k^\top K_k^{-1}. \label{eq:uk_precision} \end{equation}` |
| 6 | `main_sec1_to_4.tex` | `eq:uk_mean, eq:uk_var` | `\begin{align} \hat\mu_k(x) &= h_k(x)^\top\hat\beta_k + k_{f,k}(x)^\top K_k^{-1}(\bar{Y}_k-H_k\hat\beta_k), \qquad \hat\beta_k = M_...` |
| 7 | `main_sec1_to_4.tex` | `eq:gh_pfeas` | `\begin{equation} \widehat{P}_{\mathrm{feas}}(x) \;=\; \sum_{g=1}^{7} W_g^{\mathrm{GH}}\, \Phi\!\left(\frac{\tau-\hat\mu_3(x)-\hat ...` |
| 8 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\[ \phi(2)=\pi^2\approx 9.870,\qquad \phi(3)=\frac{\pi^2}{2}\approx 4.935,\qquad \phi(4)=2\pi^2-16\approx 3.739,\qquad \lim_{r\to\...` |
| 9 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\[ \E[\log e^2-c_{\mathrm{res}}]-\log\sigma^2(x)=b(\delta_{\mathrm{nc}})=\sum_{j=1}^\infty e^{-\delta_{\mathrm{nc}}/2}\frac{(\delt...` |
| 10 | `main_sec1_to_4.tex` | `eq:post_sse` | `\begin{equation} \delta_{\mathrm{post},k}=\log\!\left(\frac{\sum_{i\in\mathcal{R}}\mathrm{SSE}_{k,i}}{\sum_{i\in\mathcal{R}}\nu_i\...` |
| 11 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\[ \sum_{i\in\mathcal{R}}\nu_i\hat\sigma_{\mathrm{final}}^2(x_i)=\sum_{i\in\mathcal{R}}\mathrm{SSE}_i, \qquad\text{with}\qquad \E\...` |
| 12 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\[ \\|\hat\theta^{\mathrm{Lasso}}-\theta\\|_2\le\frac{3\lambda_{\mathrm{Lasso}}\sqrt{s_v^*}}{\kappa_{\mathrm{RE}}^2}, \qquad \sup_{x...` |
| 13 | `main_sec1_to_4.tex` | `eq:hyb_mu, eq:hyb_sig, eq:hyb_var` | `\begin{align} \mu_{3,i}^{\mathrm{hyb}}&=\max\!\big(\hat\mu_3(x_i),\,(1-w_{\mathrm{hyb},i})\hat\mu_3(x_i)+w_{\mathrm{hyb},i}\bar{Y}...` |
| 14 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\[ \|\hat c(x)-c(x)\|\le\|\hat\mu_3(x)-\mu_3(x)\|+\|\hat q\|\sigma_3(x)\!\left(e^{\|\hat\eta_3(x)-\eta_3(x)\|/2}-1\right)+\sigma_3(x)\|\hat...` |
| 15 | `main_sec1_to_4.tex` | `eq:uk_rank1` | `\begin{equation} (V_k)_{ii}-(V_k^{\mathrm{new}})_{ii}=\frac{-\delta_{k,i}\big(1-d_{k,i}(Q_k)_{ii}\big)^2}{1+\delta_{k,i}(Q_k)_{ii}...` |
| 16 | `main_sec1_to_4.tex` | `eq:hv_decomp` | `\begin{equation} \HV(\Fcal^*)-\HV(\widehat{\mathcal{P}})\le \underbrace{\big[\HV(\Fcal^*)-\HV(\mathcal{I})\big]}_{\text{boundary b...` |
| 17 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\[ N_1=\min\!\big(\max(24,\mathrm{round}(\pi_1 N)),\, N_{1,\max}\big),\qquad N_3=\mathrm{round}(\pi_3 N),\qquad N_2=N-N_1-N_3. \]` |
| 18 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\[ w_{k,i}=\log\!\left(\frac{\mathrm{SSE}_{k,i}+\nu_0 s_{0,k}^2}{\tilde\nu_i}\right)-\psi(\tilde\nu_i/2)+\log(\tilde\nu_i/2),\qqua...` |
| 19 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \log\E\!\big[e^{t u}\big]\le\frac{t^2}{2}\psi_1(\nu/4)\qquad \text{for all } \|t\|\le\nu/4. \]` |
| 20 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \phi(2)=\pi^2\approx 9.870,\qquad \phi(3)=\frac{\pi^2}{2}\approx 4.935,\qquad \phi(4)=2\pi^2-16\approx 3.739,\qquad \lim_{r\to\...` |
| 21 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \E[\log e^2-c_{\mathrm{res}}]-\log\sigma^2(x)=b(\delta_{\mathrm{nc}})=\sum_{j=1}^\infty e^{-\delta_{\mathrm{nc}}/2}\frac{(\delt...` |
| 22 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \delta_{\mathrm{post}}=\log\!\left(\frac{\sum_{i\in\mathcal{R}}\mathrm{SSE}_i}{\sum_{i\in\mathcal{R}}\nu_i\exp(\tilde\eta(x_i))...` |
| 23 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ V_{ii}-V_{ii}^{\mathrm{new}}=\frac{-\delta_i(1-d_i Q_{ii})^2}{1+\delta_i Q_{ii}}\ge 0. \]` |
| 24 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \mathrm{Var}\!\big(\bar\mu_{3,i}^{\mathrm{blend}}-\mu_3(x_i)\big) \le (1-w)\,v_{\mu,3,i}+w\,v_{\mathrm{emp},i}, \]` |
| 25 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \|\hat{c}(x)-c(x)\|\le\|\hat{\mu}_3(x)-\mu_3(x)\|+\|\hat{q}\|\sigma_3(x)\!\left(e^{\|\hat{\eta}_3(x)-\eta_3(x)\|/2}-1\right)+\sigma_3(x...` |
| 26 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \Prob\big(G_{\mathrm{bin}}(K;n)=1\big)=\Prob\big(\mathrm{Bin}(n,p(x))\le k^\star(n)\big)\le\exp\!\left(-n\,D_{\mathrm{KL}}\!\le...` |
| 27 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \HV(\Fcal^*)-\HV(\widehat{\mathcal{P}})\le\underbrace{[\HV(\Fcal^*)-\HV(\mathcal{I})]}_{\text{boundary buffer gap}}+\underbrace...` |

## 3. Master Acronym Inventory
| # | Acronym | Exact Full Expansion | First-Use Location |
|---:|---|---|---|
| 1 | **ARD** | Automatic Relevance Determination | Main Sec. 5 / EC C.1 |
| 2 | **BESS** | Battery Energy Storage System | Main Sec. 5.2 / EC C.1 |
| 3 | **BIC** | Bayesian Information Criterion | Main Sec. 2.3 / 4.2 |
| 4 | **BO** | Bayesian Optimization | Main Sec. 1.2 |
| 5 | **CAISO** | California Independent System Operator | Main Sec. 1.3 |
| 6 | **CDF** | Cumulative Distribution Function | Main Sec. 3.1 / Fig. 4--5 |
| 7 | **CV** | Coefficient of Variation | Main Sec. 5.2 |
| 8 | **CVR** | Constraint Violation Rate (Infeasible Recommendation Rate) | Main Sec. 5.1 |
| 9 | **DCT** | Discrete Cosine Transform (specifically DCT-II) | Main Sec. 3.2 |
| 10 | **DES** | Discrete-Event Simulation | Main Sec. 5.2 |
| 11 | **DKW** | Dvoretzky--Kiefer--Wolfowitz | EC App. B.4 |
| 12 | **DOvS** | Discrete Optimization via Simulation | Main Sec. 1.2 |
| 13 | **EB** | Empirical Bayes | Main Sec. 4.2 / EC Table A.1 |
| 14 | **EC** | Electronic Companion | Main Sec. 1.3 |
| 15 | **ED** | Emergency Department | Main Sec. 5.2 |
| 16 | **EHVI** | Expected Hypervolume Improvement | Main Sec. 1.3 |
| 17 | **EI** | Expected Improvement | Main Sec. 2.3 |
| 18 | **EV** | Electric Vehicle | Main Sec. 5.2 |
| 19 | **GLS** | Generalized Least Squares | Main Sec. 4.4 |
| 20 | **GMRF** | Gaussian Markov Random Field | Main Sec. 2.1 |
| 21 | **GP** | Gaussian Process | Main Sec. 1.2 |
| 22 | **HV** | Hypervolume | Main Sec. 4.4 / 5.1 |
| 23 | **IGD** | Inverted Generational Distance | Main Sec. 5.1 / EC C.2 |
| 24 | **IMSPE** | Integrated Mean-Squared Prediction Error | Main Sec. 2.2 |
| 25 | **KG** | Knowledge Gradient | Main Sec. 2.2 |
| 26 | **KL** | Kullback--Leibler | Main Sec. 4.3 |
| 27 | **LHD** | Latin Hypercube Design | EC App. C.1 |
| 28 | **LOO** | Leave-One-Design-Out (Leave-One-Out) | Main Sec. 4.2 |
| 29 | **MCMC** | Markov Chain Monte Carlo | EC App. C.1 |
| 30 | **MEI** | Modified Expected Improvement | Main Sec. 2.2 |
| 31 | **MLE** | Maximum Likelihood Estimation | EC App. C.1 |
| 32 | **MOBO** | Multi-Objective Bayesian Optimization | Main Table 1 |
| 33 | **MOCBA** | Multi-Objective Optimal Computing Budget Allocation | Main Sec. 2.1 |
| 34 | **MORBO** | Multi-Objective Trust Region Bayesian Optimization | Main Sec. 2.3 |
| 35 | **MSE** | Mean Squared Error | Main Sec. 4.2 |
| 36 | **NUTS** | No-U-Turn Sampler | EC App. C.1 |
| 37 | **OCBA** | Optimal Computing Budget Allocation | Main Sec. 2.1 |
| 38 | **OOS** | Out-of-Sample | Main Sec. 5.2 |
| 39 | **PV** | Photovoltaic | Main Sec. 5.2 |
| 40 | **QMC** | Quasi-Monte Carlo | EC App. C.1 |
| 41 | **RBF** | Radial Basis Function | EC App. C.1 |
| 42 | **RMSE** | Root Mean Squared Error | Main Sec. 5.1 |
| 43 | **SAASBO** | Sparse Axis-Aligned Subspace Bayesian Optimization | Main Sec. 2.3 |
| 44 | **SCBO** | Scalable Constrained Bayesian Optimization | Main Sec. 2.3 |
| 45 | **SD** | Standard Deviation | Main Sec. 5.1 |
| 46 | **SE** | Standard Error | Main Fig. 1 / EC A.4 |
| 47 | **SK** | Stochastic Kriging | Main Sec. 2.2 / EC C.1 |
| 48 | **SO** | Simulation Optimization | Main Sec. 1.1 |
| 49 | **SSE** | Sum of Squared Errors (Within-Design Sum of Squared Deviations) | Main Sec. 3.2 |
| 50 | **TR** | Trust Region | Main Sec. 4.4 / EC C.1 |
| 51 | **UK** | Universal Kriging | Main Sec. 4.2 |
| 52 | **VEPM** | Variance Estimation Parametric Model | EC App. C.1 |
