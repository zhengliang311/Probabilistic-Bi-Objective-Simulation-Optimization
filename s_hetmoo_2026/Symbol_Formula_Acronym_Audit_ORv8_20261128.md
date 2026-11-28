# Curated Symbol Registry, Displayed-Equation Catalog, and First-Use Acronym Scan (`OR-v8`)

> **Methodological Scope Notice:** Section 1 below is an author-curated registry of notation groups across the Main Manuscript and Electronic Companion (reviewed manually rather than parsed by a general semantic analyzer). Section 2 is an automated extraction of displayed/numbered LaTeX math environments (`equation`, `align`, `\[...\]`). Section 3 is an automated reading-order scan checking that every registered acronym appearing in Main or EC is expanded at or before its first standalone occurrence.

## Summary Counts
- **Author-Curated Notation Groups Listed:** `55` (single-meaning conventions verified manually during `OR-v7`/`OR-v8` editing; Figs 4(a) and 5(a) axis labels unified to `$\mu_1(x), \mu_2(x)$`).
- **Extracted Displayed/Numbered LaTeX Math Blocks:** `28` total (`16` in Main Sections 3--4, **0 in Introduction**; `12` in Electronic Companion).
- **Registered Acronyms Scanned in Reading Order:** `49` (`0` automated first-use expansion failures).

