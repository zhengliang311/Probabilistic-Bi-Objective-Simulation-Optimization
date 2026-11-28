# Curated Symbol Registry, Displayed-Equation Catalog, and First-Use Acronym Scan (`OR-v9`)

> **Methodological Scope Notice:** Section 1 below is an author-curated registry of notation groups across the Main Manuscript and Electronic Companion (reviewed manually rather than parsed by a general semantic analyzer). Section 2 is an automated extraction of displayed/numbered LaTeX math environments (`equation`, `align`, `\[...\]`). Section 3 is an automated reading-order scan checking that every registered acronym appearing in Main or EC is expanded at or before its first standalone occurrence.

## Summary Counts
- **Author-Curated Notation Groups Listed:** `66` (manually maintained; not a proof of semantic completeness). Operational figure coordinates denote independent-validation estimates, not true means.
- **Extracted Displayed/Numbered LaTeX Math Blocks:** `98` total (`31` in Main Sections 3--4, **0 in Introduction**; `67` in Electronic Companion).
- **Registered Acronyms Scanned in Reading Order:** `50` (`0` automated first-use expansion failures).

## 1. Author-Curated Symbol & Notation-Group Registry
| # | Notation Group | First-Use Location | Intended Mathematical / Physical Role | Scope Note |
|---:|---|---|---|---|
| 1 | $B_{\mathrm{pe}}, m_r$ | Main Sec. 4.1 / EC B.1 | Pure-error budget cap and integer anchor count floor(B_pe/r) | Exact integer-budget variance distinct from efficiency proxy |
| 2 | $\eta_g(x), \sigma_g(x)$ | Main Sec. 3.3 / EC A.3 | Hermite log-variance node and conditional scale | Working quadrature probability |
| 3 | $\mathcal P_t, P_i, H_i, J_i$ | Main Sec. 4.4 / EC A.3 | Predicted feasible frontier, working feasibility probability, marginal HV contribution, and frontier-relevance factor | Replication score |
| 4 | $\mathcal C_{\mathrm{rep}}, a_i, b_i, h_i, I_i$ | EC A.3 | Eligible replication indices, relative mean/scale information decreases, normalized binary entropy, and combined information factor | Stage-2 allocation |
| 5 | $\eta_w, d_{\mathrm{pool}}, \Delta v_{\mu,i}$ | EC A.3 | Log-variance information weight, pooling attenuation, and conditional rank-one mean variance decrease | Distinct from a variance-learning switch |
| 6 | $v_{\eta,3,i}^{\mathrm{hyb}}$ | EC A.4 | Terminal working log-variance uncertainty with count-dependent cap | Hybrid assessment |
| 7 | $s_{c,i}, b_{\mathrm{rep}}(n_i), d_{\mathrm{cert},i}, \alpha_{\mathrm{conf}}(x_i)$ | EC A.4 | Surrogate margin standard error, low-count bonus, confirmation attenuation, and confirmation priority | Distinct from stage budget fractions pi_1 and pi_3 |
| 8 | $h, f_{\min}, a_\delta, \Delta_z, q_z$ | EC B.4 | Density neighborhood radius, density lower bound, CDF error, residual perturbation bound, and empirical quantile | Horizontal condition a_delta/f_min < h |
| 9 | $\varepsilon_{\mathrm{nug}}$ | EC B.3 | Shared numerical covariance nugget 10^-6 before and after the rank-one update | Distinct from observation-noise floor d_min = 10^-7 |
| 10 | $\mathcal{X}$ | Main Sec. 3.1 | Finite $d$-dimensional integer decision lattice $\prod_{j=1}^d \{x_{L,j},\dots,x_{U,j}\}$ | Main & EC |
| 11 | $d$ | Main Sec. 3.1 | Dimension of the discrete decision vector $x \in \mathcal{X}$ | Main & EC |
| 12 | $x, x_i, x^*$ | Main Sec. 3.1 | Decision vector; $i$-th unique visited design; true Pareto-optimal design | Main & EC |
| 13 | $x_{L,j}, x_{U,j}$ | Main Sec. 3.1 | Lower and upper integer bounds of decision coordinate $j \in \{1,\dots,d\}$ | Main & EC |
| 14 | $\xi$ | Main Sec. 3.1 | Independent simulation random stream driving a single replication | Reserved strictly for RNG stream |
| 15 | $Y_k(x,\xi)$ | Main Sec. 3.1 | Simulated response on channel $k\in\{1,2,3\}$ ($k=1,2$ objectives; $k=3$ constraint) | Main & EC |
| 16 | $\mu_k(x), \hat{\mu}_k(x)$ | Main Sec. 3.1--3.2 | True expected response and UK posterior mean on channel $k$ | Main & EC |
| 17 | $\hat\mu_k^{\mathrm{OOS}}(x)$ | Main Sec. 5.2 | Independent-validation sample mean of channel k; distinct from the true mean and fitted surrogate | Main & operational figures |
| 18 | $\tilde\mu_{k,i}, w_{\mathrm{obj},i}$ | Main Sec. 4.4 / EC A.4 | Terminal blended objective mean and empirical blending weight | Finalist selection and returned-set nondomination |
| 19 | $\sigma_k^2(x), \hat{\sigma}_k^2(x)$ | Main Sec. 3.1--3.2 | True and estimated intrinsic simulation variance on channel $k$ | Main & EC |
| 20 | $\eta_k(x), \hat{\eta}_k(x)$ | Main Sec. 3.1--3.2 | True and predicted log-variance surface $\log\sigma_k^2(x)$ on stochastic channel $k$ | Main & EC |
| 21 | $\varepsilon_k(x,\xi)$ | Main Sec. 3.1 | Zero-mean unit-variance standardized simulation innovation on channel $k$ | Main & EC |
| 22 | $\tau, \tau_W$ | Main Sec. 3.1 | Chance-constraint threshold on $Y_3$ (and raw physical threshold before strictly increasing map $g$) | Reserved strictly for threshold |
| 23 | $\alpha$ | Main Sec. 3.1 | Allowable physical constraint violation probability ($\alpha=0.05$) | Main & EC |
| 24 | $N, N_1, N_2, N_3$ | Main Sec. 3.1, 4 | Total optimization budget and Stage-1/2/3 evaluation allocations ($N_1+N_2+N_3=N$) | Main & EC |
| 25 | $p(x), \hat{p}_{\mathrm{OOS}}(x)$ | Main Sec. 3.1, 5.2 | True physical violation probability $\mathbb{P}(Y_3>\tau)$ and 1,000-scenario OOS estimate | Main & EC |
| 26 | $\mathcal{F}^*$ | Main Sec. 3.1 | True chance-feasible design set $\{x\in\mathcal{X}: p(x)\le\alpha\}$ | Main & EC |
| 27 | $\mathcal{P}^*, \widehat{\mathcal{P}}$ | Main Sec. 3.1 | True chance-feasible Pareto front and algorithm-returned Pareto recommendation set | Main & EC |
| 28 | $q(x), \hat{q}_{1-\alpha}, z_{1-\alpha}$ | Main Sec. 3.1 | True standardized $(1-\alpha)$-quantile, empirically calibrated working quantile, and Gaussian quantile $\Phi^{-1}(1-\alpha)$ | Main & EC |
| 29 | $c(x), \hat{c}(x)$ | Main Sec. 3.1, 4.3 | True and estimated upper-tail chance margin $\mu_3(x)+q(x)\sigma_3(x)-\tau$ | Main & EC |
| 30 | $\Phi(\cdot)$ | Main Sec. 3.1 | Standard normal cumulative distribution function | Main & EC |
| 31 | $\vartheta_{\mathrm{dom}}$ | Main Sec. 3.2 | Public domain structural geometry type $\in\{\text{box},\text{profile},\text{graph}\}$ | Distinct from $\tau$ |
| 32 | $P_{j,1}, P_{j,2}, P_{j,3}$ | Main Sec. 3.2 | Discrete Gram--Schmidt orthonormal polynomials (degrees 1--3) on coordinate $j$ | Main & EC |
| 33 | $\varphi_v(x), \varphi_\mu(x)$ | Main Sec. 3.2 | Public zero-mean variance ($\mathbb{R}^{p_v}$) and mean ($\mathbb{R}^{p_\mu}$) dictionary feature vectors | Distinct from digamma $\psi$ |
| 34 | $A_G$ | Main Sec. 3.2 | Public facility graph adjacency matrix | Distinct from trend precision $M_k$ |
| 35 | $\mathcal{D}_t, m, n_i$ | Main Sec. 3.2 | Simulation archive at step $t$, count of unique visited designs, and replication count at $x_i$ | Main & EC |
| 36 | $\bar{Y}_{k,i}, \mathrm{SSE}_{k,i}$ | Main Sec. 3.2 | Within-design sample mean and sum of squared deviations at $x_i$ on channel $k$ | Main & EC |
| 37 | $H_k, h_k(x), \beta_k$ | Main Sec. 3.2 | Mean trend design matrix ($m\times p_k$), trend vector at $x$, and linear trend coefficient vector | Main & EC |
| 38 | $z_k(x), d_{\mathrm{sub}}$ | Main Sec. 3.2 | Compressed active-subspace projection and its dimension ($d_{\mathrm{sub}}\le 8$) | Main & EC |
| 39 | $K_{f,k}, k_{f,k}(x), \varsigma_k^2, \ell_k$ | Main Sec. 3.2 | Mat\'ern-5/2 residual GP covariance matrix/vector, signal variance, and lengthscale | Distinct from $\tau$ |
| 40 | $\Lambda_k, D_k, d_{k,i}, d_{\min}$ | Main Sec. 3.2 | Trend prior precision, diagonal working noise matrix, entries $\max(\hat{\sigma}_k^2/n_i, d_{\min})$, floor | Main & EC |
| 41 | $K_k, M_k, Q_k$ | Main Sec. 3.2 | Total covariance $K_{f,k}+D_k$, trend precision $H_k^\top K_k^{-1}H_k+\Lambda_k$, and full-UK precision matrix | Main & EC |
| 42 | $\hat{v}_{\mu,k}(x), \hat{v}_{\eta,k}(x)$ | Main Sec. 3.2--3.3 | Posterior epistemic variance of mean $\mu_k(x)$ and log-variance $\eta_k(x)$ | Main & EC |
| 43 | $W_g^{\mathrm{GH}}, \zeta_g^{\mathrm{GH}}$ | Main Sec. 3.3 | 7-point Gauss--Hermite quadrature weights and nodes ($g=1,\dots,7$) | Distinct from $\omega_{k,i}$ |
| 44 | $\widehat{P}_{\mathrm{feas}}(x), \widehat{P}_{\mathrm{hyb}}(x)$ | Main Sec. 3.3, EC A.4 | Quadrature working chance-feasibility probability (pure surrogate and Stage-3 hybrid) | Main & EC |
| 45 | $\mathcal{R}, \mathcal{S}$ | Main Sec. 4.1 | Disjoint index sets of replicated designs ($n_i\ge 2$) and singleton designs ($n_j=1$) | Main & EC |
| 46 | $m_0, m_{\mathrm{pe}}, m_{\mathrm{sc}}, r_0$ | Main Sec. 4.1 | Stage-1 total unique designs, replicated pure-error anchors, spatial scouts, and initial reps ($r_0=3$) | Main & EC |
| 47 | $\mathcal{L}_0, \ell_{\mathrm{lev},t}(x), \lambda_0$ | Main Sec. 4.1 | Stage-1 stratified LHD pool ($1{,}600$), ridge leverage score, and leverage ridge penalty ($0.25$) | Main & EC |
| 48 | $\psi(\cdot), \psi_1(\cdot), \Gamma(\cdot)$ | Main Sec. 4.1, EC B.1 | Digamma, trigamma, and Gamma special functions | Reserved strictly for special funcs |
| 49 | $\nu_i, \tilde{\nu}_i, \nu_0, c_r$ | Main Sec. 4.1--4.2 | Pure-error degrees of freedom $n_i-1$, EB-moderated df $\nu_i+\nu_0$, prior df ($0.08$), bias shift | Main & EC |
| 50 | $S_{k,i}^2, w_{k,i}, u_{k,i}$ | Main Sec. 4.1--4.2 | Within-design sample variance, bias-corrected log-variance target, and centered error $w_{k,i}-\eta_k(x_i)$ | Distinct from $\xi$ |
| 51 | $\kappa_{\mathrm{sub},\nu}^2, b_\nu$ | Main Sec. 4.1 | Sub-exponential variance proxy $2\psi_1(\nu/4)$ and scale $4/\nu$ of log-Gamma error $u$ | Distinct from $\tau$ and $\mathrm{SE}$ |
| 52 | $\phi(r)$ | Main Sec. 4.1 | Per-evaluation log-variance noise factor $r\psi_1((r-1)/2)$ | Main & EC |
| 53 | $\delta_{\mathrm{nc}}, c_{\mathrm{res}}, b(\delta_{\mathrm{nc}})$ | Main Sec. 4.2 | Noncentral-$\chi^2_1$ noncentrality parameter, residual bias shift, and strictly positive bias function | Distinct from $\theta_k$ |
| 54 | $\omega_{k,i}, n_{\mathrm{eff}}$ | Main Sec. 4.2 | Inverse-trigamma regression precision weights and Kish effective sample size | Main & EC |
| 55 | $s_{0,k}^2, s_{\mathrm{geom},k}^2, \mathcal{C}_k$ | Main Sec. 4.2, EC A.2 | Lower-quantile empirical-Bayes prior variance, geometric pure-error scale, and zero-variation tie set | Main & EC |
| 56 | $\theta_k, \hat{\theta}_k, \Sigma_{\theta,k}, \widehat{J}_{v,k}$ | Main Sec. 4.2, EC A.2 | Log-variance regression coefficients, Bayesian ridge posterior, and selected variance feature indices | Distinct from $\gamma_{\mathrm{term}}$ |
| 57 | $\hat{s}_{\mathrm{proj},k}, \kappa_{\mathrm{cal},k}, m_{\mathrm{cal},k}, \kappa_{\mathrm{epi}}$ | Main Sec. 4.2, EC A.2 | One-df $\mathcal{S}\to\mathcal{R}$ projection slope, calibration factor and normalized median residual square using replicated pure-error observations, epistemic filter threshold | Main & EC |
| 58 | $c_{\mathrm{eBIC}}, \rho_k, \delta_{\mathrm{post},k}$ | Main Sec. 4.2, EC A.2 | Extended BIC penalty constant, variance shrinkage weight $\in[0,1]$, post-pooling Total-SSE shift | Main & EC |
| 59 | $B_\psi, J_v^*, s_v^*, \kappa_{\mathrm{RE}}, \lambda_{\mathrm{Lasso}}$ | Main Sec. 4.2, EC B.3 | Dictionary envelope bound, true variance support, sparsity, RE constant, and auxiliary Lasso penalty | Distinct from $R_{\mathrm{TR}}$ |
| 60 | $w_{\mathrm{hyb},i}, \tilde{s}_{3,i}^2, \mu_{3,i}^{\mathrm{hyb}}, \sigma_{3,i}^{2,\mathrm{hyb}}, v_{\mu,3,i}^{\mathrm{hyb}}$ | Main Sec. 4.3 | Stage-3 empirical safeguard blend weight, moderated variance, and conservative hybrid moments | Main & EC |
| 61 | $K, k_i, G_{\mathrm{bin}}, p_{\mathrm{veto}}, k^\star(n), D_{\mathrm{KL}}$ | Main Sec. 4.3, EC A.4 | Constraint exceedance count, binomial veto indicator, threshold ($0.30$), max clean count, binary KL divergence | Main & EC |
| 62 | $R_{\mathrm{TR}}, r_{\mathrm{TR},b}, \alpha_{\mathrm{cEHVI}}, \alpha_{\mathrm{rep}}$ | Main Sec. 4.4, EC A.3 | Number of trust regions ($4$), region radii, constrained EHVI score, and replication acquisition score | Main & EC |
| 63 | $e_{-i,k}, v_{-i,k}^{\mathrm{LOO}}, V_k, \delta_{k,i}$ | Main Sec. 4.4, EC B.3 | Full-UK LOO residual, LOO observation variance, latent posterior covariance $D_k-D_k Q_k D_k$, rank-1 noise change | Main & EC |
| 64 | $\mathcal{A}_{t_3}, \mathcal{V}_{\mathrm{veto}}, q_{\max}, \gamma_{\mathrm{term}}, \varepsilon_{\mathrm{tie}}$ | Main Sec. 4.4, EC A.4 | Stage-3 active finalists, vetoed set, finalist cap ($12$), admission threshold ($0.72$), tie tolerance ($10^{-8}$) | Main & EC |
| 65 | $\mathcal{U}_{\mathrm{vis}}, \mathcal{I}, \mathcal{I}_{\mathrm{vis}}, \mathcal{C}_{\mathrm{adm}}, a_{\mathrm{buf}}, \delta_{\mathrm{sel}}, \epsilon_c, \epsilon_k$ | Main Sec. 4.4, EC B.4 | Visited designs, safe interior, visited interior, admitted set, margin buffer, selection gap, uniform error bounds | Main & EC |
| 66 | $\Upsilon_{\mathrm{day}}, W_{90}, P_{\mathrm{grid},h}$ | Main Sec. 5.2, EC C.1 | ED daily demand-surge multiplier, daily 90th-percentile patient wait, and hourly microgrid feeder import | Operational models only |