## 1. Author-Curated Symbol & Notation-Group Registry
| # | Notation Group | First-Use Location | Intended Mathematical / Physical Role | Scope Note |
|---:|---|---|---|---|
| 1 | $\mathcal{X}$ | Main Sec. 3.1 | Finite $d$-dimensional integer decision lattice $\prod_{j=1}^d \{x_{L,j},\dots,x_{U,j}\}$ | Main & EC |
| 2 | $d$ | Main Sec. 3.1 | Dimension of the discrete decision vector $x \in \mathcal{X}$ | Main & EC |
| 3 | $x, x_i, x^*$ | Main Sec. 3.1 | Decision vector; $i$-th unique visited design; true Pareto-optimal design | Main & EC |
| 4 | $x_{L,j}, x_{U,j}$ | Main Sec. 3.1 | Lower and upper integer bounds of decision coordinate $j \in \{1,\dots,d\}$ | Main & EC |
| 5 | $\xi$ | Main Sec. 3.1 | Independent simulation random stream driving a single replication | Reserved strictly for RNG stream |
| 6 | $Y_k(x,\xi)$ | Main Sec. 3.1 | Simulated response on channel $k\in\{1,2,3\}$ ($k=1,2$ objectives; $k=3$ constraint) | Main & EC |
| 7 | $\mu_k(x), \hat{\mu}_k(x)$ | Main Sec. 3.1--3.2 | True expected response and UK posterior mean on channel $k$ (also Fig. 4--5 axes) | Main, EC & Figs |
| 8 | $\sigma_k^2(x), \hat{\sigma}_k^2(x)$ | Main Sec. 3.1--3.2 | True and estimated intrinsic simulation variance on channel $k$ | Main & EC |
| 9 | $\eta_k(x), \hat{\eta}_k(x)$ | Main Sec. 3.1--3.2 | True and predicted log-variance surface $\log\sigma_k^2(x)$ on stochastic channel $k$ | Main & EC |
| 10 | $\varepsilon_k(x,\xi)$ | Main Sec. 3.1 | Zero-mean unit-variance standardized simulation innovation on channel $k$ | Main & EC |
| 11 | $\tau, \tau_W$ | Main Sec. 3.1 | Chance-constraint threshold on $Y_3$ (and raw physical threshold before strictly increasing map $g$) | Reserved strictly for threshold |
| 12 | $\alpha$ | Main Sec. 3.1 | Allowable physical constraint violation probability ($\alpha=0.05$) | Main & EC |
| 13 | $N, N_1, N_2, N_3$ | Main Sec. 3.1, 4 | Total optimization budget and Stage-1/2/3 evaluation allocations ($N_1+N_2+N_3=N$) | Main & EC |
| 14 | $p(x), \hat{p}_{\mathrm{OOS}}(x)$ | Main Sec. 3.1, 5.2 | True physical violation probability $\mathbb{P}(Y_3>\tau)$ and 1,000-scenario OOS estimate | Main & EC |
| 15 | $\mathcal{F}^*$ | Main Sec. 3.1 | True chance-feasible design set $\{x\in\mathcal{X}: p(x)\le\alpha\}$ | Main & EC |
| 16 | $\mathcal{P}^*, \widehat{\mathcal{P}}$ | Main Sec. 3.1 | True chance-feasible Pareto front and algorithm-returned Pareto recommendation set | Main & EC |
| 17 | $q(x), \hat{q}_{1-\alpha}, z_{1-\alpha}$ | Main Sec. 3.1 | True standardized $(1-\alpha)$-quantile, empirically calibrated working quantile, and Gaussian quantile $\Phi^{-1}(1-\alpha)$ | Main & EC |
| 18 | $c(x), \hat{c}(x)$ | Main Sec. 3.1, 4.3 | True and estimated upper-tail chance margin $\mu_3(x)+q(x)\sigma_3(x)-\tau$ | Main & EC |
| 19 | $\Phi(\cdot)$ | Main Sec. 3.1 | Standard normal cumulative distribution function | Main & EC |
| 20 | $\vartheta_{\mathrm{dom}}$ | Main Sec. 3.2 | Public domain structural geometry type $\in\{\text{box},\text{profile},\text{graph}\}$ | Distinct from $\tau$ |
| 21 | $P_{j,1}, P_{j,2}, P_{j,3}$ | Main Sec. 3.2 | Discrete Gram--Schmidt orthonormal polynomials (degrees 1--3) on coordinate $j$ | Main & EC |
| 22 | $\varphi_v(x), \varphi_\mu(x)$ | Main Sec. 3.2 | Public zero-mean variance ($\mathbb{R}^{p_v}$) and mean ($\mathbb{R}^{p_\mu}$) dictionary feature vectors | Distinct from digamma $\psi$ |
| 23 | $A_G$ | Main Sec. 3.2 | Public facility graph adjacency matrix | Distinct from trend precision $M_k$ |
| 24 | $\mathcal{D}_t, m, n_i$ | Main Sec. 3.2 | Simulation archive at step $t$, count of unique visited designs, and replication count at $x_i$ | Main & EC |
| 25 | $\bar{Y}_{k,i}, \mathrm{SSE}_{k,i}$ | Main Sec. 3.2 | Within-design sample mean and sum of squared deviations at $x_i$ on channel $k$ | Main & EC |
| 26 | $H_k, h_k(x), \beta_k$ | Main Sec. 3.2 | Mean trend design matrix ($m\times p_k$), trend vector at $x$, and linear trend coefficient vector | Main & EC |
| 27 | $z_k(x), d_{\mathrm{sub}}$ | Main Sec. 3.2 | Compressed active-subspace projection and its dimension ($d_{\mathrm{sub}}\le 8$) | Main & EC |
| 28 | $K_{f,k}, k_{f,k}(x), \varsigma_k^2, \ell_k$ | Main Sec. 3.2 | Mat\'ern-5/2 residual GP covariance matrix/vector, signal variance, and lengthscale | Distinct from $\tau$ |
| 29 | $\Lambda_k, D_k, d_{k,i}, d_{\min}$ | Main Sec. 3.2 | Trend prior precision, diagonal working noise matrix, entries $\max(\hat{\sigma}_k^2/n_i, d_{\min})$, floor | Main & EC |
| 30 | $K_k, M_k, Q_k$ | Main Sec. 3.2 | Total covariance $K_{f,k}+D_k$, trend precision $H_k^\top K_k^{-1}H_k+\Lambda_k$, and full-UK precision matrix | Main & EC |
| 31 | $\hat{v}_{\mu,k}(x), \hat{v}_{\eta,k}(x)$ | Main Sec. 3.2--3.3 | Posterior epistemic variance of mean $\mu_k(x)$ and log-variance $\eta_k(x)$ | Main & EC |
| 32 | $W_g^{\mathrm{GH}}, \zeta_g^{\mathrm{GH}}$ | Main Sec. 3.3 | 7-point Gauss--Hermite quadrature weights and nodes ($g=1,\dots,7$) | Distinct from $\omega_{k,i}$ |
| 33 | $\widehat{P}_{\mathrm{feas}}(x), \widehat{P}_{\mathrm{hyb}}(x)$ | Main Sec. 3.3, EC A.4 | Quadrature working chance-feasibility probability (pure surrogate and Stage-3 hybrid) | Main & EC |
| 34 | $\mathcal{R}, \mathcal{S}$ | Main Sec. 4.1 | Disjoint index sets of replicated designs ($n_i\ge 2$) and singleton designs ($n_j=1$) | Main & EC |
| 35 | $m_0, m_{\mathrm{pe}}, m_{\mathrm{sc}}, r_0$ | Main Sec. 4.1 | Stage-1 total unique designs, replicated pure-error anchors, spatial scouts, and initial reps ($r_0=3$) | Main & EC |
| 36 | $\mathcal{L}_0, \ell_{\mathrm{lev},t}(x), \lambda_0$ | Main Sec. 4.1 | Stage-1 stratified LHD pool ($1{,}600$), ridge leverage score, and leverage ridge penalty ($0.25$) | Main & EC |
| 37 | $\psi(\cdot), \psi_1(\cdot), \Gamma(\cdot)$ | Main Sec. 4.1, EC B.1 | Digamma, trigamma, and Gamma special functions | Reserved strictly for special funcs |
| 38 | $\nu_i, \tilde{\nu}_i, \nu_0, c_r$ | Main Sec. 4.1--4.2 | Pure-error degrees of freedom $n_i-1$, EB-moderated df $\nu_i+\nu_0$, prior df ($0.08$), bias shift | Main & EC |
| 39 | $S_{k,i}^2, w_{k,i}, u_{k,i}$ | Main Sec. 4.1--4.2 | Within-design sample variance, bias-corrected log-variance target, and centered error $w_{k,i}-\eta_k(x_i)$ | Distinct from $\xi$ |
| 40 | $\kappa_{\mathrm{sub},\nu}^2, b_\nu$ | Main Sec. 4.1 | Sub-exponential variance proxy $2\psi_1(\nu/4)$ and scale $4/\nu$ of log-Gamma error $u$ | Distinct from $\tau$ and $\mathrm{SE}$ |
| 41 | $\phi(r)$ | Main Sec. 4.1 | Per-evaluation log-variance noise factor $r\psi_1((r-1)/2)$ | Main & EC |
| 42 | $\delta_{\mathrm{nc}}, c_{\mathrm{res}}, b(\delta_{\mathrm{nc}})$ | Main Sec. 4.2 | Noncentral-$\chi^2_1$ noncentrality parameter, residual bias shift, and strictly positive bias function | Distinct from $\theta_k$ |
| 43 | $\omega_{k,i}, n_{\mathrm{eff}}$ | Main Sec. 4.2 | Inverse-trigamma regression precision weights and Kish effective sample size | Main & EC |
| 44 | $s_{0,k}^2, s_{\mathrm{geom},k}^2, \mathcal{C}_k$ | Main Sec. 4.2, EC A.2 | Quiet empirical-Bayes prior variance, geometric anchor scale, and zero-variation tie set | Main & EC |
| 45 | $\theta_k, \hat{\theta}_k, \Sigma_{\theta,k}, \widehat{J}_{v,k}$ | Main Sec. 4.2, EC A.2 | Log-variance regression coefficients, Bayesian ridge posterior, and selected variance feature indices | Distinct from $\gamma_{\mathrm{term}}$ |
| 46 | $\hat{s}_{\mathrm{proj},k}, \kappa_{\mathrm{audit},k}, \kappa_{\mathrm{epi}}$ | Main Sec. 4.2, EC A.2 | One-df $\mathcal{S}\to\mathcal{R}$ projection slope, anchor calibration trust factor, epistemic filter threshold | Main & EC |
| 47 | $c_{\mathrm{eBIC}}, \rho_k, \delta_{\mathrm{post},k}$ | Main Sec. 4.2, EC A.2 | Extended BIC penalty constant, variance shrinkage weight $\in[0,1]$, post-pooling Total-SSE shift | Main & EC |
| 48 | $B_\psi, J_v^*, s_v^*, \kappa_{\mathrm{RE}}, \lambda_{\mathrm{Lasso}}$ | Main Sec. 4.2, EC B.3 | Dictionary envelope bound, true variance support, sparsity, RE constant, and auxiliary Lasso penalty | Distinct from $R_{\mathrm{TR}}$ |
| 49 | $w_{\mathrm{hyb},i}, \tilde{s}_{3,i}^2, \mu_{3,i}^{\mathrm{hyb}}, \sigma_{3,i}^{2,\mathrm{hyb}}, v_{\mu,3,i}^{\mathrm{hyb}}$ | Main Sec. 4.3 | Stage-3 empirical safeguard blend weight, moderated variance, and conservative hybrid moments | Main & EC |
| 50 | $K, k_i, G_{\mathrm{bin}}, p_{\mathrm{veto}}, k^\star(n), D_{\mathrm{KL}}$ | Main Sec. 4.3, EC A.4 | Constraint exceedance count, binomial veto indicator, threshold ($0.30$), max clean count, binary KL divergence | Main & EC |
| 51 | $R_{\mathrm{TR}}, r_{\mathrm{TR},b}, \alpha_{\mathrm{cEHVI}}, \alpha_{\mathrm{rep}}$ | Main Sec. 4.4, EC A.3 | Number of trust regions ($4$), region radii, constrained EHVI score, and replication acquisition score | Main & EC |
| 52 | $e_{-i,k}, v_{-i,k}^{\mathrm{LOO}}, V_k, \delta_{k,i}$ | Main Sec. 4.4, EC B.3 | Full-UK LOO residual, LOO observation variance, latent posterior covariance $D_k-D_k Q_k D_k$, rank-1 noise change | Main & EC |
| 53 | $\mathcal{A}_{t_3}, \mathcal{V}_{\mathrm{veto}}, q_{\max}, \gamma_{\mathrm{term}}, \varepsilon_{\mathrm{tie}}$ | Main Sec. 4.4, EC A.4 | Stage-3 active finalists, vetoed set, finalist cap ($12$), admission threshold ($0.72$), tie tolerance ($10^{-8}$) | Main & EC |
| 54 | $\mathcal{U}_{\mathrm{vis}}, \mathcal{I}, \mathcal{I}_{\mathrm{vis}}, \mathcal{C}_{\mathrm{adm}}, a_{\mathrm{buf}}, \delta_{\mathrm{sel}}, \epsilon_c, \epsilon_k$ | Main Sec. 4.4, EC B.4 | Visited designs, safe interior, visited interior, admitted set, margin buffer, selection gap, uniform error bounds | Main & EC |
| 55 | $\Upsilon_{\mathrm{day}}, W_{90}, P_{\mathrm{grid},h}$ | Main Sec. 5.2, EC C.1 | ED daily demand-surge multiplier, daily 90th-percentile patient wait, and hourly microgrid feeder import | Operational models only |

## 2. Automated Displayed-Equation Block Catalog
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
| 25 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ (1-w)v_{\mu,3,i}+w v_{\mathrm{emp},i}-\mathrm{Var}\big((1-w)\Delta_{\mu,i}+w\Delta_{\mathrm{emp},i}\big) = w(1-w)\big(v_{\mu,3,...` |
| 26 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \|\hat{c}(x)-c(x)\|\le\|\hat{\mu}_3(x)-\mu_3(x)\|+\|\hat{q}\|\sigma_3(x)\!\left(e^{\|\hat{\eta}_3(x)-\eta_3(x)\|/2}-1\right)+\sigma_3(x...` |
| 27 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \Prob\big(G_{\mathrm{bin}}(K;n)=1\big)=\Prob\big(\mathrm{Bin}(n,p(x))\le k^\star(n)\big)\le\exp\!\left(-n\,D_{\mathrm{KL}}\!\le...` |
| 28 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \HV(\Fcal^*)-\HV(\widehat{\mathcal{P}})\le\underbrace{[\HV(\Fcal^*)-\HV(\mathcal{I})]}_{\text{boundary buffer gap}}+\underbrace...` |

## 3. Automated Reading-Order First-Use Acronym Scan
| # | Acronym | Canonical Expansion | Reading-Order Scan Status |
|---:|---|---|---|
| 1 | **ARD** | Automatic Relevance Determination | Main: unused; EC: expanded in EC |
| 2 | **BESS** | Battery Energy Storage System | Main: expanded at/before 1st use; EC: expanded in EC |
| 3 | **BO** | Bayesian Optimization | Main: expanded at/before 1st use; EC: unused |
| 4 | **CAISO** | California Independent System Operator | Main: expanded at/before 1st use; EC: expanded in EC |
| 5 | **CDF** | Cumulative Distribution Function | Main: expanded at/before 1st use; EC: expanded in EC |
| 6 | **CRN** | Common Random Numbers | Main: expanded at/before 1st use; EC: unused |
| 7 | **CV** | Coefficient of Variation | Main: expanded at/before 1st use; EC: expanded in EC |
| 8 | **CVR** | Constraint Violation Rate | Main: expanded at/before 1st use; EC: expanded in EC |
| 9 | **DCT** | Discrete Cosine Transform (DCT-II) | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 10 | **DES** | Discrete-Event Simulation | Main: expanded at/before 1st use; EC: expanded in EC |
| 11 | **DKW** | Dvoretzky--Kiefer--Wolfowitz | Main: unused; EC: expanded in EC |
| 12 | **DOvS** | Discrete Optimization via Simulation | Main: expanded at/before 1st use; EC: unused |
| 13 | **EB** | Empirical Bayes | Main: expanded at/before 1st use; EC: expanded in EC |
| 14 | **EC** | Electronic Companion | Main: expanded at/before 1st use; EC: unused |
| 15 | **EHVI** | Expected Hypervolume Improvement | Main: expanded at/before 1st use; EC: expanded in EC |
| 16 | **EI** | Expected Improvement | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 17 | **EV** | Electric Vehicle | Main: expanded at/before 1st use; EC: expanded in EC |
| 18 | **GLS** | Generalized Least Squares | Main: expanded at/before 1st use; EC: expanded in EC |
| 19 | **GMRF** | Gaussian Markov Random Field | Main: expanded at/before 1st use; EC: unused |
| 20 | **GP** | Gaussian Process | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 21 | **HV** | Hypervolume | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 22 | **IGD** | Inverted Generational Distance | Main: expanded at/before 1st use; EC: expanded in EC |
| 23 | **IMSPE** | Integrated Mean-Squared Prediction Error | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 24 | **KG** | Knowledge Gradient | Main: expanded at/before 1st use; EC: expanded in EC |
| 25 | **KL** | Kullback--Leibler | Main: expanded at/before 1st use; EC: expanded in EC |
| 26 | **LHD** | Latin Hypercube Design | Main: expanded at/before 1st use; EC: expanded in EC |
| 27 | **LOO** | Leave-One-Design-Out | Main: expanded at/before 1st use; EC: expanded in EC |
| 28 | **MCMC** | Markov Chain Monte Carlo | Main: unused; EC: expanded in EC |
| 29 | **MEI** | Modified Expected Improvement | Main: expanded at/before 1st use; EC: expanded in EC |
| 30 | **MLE** | Maximum Likelihood Estimation | Main: expanded at/before 1st use; EC: expanded in EC |
| 31 | **MOBO** | Multi-Objective Bayesian Optimization | Main: expanded at/before 1st use; EC: unused |
| 32 | **MOCBA** | Multi-Objective Optimal Computing Budget Allocation | Main: expanded at/before 1st use; EC: expanded in EC |
| 33 | **MSE** | Mean Squared Error | Main: expanded at/before 1st use; EC: expanded in EC |
| 34 | **NUTS** | No-U-Turn Sampler | Main: unused; EC: expanded in EC |
| 35 | **OCBA** | Optimal Computing Budget Allocation | Main: expanded at/before 1st use; EC: unused |
| 36 | **OOS** | Out-of-Sample | Main: expanded at/before 1st use; EC: expanded in EC |
| 37 | **PV** | Photovoltaic | Main: expanded at/before 1st use; EC: expanded in EC |
| 38 | **QMC** | Quasi-Monte Carlo | Main: unused; EC: expanded in EC |
| 39 | **RBF** | Radial Basis Function | Main: unused; EC: expanded in EC |
| 40 | **RMSE** | Root Mean Squared Error | Main: expanded at/before 1st use; EC: expanded in EC |
| 41 | **SD** | Standard Deviation | Main: expanded at/before 1st use; EC: expanded in EC |
| 42 | **SE** | Standard Error | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 43 | **SK** | Stochastic Kriging | Main: expanded at/before 1st use; EC: expanded in EC |
| 44 | **SO** | Simulation Optimization | Main: expanded at/before 1st use; EC: unused |
| 45 | **SSE** | Sum of Squared Errors (Within-Design Sum of Squared Deviations) | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 46 | **TR** | Trust Region | Main: expanded at/before 1st use; EC: expanded in EC |
| 47 | **UK** | Universal Kriging | Main: expanded at/before 1st use; EC: expanded in EC |
| 48 | **VEPM** | Variance Estimation Parametric Model | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 49 | **eBIC** | Extended Bayesian Information Criterion | Main: expanded at/before 1st use; EC: expanded in EC |