## 2. Automated Displayed-Equation Block Catalog
| # | Source File | Label | Expression Preview |
|---:|---|---|---|
| 1 | `main_sec1_to_4.tex` | `eq:problem` | `\begin{equation} \begin{aligned} \min_{x\in\Xcal}\quad&\big(\mu_1(x),\,\mu_2(x)\big)\\ \text{subject to}\quad&\Prob\big(Y_3(x,\xi)...` |
| 2 | `main_sec1_to_4.tex` | `eq:loc_scale` | `\begin{equation} \begin{aligned} Y_k(x,\xi)&=\mu_k(x)+\sigma_k(x)\,\varepsilon_k(x,\xi),\\ \E[\varepsilon_k(x,\xi)]&=0,\\ \mathrm{...` |
| 3 | `main_sec1_to_4.tex` | `eq:chance_margin` | `\begin{equation} c(x)\;\coloneqq\;\mu_3(x)+q(x)\,\sigma_3(x)-\tau\;\le\;0. \label{eq:chance_margin} \end{equation}` |
| 4 | `main_sec1_to_4.tex` | `eq:uk_model` | `\begin{equation} \begin{aligned} \bar{Y}_k&=H_k\beta_k+f_k+e_k,\\ \beta_k&\sim\mathcal{N}(0,\Lambda_k^{-1}),\\ f_k&\sim\mathcal{N}...` |
| 5 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} K_k&=K_{f,k}+D_k,\\ M_k&=H_k^\top K_k^{-1}H_k+\Lambda_k. \end{align*}` |
| 6 | `main_sec1_to_4.tex` | `eq:uk_precision` | `\begin{equation} Q_k \;=\; K_k^{-1}-K_k^{-1}H_k M_k^{-1}H_k^\top K_k^{-1}. \label{eq:uk_precision} \end{equation}` |
| 7 | `main_sec1_to_4.tex` | `eq:uk_mean, eq:uk_var` | `\begin{align} \hat\beta_k &= M_k^{-1}H_k^\top K_k^{-1}\bar{Y}_k, \nonumber\\ \hat\mu_k(x) &= h_k(x)^\top\hat\beta_k + k_{f,k}(x)^\...` |
| 8 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \eta_g(x)&=\hat\eta_3(x)+\sqrt{2\hat v_{\eta,3}(x)}\,\zeta_g^{\mathrm{GH}},\\ \sigma_g(x)&=\exp\{\eta_g(x)/2\}. \en...` |
| 9 | `main_sec1_to_4.tex` | `eq:gh_pfeas` | `\begin{equation} \widehat{P}_{\mathrm{feas}}(x) \;=\; \sum_{g=1}^{7} W_g^{\mathrm{GH}}\, \Phi\!\left(\frac{\tau-\hat\mu_3(x)-\hat ...` |
| 10 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} S^2&=\mathrm{SSE}/\nu,\\ c_r&=\psi(\nu/2)-\log(\nu/2),\\ u&=\log S^2-c_r-\log\sigma^2(x). \end{align*}` |
| 11 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \E[u]&=0,\\ \mathrm{Var}(u)&=\psi_1(\nu/2),\\ \log\E[e^{tu}]&\le\tfrac12t^2\psi_1(\nu/4),\qquad \|t\|\le\nu/4. \end{a...` |
| 12 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \phi(2)&=\pi^2\approx9.870,\\ \phi(3)&=\pi^2/2\approx4.935,\\ \phi(4)&=2\pi^2-16\approx3.739,\\ \lim_{r\to\infty}\p...` |
| 13 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \delta_{\mathrm{nc}}=\frac{(\mu(x)-\hat\mu(x))^2}{\sigma^2(x)}. \end{equation*}` |
| 14 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \E[\log e^2-c_{\mathrm{res}}\mid\hat\mu]-\log\sigma^2(x) &=b(\delta_{\mathrm{nc}})>0\quad(\delta_{\mathrm{nc}}>0),\...` |
| 15 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \tilde\eta_k(x)=(1-\rho_k)\log\hat\sigma_{\mathrm{pool},k}^2 +\rho_k\hat\eta_{\mathrm{het},k}(x). \end{equation*...` |
| 16 | `main_sec1_to_4.tex` | `eq:post_sse` | `\begin{equation} \delta_{\mathrm{post},k}=\log\!\left(\frac{\sum_{i\in\mathcal{R}}\mathrm{SSE}_{k,i}}{\sum_{i\in\mathcal{R}}\nu_i\...` |
| 17 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \hat\eta_k(x)=\tilde\eta_k(x)+\delta_{\mathrm{post},k}. \end{equation*}` |
| 18 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \sum_{i\in\mathcal{R}}\nu_i\hat\sigma_{\mathrm{final}}^2(x_i)&=\sum_{i\in\mathcal{R}}\mathrm{SSE}_i,\\ \E\!\left[\s...` |
| 19 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \E[\hat s_{\mathrm{proj}}\mid\mathcal{D}_{\mathcal S}]=0. \end{equation*}` |
| 20 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \sup_{x\in\Xcal}\big\|\varphi_v(x)^\top(\hat\theta^{\mathrm{Lasso}}-\theta)\big\| \le \frac{12B_\psi\lambda_{\math...` |
| 21 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} w_{\mathrm{hyb},i}&=n_i/(n_i+4),\\ \tilde s_{3,i}^2&=\frac{\mathrm{SSE}_{3,i}+4\hat\sigma_{3,\mathrm{surr}}^2(x_i)}...` |
| 22 | `main_sec1_to_4.tex` | `eq:hyb_mu, eq:hyb_sig, eq:hyb_var` | `\begin{align} \mu_{3,i}^{\mathrm{hyb}}&=\max\!\big(\hat\mu_3(x_i),\,(1-w_{\mathrm{hyb},i})\hat\mu_3(x_i)+w_{\mathrm{hyb},i}\bar{Y}...` |
| 23 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\[ \|\hat c(x)-c(x)\|\le\|\hat\mu_3(x)-\mu_3(x)\|+\|\hat q\|\sigma_3(x)\!\left(e^{\|\hat\eta_3(x)-\eta_3(x)\|/2}-1\right)+\sigma_3(x)\|\hat...` |
| 24 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \mathrm{Var}((1-w)A+wB)\le(1-w)\mathrm{Var}(A)+w\mathrm{Var}(B). \end{equation*}` |
| 25 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \Prob(\mathrm{Bin}(n,\alpha)\ge K)\ge p_{\mathrm{veto}}. \end{equation*}` |
| 26 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \Prob(K\le k^\star(n))\le \exp\{-nD_{\mathrm{KL}}(k^\star(n)/n\\|p_1)\}, \end{equation*}` |
| 27 | `main_sec1_to_4.tex` | `eq:explore_score` | `\begin{equation} \alpha_{\mathrm{cEHVI}}(x)=\mathrm{EHVI}(x;\mathcal P_t)\widehat P_{\mathrm{feas}}(x). \label{eq:explore_score} \...` |
| 28 | `main_sec1_to_4.tex` | `eq:replicate_score` | `\begin{equation} \alpha_{\mathrm{rep}}(x_i) =d_{\mathrm{pool}}\max\{H_i,\mathrm{EHVI}(x_i;\mathcal P_t)\}\,h(P_i)\,I_i, \label{eq:...` |
| 29 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} e_{-i,k}&=(Q_k\bar Y_k)_i/(Q_k)_{ii},\\ v_{-i,k}^{\mathrm{LOO}}&=1/(Q_k)_{ii},\\ V_k&=D_k-D_kQ_kD_k. \end{align*}` |
| 30 | `main_sec1_to_4.tex` | `eq:uk_rank1` | `\begin{equation} (V_k)_{ii}-(V_k^{\mathrm{new}})_{ii}=\frac{-\delta_{k,i}\big(1-d_{k,i}(Q_k)_{ii}\big)^2}{1+\delta_{k,i}(Q_k)_{ii}...` |
| 31 | `main_sec1_to_4.tex` | `eq:hv_decomp` | `\begin{equation} \begin{aligned} \HV(\Fcal^*)-\HV(\widehat{\mathcal{P}}) &\le\underbrace{\big[\HV(\Fcal^*)-\HV(\mathcal{I})\big]}_...` |
| 32 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} N_1&=\min\!\big(\max(24,\mathrm{round}(\pi_1 N)),\, N_{1,\max}\big),\\ N_3&=\mathrm{round}(\pi_3 N),\\ N_2&=N-N_1-N...` |
| 33 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} w_{k,i}&=\log\!\left(\frac{\mathrm{SSE}_{k,i}+\nu_0 s_{0,k}^2}{\tilde\nu_i}\right)-\psi(\tilde\nu_i/2)+\log(\tilde\...` |
| 34 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} m_{\mathrm{cal},k} &=\frac{\mathrm{median}_{i\in\mathcal R} \left(e_{-i,k}^2/v_{-i,k}^{\mathrm{LOO}}\right)}{0.4549...` |
| 35 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} \kappa_{\mathrm{epi}} &=\begin{cases} 0.90,&\kappa_{\mathrm{cal},k}>0.65,\\ 0.50,&\text{otherwise}, \end{cases}\\ \...` |
| 36 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{equation*} \tilde\eta_k(x)=\operatorname{clip}((1-\rho_k)\log\hat\sigma_{\mathrm{pool},k}^2 +\rho_k\hat\eta_{\mathrm{het},k...` |
| 37 | `ec_appendix_a_algorithms.tex` | `ec:eq:post_sse` | `\begin{equation} \delta_{\mathrm{post},k}=\log \frac{\sum_{i\in\mathcal R}\mathrm{SSE}_{k,i}} {\sum_{i\in\mathcal R}\nu_i\exp\{\ti...` |
| 38 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{equation*} \hat\eta_k(x)=\operatorname{clip}(\tilde\eta_k(x)+\delta_{\mathrm{post},k},-11.5,4.0). \end{equation*}` |
| 39 | `ec_appendix_a_algorithms.tex` | `ec:eq:eta_working_var` | `\begin{equation} \hat v_{\eta,k}(x)=\operatorname{clip}\!\left( (1-\rho_k)^2(\Sigma_{\theta,k})_{00} +\rho_k^2 h_v(x)^\top\Sigma_{...` |
| 40 | `ec_appendix_a_algorithms.tex` | `ec:eq:gh_working` | `\begin{align} \eta_g(x)&=\hat\eta_3(x)+\sqrt{2\max\{\hat v_{\eta,3}(x),10^{-10}\}}\,\zeta_g^{\mathrm{GH}},\nonumber\\ \sigma_g(x)&...` |
| 41 | `ec_appendix_a_algorithms.tex` | `ec:eq:rep_candidates` | `\begin{equation} \mathcal C_{\mathrm{rep}} =\left\{i:\begin{array}{l} 0.16\le P_i\le0.90,\quad n_i<8,\\ n_i<4\ \text{or}\ k_i/n_i\...` |
| 42 | `ec_appendix_a_algorithms.tex` | `ec:eq:rep_score` | `\begin{align} J_i&=\max\{H_i,\mathrm{EHVI}(x_i;\mathcal P_t)\},\nonumber\\ a_i&=\operatorname{clip}\!\left( \frac{\Delta v_{\mu,i}...` |
| 43 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{equation*} \mathcal E_i=\begin{cases} \mathbb I(k_i=0),&n_i=1,\\ \mathbb I(p_{\mathrm{bin}}(k_i;n_i,\alpha)\ge0.30) \mathbb...` |
| 44 | `ec_appendix_a_algorithms.tex` | `ec:eq:empty_return` | `\begin{equation} i^*=\begin{cases} \arg\max_{i\in\mathcal E}\{\ell_i+0.02\min(n_i,8)\},&\mathcal E\ne\varnothing,\\ \arg\min_i\{k_...` |
| 45 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} w_{\mathrm{hyb},i}&=\mathbb I(n_i\ge3)\frac{n_i}{n_i+4},\\ \tilde s_{3,i}^2&=\begin{cases} \displaystyle\frac{\math...` |
| 46 | `ec_appendix_a_algorithms.tex` | `ec:eq:hybrid_assessment` | `\begin{align} \mu_{3,i}^{\mathrm{hyb}}&=\max\{\hat\mu_3(x_i), (1-w_{\mathrm{hyb},i})\hat\mu_3(x_i)+w_{\mathrm{hyb},i}\bar Y_{3,i}\...` |
| 47 | `ec_appendix_a_algorithms.tex` | `ec:eq:hybrid_objectives` | `\begin{align} w_{\mathrm{obj},i}&=\mathbb I(n_i\ge4)\frac{n_i}{n_i+6},\nonumber\\ \widetilde\mu_{k,i}&=(1-w_{\mathrm{obj},i})\hat\...` |
| 48 | `ec_appendix_a_algorithms.tex` | `ec:eq:confirmation_se` | `\begin{align} \hat c_i&=\hat\mu_3(x_i)+\hat q_{1-\alpha}\exp\{\hat\eta_3(x_i)/2\}-\tau,\nonumber\\ s_{c,i}&=\left[\max\{\hat v_{\m...` |
| 49 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} b_{\mathrm{rep}}(n_i)&=\begin{cases} 2.2,&n_i=1,\\ 1.35,&2\le n_i<4,\\ 1,&n_i\ge4, \end{cases}\\ d_{\mathrm{cert},i...` |
| 50 | `ec_appendix_a_algorithms.tex` | `ec:eq:confirmation_priority` | `\begin{equation} \alpha_{\mathrm{conf}}(x_i)=\frac{s_{c,i}}{\|\hat c_i\|+0.025} \frac{b_{\mathrm{rep}}(n_i)d_{\mathrm{cert},i}}{\sqr...` |
| 51 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} S^2&=\mathrm{SSE}/\nu,\\ c_r&=\psi(\nu/2)-\log(\nu/2),\\ w&=\log S^2-c_r. \end{align*}` |
| 52 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \E[u]&=0,\\ \mathrm{Var}(u)&=\psi_1(\nu/2). \end{align*}` |
| 53 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \log\E\!\big[e^{t u}\big]\le\frac{t^2}{2}\psi_1(\nu/4)\qquad \text{for all } \|t\|\le\nu/4. \]` |
| 54 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \phi(2)&=\pi^2\approx9.870,\\ \phi(3)&=\pi^2/2\approx4.935,\\ \phi(4)&=2\pi^2-16\approx3.739,\\ \lim_{r\to\infty}\p...` |
| 55 | `ec_appendix_b_proofs.tex` | `ec:eq:integer_rep_variance` | `\begin{equation} \operatorname{Var}\!\left(\frac1{m_r}\sum_{i=1}^{m_r}w_i\right) =\frac{\psi_1((r-1)/2)}{m_r} =\frac{\phi(r)}{r\lf...` |
| 56 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} (2z+1)\psi_1(z)=2+\int_0^\infty e^{-zv}\{2g_0'(v)+g_0(v)\}\,dv. \end{equation*}` |
| 57 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \frac{\operatorname{Var}_{r=3}}{\operatorname{Var}_{r=2}} =\frac{\lfloor B_{\mathrm{pe}}/2\rfloor} {3\lfloor B_{...` |
| 58 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} e^2/\sigma^2(x)\mid\hat\mu\sim\chi^2_1(\delta_{\mathrm{nc}}). \end{equation*}` |
| 59 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \E[\log e^2-c_{\mathrm{res}}\mid\hat\mu]-\log\sigma^2(x)&=b(\delta_{\mathrm{nc}}),\\ b(\delta_{\mathrm{nc}})&=\sum_...` |
| 60 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \tilde\eta(x)&=(1-\rho)\log\hat\sigma_{\mathrm{pool}}^2+\rho\hat\eta_{\mathrm{het}}(x),\\ \delta_{\mathrm{post}}&=\...` |
| 61 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \sum_{i\in\mathcal R}\nu_i\hat\sigma_{\mathrm{final}}^2(x_i)&=\sum_{i\in\mathcal R}\mathrm{SSE}_i,\\ \E\!\left[\sum...` |
| 62 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \E[\hat s_{\mathrm{proj}}\mid\mathcal D_{\mathcal S}]=0. \end{equation*}` |
| 63 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \sum_i\nu_iM_{\mathrm{pool}}^{1-\rho}v_i^\rho \le\left(\sum_i\nu_iM_{\mathrm{pool}}\right)^{1-\rho} \left(\sum_i...` |
| 64 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \E[\hat s_{\mathrm{proj}}\mid\mathcal D_{\mathcal S}] =\frac{\log\sigma_0^2\sum_i\omega_i(\hat z_i-\bar z_\omega...` |
| 65 | `ec_appendix_b_proofs.tex` | `ec:eq:uk_precision` | `\begin{align} d_i&=\max\{\hat\sigma^2(x_i)/n_i,d_{\min}\}+\epsilon_{\mathrm{nug}},\nonumber\\ K&=K_f+D,\nonumber\\ M&=H^\top K^{-1...` |
| 66 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} e_{-i}&=(Q\bar Y)_i/Q_{ii},\\ v_{-i}^{\mathrm{LOO}}&=1/Q_{ii},\\ V&=D-DQD. \end{align*}` |
| 67 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} d_i'&=\max\{\hat\sigma^2(x_i)/(n_i+1),d_{\min}\}+\epsilon_{\mathrm{nug}},\\ \delta_i&=d_i'-d_i\le0. \end{align*}` |
| 68 | `ec_appendix_b_proofs.tex` | `ec:eq:uk_rank1` | `\begin{equation} V_{ii}-V'_{ii}=\frac{-\delta_i(1-d_iQ_{ii})^2}{1+\delta_iQ_{ii}}\ge0. \label{ec:eq:uk_rank1} \end{equation}` |
| 69 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \bar Y&\sim\mathcal N(0,C),\\ C&=K+H\Lambda^{-1}H^\top. \end{align*}` |
| 70 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} V=B_f-B_fQB_f=D-DQD. \end{equation*}` |
| 71 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} Q'_{ii}=\frac{Q_{ii}}{1+\delta_iQ_{ii}}. \end{equation*}` |
| 72 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \mathrm{Var}((1-w)A+wB)\le(1-w)\mathrm{Var}(A)+w\mathrm{Var}(B). \end{equation*}` |
| 73 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \mathrm{Var}(A)=\mathrm{Var}(B)=\mathrm{Cov}(A,B). \end{equation*}` |
| 74 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \mu_{3,i}^{\mathrm{hyb}}&\ge\hat\mu_3(x_i),\\ \sigma_{3,i}^{2,\mathrm{hyb}}&\ge\hat\sigma_{3,\mathrm{surr}}^2(x_i)....` |
| 75 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \begin{aligned} &(1-w)\mathrm{Var}(A)+w\mathrm{Var}(B)-\mathrm{Var}((1-w)A+wB)\\ &\qquad=w(1-w)\mathrm{Var}(A-B)...` |
| 76 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} 2\mathrm{Cov}(A,B)\le2\sqrt{\mathrm{Var}(A)\mathrm{Var}(B)} \le\mathrm{Var}(A)+\mathrm{Var}(B). \end{equation*}` |
| 77 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \\|H_v\Delta\\|_2^2/m\ge\kappa_{\mathrm{RE}}^2\\|\Delta\\|_2^2 \end{equation*}` |
| 78 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} t_\delta&=\log(2p_v/\delta),\\ \lambda_{\mathrm{Lasso}} &=2B_\psi\left(\kappa_{\mathrm{sub},\nu}\sqrt{2t_\delta/m} ...` |
| 79 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \hat\theta^{\mathrm{Lasso}}\in\arg\min_{g\in\R^{p_v}} \left\{\frac1{2m}\\|w-H_vg\\|_2^2+\lambda_{\mathrm{Lasso}}\\|...` |
| 80 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \\|\hat\theta^{\mathrm{Lasso}}-\theta\\|_2 &\le3\lambda_{\mathrm{Lasso}}\sqrt{s_v^*}/\kappa_{\mathrm{RE}}^2,\\ \\|\hat...` |
| 81 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \Prob(\\|H_v^\top u/m\\|_\infty>\lambda_{\mathrm{Lasso}}/2)\le\delta. \end{equation*}` |
| 82 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \kappa_{\mathrm{RE}}^2\\|\Delta\\|_2^2 \le3\lambda_{\mathrm{Lasso}}\sqrt{s_v^*}\\|\Delta\\|_2. \end{equation*}` |
| 83 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \hat c(x)&=\hat\mu_3(x)+\hat q\exp\{\hat\eta_3(x)/2\}-\tau,\\ c(x)&=\mu_3(x)+q(x)\sigma_3(x)-\tau. \end{align*}` |
| 84 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \begin{aligned} \|\hat c(x)-c(x)\| &\le\|\hat\mu_3(x)-\mu_3(x)\|\\ &\quad+\|\hat q\|\sigma_3(x)\left(e^{\|\hat\eta_3(x)...` |
| 85 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} G_{\mathrm{bin}}(K;n)&=\mathbb I\{\Prob(\mathrm{Bin}(n,\alpha)\ge K)\ge p_{\mathrm{veto}}\},\\ k^\star(n)&=\max\{k\...` |
| 86 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \Prob(G_{\mathrm{bin}}(K;n)=1)\ge1-p_{\mathrm{veto}}. \end{equation*}` |
| 87 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \Prob(G_{\mathrm{bin}}(K;n)=1) \le\exp\{-nD_{\mathrm{KL}}(k^\star(n)/n\\|p_1)\}. \end{equation*}` |
| 88 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \hat q\hat\sigma_3-q\sigma_3 =\hat q(\hat\sigma_3-\sigma_3)+(\hat q-q)\sigma_3. \end{equation*}` |
| 89 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \Prob(K\le k^\star(n)) &\le\Prob(\mathrm{Bin}(n,p_1)\le k^\star(n))\\ &\le\exp\{-nD_{\mathrm{KL}}(k^\star(n)/n\\|p_1...` |
| 90 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} a_\delta=\sqrt{\log(2/\delta)/(2n)} \end{equation*}` |
| 91 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \|\tilde q-q\| \le(1-w)\|q_0-q\|+w(\Delta_z+a_\delta/f_{\min}) \end{equation*}` |
| 92 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} \begin{aligned} \HV(\Fcal^*)-\HV(\widehat{\mathcal P}) &\le\underbrace{[\HV(\Fcal^*)-\HV(\mathcal I)]}_{\text{bo...` |
| 93 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{equation*} L_{\mathrm{HV}}=(R_2-L_2)\epsilon_1+(R_1-L_1)\epsilon_2. \end{equation*}` |
| 94 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \HV(\mathcal I_{\mathrm{vis}}) &\le\widehat{\HV}(\mathcal I_{\mathrm{vis}})+L_{\mathrm{HV}}\\ &\le\widehat{\HV}(\ma...` |
| 95 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{equation} \log\Upsilon_{\mathrm{day}}\sim\mathcal N(-0.16^2/2,0.16^2). \end{equation}` |
| 96 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{equation} \Prob\{W_{90}(x,\xi)\le0.75\text{ hr}\}\ge0.95. \end{equation}` |
| 97 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{equation} \Prob\{\max_h P_{\mathrm{grid},h}(x,\xi)\le3.65\text{ MW}\}\ge0.95. \end{equation}` |
| 98 | `ec_appendix_c_tables.tex` | `(unnumbered display)` | `\begin{equation} M_r=\max_{x\in\widehat{\mathcal P}_r}\hat p_r(x). \end{equation}` |

## 3. Automated Reading-Order First-Use Acronym Scan
| # | Acronym | Canonical Expansion | Reading-Order Scan Status |
|---:|---|---|---|
| 1 | **LSE** | Log-Sum-Exp | Main: unused; EC: expanded in EC |
| 2 | **ARD** | Automatic Relevance Determination | Main: unused; EC: expanded in EC |
| 3 | **BESS** | Battery Energy Storage System | Main: expanded at/before 1st use; EC: expanded in EC |
| 4 | **BO** | Bayesian Optimization | Main: expanded at/before 1st use; EC: unused |
| 5 | **CAISO** | California Independent System Operator | Main: expanded at/before 1st use; EC: expanded in EC |
| 6 | **CDF** | Cumulative Distribution Function | Main: expanded at/before 1st use; EC: expanded in EC |
| 7 | **CRN** | Common Random Numbers | Main: expanded at/before 1st use; EC: unused |
| 8 | **CV** | Coefficient of Variation | Main: expanded at/before 1st use; EC: expanded in EC |
| 9 | **CVR** | Constraint Violation Rate | Main: expanded at/before 1st use; EC: expanded in EC |
| 10 | **DCT** | Discrete Cosine Transform (DCT-II) | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 11 | **DES** | Discrete-Event Simulation | Main: expanded at/before 1st use; EC: expanded in EC |
| 12 | **DKW** | Dvoretzky--Kiefer--Wolfowitz | Main: unused; EC: expanded in EC |
| 13 | **DOvS** | Discrete Optimization via Simulation | Main: expanded at/before 1st use; EC: unused |
| 14 | **EB** | Empirical Bayes | Main: expanded at/before 1st use; EC: expanded in EC |
| 15 | **EC** | Electronic Companion | Main: expanded at/before 1st use; EC: unused |
| 16 | **EHVI** | Expected Hypervolume Improvement | Main: expanded at/before 1st use; EC: expanded in EC |
| 17 | **EI** | Expected Improvement | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 18 | **EV** | Electric Vehicle | Main: expanded at/before 1st use; EC: expanded in EC |
| 19 | **GLS** | Generalized Least Squares | Main: expanded at/before 1st use; EC: expanded in EC |
| 20 | **GMRF** | Gaussian Markov Random Field | Main: expanded at/before 1st use; EC: unused |
| 21 | **GP** | Gaussian Process | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 22 | **HV** | Hypervolume | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 23 | **IGD** | Inverted Generational Distance | Main: unused; EC: expanded in EC |
| 24 | **IMSPE** | Integrated Mean-Squared Prediction Error | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 25 | **KG** | Knowledge Gradient | Main: expanded at/before 1st use; EC: expanded in EC |
| 26 | **KL** | Kullback--Leibler | Main: expanded at/before 1st use; EC: expanded in EC |
| 27 | **LHD** | Latin Hypercube Design | Main: expanded at/before 1st use; EC: expanded in EC |
| 28 | **LOO** | Leave-One-Design-Out | Main: expanded at/before 1st use; EC: expanded in EC |
| 29 | **MCMC** | Markov Chain Monte Carlo | Main: unused; EC: expanded in EC |
| 30 | **MEI** | Modified Expected Improvement | Main: expanded at/before 1st use; EC: expanded in EC |
| 31 | **MLE** | Maximum Likelihood Estimation | Main: expanded at/before 1st use; EC: expanded in EC |
| 32 | **MOBO** | Multi-Objective Bayesian Optimization | Main: expanded at/before 1st use; EC: unused |
| 33 | **MOCBA** | Multi-Objective Optimal Computing Budget Allocation | Main: expanded at/before 1st use; EC: expanded in EC |
| 34 | **MSE** | Mean Squared Error | Main: expanded at/before 1st use; EC: expanded in EC |
| 35 | **NUTS** | No-U-Turn Sampler | Main: unused; EC: expanded in EC |
| 36 | **OCBA** | Optimal Computing Budget Allocation | Main: expanded at/before 1st use; EC: unused |
| 37 | **OOS** | Out-of-Sample | Main: expanded at/before 1st use; EC: expanded in EC |
| 38 | **PV** | Photovoltaic | Main: expanded at/before 1st use; EC: expanded in EC |
| 39 | **QMC** | Quasi-Monte Carlo | Main: unused; EC: expanded in EC |
| 40 | **RBF** | Radial Basis Function | Main: unused; EC: expanded in EC |
| 41 | **RMSE** | Root Mean Squared Error | Main: expanded at/before 1st use; EC: expanded in EC |
| 42 | **SD** | Standard Deviation | Main: expanded at/before 1st use; EC: expanded in EC |
| 43 | **SE** | Standard Error | Main: expanded at/before 1st use; EC: expanded in EC |
| 44 | **SK** | Stochastic Kriging | Main: expanded at/before 1st use; EC: expanded in EC |
| 45 | **SO** | Simulation Optimization | Main: expanded at/before 1st use; EC: unused |
| 46 | **SSE** | Sum of Squared Errors (Within-Design Sum of Squared Deviations) | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 47 | **TR** | Trust Region | Main: unused; EC: expanded in EC |
| 48 | **UK** | Universal Kriging | Main: expanded at/before 1st use; EC: expanded in EC |
| 49 | **VEPM** | Variance Estimation Parametric Model | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 50 | **eBIC** | Extended Bayesian Information Criterion | Main: expanded at/before 1st use; EC: expanded in EC |
