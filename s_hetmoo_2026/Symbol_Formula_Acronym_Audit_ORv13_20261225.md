# Registered Notation Groups, Displayed-Equation Catalog, and First-Use Acronym Scan (`OR-v13`)

## Summary Counts
- **Registered notation groups (not individual symbols):** `37` (manual reading aid; the scoped semantic-object register is separate).
- **Displayed/Numbered LaTeX Math Blocks:** `94` total (`29` in Main Sections 3--4, **0 in Introduction**; `65` in Electronic Companion, with verbatim Main re-displays replaced by exact `Main Eq.` cross-references).
- **Registered Acronyms Scanned in Reading Order:** `54` (`0` automated first-use expansion failures).

## 1. Master Registered Notation Groups Registry
| # | Notation Group | First-Use Location | Unique Mathematical / Physical Role | Disambiguation Note |
|---:|---|---|---|---|
| 1 | $\mathcal{X}, d, x_{L,j}, x_{U,j}$ | Main Sec. 3.1 | Finite $d$-dimensional integer lattice and integer coordinate bounds ($j=1,\dots,d$) | Main & EC |
| 2 | $\iota \in \{1,\dots,24\}$ | Main Sec. 5.2 / EC C.1 | Operating hour index in 24-hour operational simulators | Distinct from trend $h_k$ |
| 3 | $\xi$ | Main Sec. 3.1 | Independent simulation random stream driving one replication | Reserved for RNG stream |
| 4 | $Y_k(x,\xi), \mu_k(x), \sigma_k^2(x), \eta_k(x)$ | Main Sec. 3.1 | Channel-$k$ response ($k\in\{1,2,3\}$), true mean, variance, and log-variance $\log\sigma_k^2(x)$ | Main & EC |
| 5 | $\varepsilon_k(x,\xi)$ | Main Sec. 3.1 | Zero-mean unit-variance standardized simulation innovation | Main & EC |
| 6 | $\tau, \tau_W, g(\cdot)$ | Main Sec. 3.1 | Constraint threshold on $Y_3$, raw physical threshold, strictly increasing transform | Main & EC |
| 7 | $\alpha, p(x), \mathcal{F}^*, \mathcal{P}^*, \widehat{\mathcal{P}}$ | Main Sec. 3.1 | Risk level ($0.05$), violation prob., feasible set, true Pareto set, returned Pareto set | Main & EC |
| 8 | $q(x), \hat{q}_{1-\alpha}, z_{1-\alpha}, c(x), \hat{c}(x)$ | Main Sec. 3.1 | True/calibrated/Gaussian $(1-\alpha)$-quantiles and true/estimated chance margin | Main & EC |
| 9 | $\Phi(\cdot)$ | Main Sec. 3.1 | Standard normal cumulative distribution function | Main & EC |
| 10 | $\vartheta_{\mathrm{dom}}, \phi_{j,1..3}, \varphi_v(x)\in\mathbb{R}^{d_v}, \varphi_\mu(x)\in\mathbb{R}^{d_\mu}, A_G$ | Main Sec. 3.2 | Public domain geometry, orthonormal polynomials, variance/mean dictionaries, graph adjacency | Distinct from $P, p$ |
| 11 | $\mathcal{D}_t, m, n_i, r, \nu_i$ | Main Sec. 3.2 | Archive at step $t$, unique designs, replication count, within-design rep index, df $n_i-1$ | Distinct from $u_k, \Delta_{\mathrm{TR}}$ |
| 12 | $\bar{Y}_{k,i}, \mathrm{SSE}_{k,i}$ | Main Sec. 3.2 | Sample mean and within-design sum of squared deviations | Main & EC |
| 13 | $H_k\in\mathbb{R}^{m\times d_k}, h_k(x), \beta_k, \Lambda_{\mu,k}$ | Main Sec. 3.2 | Mean trend matrix, trend vector, trend coefficients, positive-definite trend prior precision | Main & EC |
| 14 | $\mathcal{A}_{\mathrm{search}}, \mathcal{Z}_k, \tilde{x}_k(x), d_{\mathrm{sub}}$ | Main Sec. 3.2 | Union search subspace, decoupled per-channel mean subspace, projected vector, cap ($8$) | Distinct from $z_{1-\alpha}$ |
| 15 | $K_{f,k}, k_{f,k}(x), \varsigma_k^2, \boldsymbol{\ell}_k$ | Main Sec. 3.2 | Per-channel ARD Mat\'ern-5/2 covariance, signal variance, per-dimension lengthscale vector | Reserved for ARD kernel |
| 16 | $D_k, d_{k,i}, d_{\min}, \epsilon_{\mathrm{reg}}$ | Main Sec. 3.2 | Working diagonal noise matrix, entries $\max(\hat\sigma_k^2/n_i,d_{\min})+\epsilon_{\mathrm{reg}}$ | Main & EC |
| 17 | $K_k, M_k, Q_k, u_k(x)$ | Main Sec. 3.2 | Marginal covariance $K_{f,k}+D_k$, trend precision, full-UK precision, trend residual | Distinct from $r$ |
| 18 | $\hat{\mu}_k(x), \hat{v}_{\mu,k}(x), \hat{\eta}_k(x), \hat{v}_{\eta,k}(x)$ | Main Sec. 3.2--3.3 | Posterior mean/variance of $\mu_k$ and log-variance $\eta_k$ | Main & EC |
| 19 | $\zeta_a^{\mathrm{GH}}, \omega_a^{\mathrm{GH}}, \widehat{P}_{\mathrm{feas}}(x), \widehat{P}_{\mathrm{hyb}}(x)$ | Main Sec. 3.3 | 7-point Gauss--Hermite nodes/weights ($a=1,\dots,7$) and working feasibility probabilities | Distinct from $g, W_{90}, w_{\mathrm{hyb}}$ |
| 20 | $N, N_1, N_2, N_3, \pi_1, \pi_3, N_{1,\max}$ | Main Sec. 4 | Total budget, Stage-1/2/3 budgets, fractions ($0.17, 0.10$), Stage-1 cap ($110$) | Main & EC |
| 21 | $\mathcal{R}, \mathcal{S}, m_0, m_{\mathrm{pe}}, m_{\mathrm{sc}}, r_0, r_0^\star$ | Main Sec. 4.1 | Replicated/single-rep sets, Stage-1 counts, core replication count ($r_0=r_0^\star=3$) | Main & EC |
| 22 | $\mathcal{L}_0, L_{\mathrm{lev},t}(x), \lambda_0$ | Main Sec. 4.1 | Stratified LHD pool ($1{,}600$), ridge leverage score, leverage penalty ($0.25$) | Distinct from $\boldsymbol{\ell}_k$ |
| 23 | $\psi(\cdot), \psi_1(\cdot), \Gamma(\cdot), \phi(r), B_{\mathrm{pe}}, m_r, m_3$ | Main Sec. 4.1 | Digamma/trigamma/Gamma functions, efficiency factor, pure-error budget cap, anchor count | Distinct from $q(x)$ |
| 24 | $\kappa_{\mathrm{sub},\nu}^2, \beta_{\mathrm{sub},\nu}, \delta_{\mathrm{nc}}, c_{\mathrm{res}}, B_{\mathrm{nc}}(\delta_{\mathrm{nc}})$ | Main Sec. 4.1--4.2 | Log-Gamma sub-exponential pair, noncentrality parameter, residual bias shift and function | Distinct from $b$ |
| 25 | $y_{v,k,i}, \tilde{\omega}_{k,i}, \omega_{k,i}, c_{\mathrm{cap}}, \alpha_{\mathrm{prior}}, w_{\mathrm{tie}}, \mathcal{C}_k$ | Main Sec. 4.2 / EC A.2 | Moderated log-variance targets, raw/capped precision weights, prior quantile ($0.15$), tie weight/set | Distinct from $w_{\mathrm{hyb}}, q$ |
| 26 | $\hat{d}_{v,k,i}, \hat{s}_{\mathrm{proj},k}, M_{\mathrm{cal},k}, \kappa_{\mathrm{cal},k}, v_{\mathrm{epi},k,j}, \pi_{\mathrm{rel},k,j}$ | Main Sec. 4.2 / EC A.2 | Disjoint $\mathcal{S}\to\mathcal{R}$ direction/slope, anchor calibration ratio/trust, LOO epistemic var/ratio | Distinct from $z_{1-\alpha}$ |
| 27 | $\widehat{\mathcal{J}}_{v,k}, \theta_k, \Sigma_{\theta,k}, n_{\mathrm{eff}}, c_{\mathrm{eBIC}}, d_{\mathrm{eff}}, \rho_k, \delta_{\mathrm{post},k}$ | Main Sec. 4.2 / EC A.2 | Selected variance support, ridge posterior, Kish $n_{\mathrm{eff}}$, eBIC const, effective multiplicity, shrinkage, weighted within-design sum-of-squares calibration | Main & EC |
| 28 | $B_\psi, \mathcal{J}_v^*, s_v^*, \kappa_{\mathrm{RE}}, \lambda_{\mathrm{Lasso}}$ | Main Sec. 4.2 / EC B | Dictionary bound, true support/sparsity, restricted-eigenvalue constant, Lasso penalty | Main & EC |
| 29 | $R_{\mathrm{TR}}, \Delta_{\mathrm{TR},j_{\mathrm{TR}}}, \mathcal{P}_t, \alpha_{\mathrm{cEHVI}}, \alpha_{\mathrm{rep}}$ | Main Sec. 4.3 / EC A.3 | Trust regions ($4$), radii, predicted frontier, exploration/replication scores | Distinct from $r, b$ |
| 30 | $S_{\mathrm{front},i}, \Delta\mathrm{HV}_i, \mathcal{H}_{\mathrm{bin},i}, u_{\mu,i}, u_{\eta,i}, \omega_{\mathrm{var}}, I_i, d_{\mathrm{pool}}$ | Main Sec. 4.3 / EC A.3 | Frontier stake, marginal HV, normalized binary entropy, mean/var info gains, blend weight, damping | Distinct from $h_k, \eta_k$ |
| 31 | $e_{-i,k}, v_{-i,k}^{\mathrm{LOO}}, V_k, \delta_{k,i}, v_{\mathrm{spatial},i}, v_{\mathrm{pe},i}, v_{\mathrm{comb},i}$ | Main Sec. 4.3 | Full-UK LOO residual/variance, latent covariance, rank-1 noise change, working precision-combination vars | Main & EC |
| 32 | $\varrho_q, f_{\min}, a_\delta, \tilde{\varepsilon}_i, \Delta_{\tilde{\varepsilon}}$ | Main Sec. 4.3 / EC B | DKW neighborhood radius, density lower bound, CDF radius, perturbed residuals and error bound | Distinct from $h_k, z_{1-\alpha}$ |
| 33 | $w_{\mathrm{hyb},i}, \tilde{s}_{3,i}^2, \mu_{3,i}^{\mathrm{hyb}}, \sigma_{3,i}^{2,\mathrm{hyb}}, v_{\mu,3,i}^{\mathrm{hyb}}, v_{\eta,3,i}^{\mathrm{hyb}}$ | Main Sec. 4.4 / EC A.4 | Conservative safeguard blend weight ($n_i\ge 2$), moderated local variance, hybrid moments | Main & EC |
| 34 | $E_i, E^\star(n), \mathcal{E}_i, \mathcal{A}_{\mathrm{exc}}, p_{\mathrm{screen}}, D_{\mathrm{KL}}$ | Main Sec. 4.4 / EC A.4 | Physical exceedance count, max admitted count, screen indicator/set, screen level ($0.30$), binary KL | Distinct from $K_k, k$ |
| 35 | $K_{\mathrm{fin}}, \mathcal{A}_{t_3}, \mathcal{V}_{\mathrm{excl}}, \gamma_{\mathrm{term}}, \varepsilon_{\mathrm{tie}}, \phi_{\mathrm{rep}}, \alpha_{\mathrm{conf}}, L_{\mathrm{feas},i}$ | Main Sec. 4.4 / EC A.4 | Finalist cap ($12$), active/excluded sets, admission threshold ($0.72$), tie tol, Stage-3 priority & log-feas | Distinct from $q, b, \ell$ |
| 36 | $\mathcal{U}_{\mathrm{vis}}, \mathcal{I}, \mathcal{I}_{\mathrm{vis}}, \mathcal{C}_{\mathrm{adm}}, a_{\mathrm{buf}}, \delta_{\mathrm{sel}}, \epsilon_c, \epsilon_k, L_{\mathrm{HV}}$ | Main Sec. 4.4 / EC B | Visited set, safe/visited interior, admitted set, margin buffer, selection gap, error envelopes | Main & EC |
| 37 | $\Upsilon_{\mathrm{day}}, W_{90}, G_{\mathrm{grid},\iota}, \hat{\mu}_k^{\mathrm{OOS}}(x), \hat{p}_{\mathrm{OOS}}(x), p_{\max}^{(s)}$ | Main Sec. 5.2 / EC C | ED surge multiplier, 90th-pct wait, hourly feeder import, OOS estimates, run-max exceedance ($s=1..20$) | Distinct from $P, M_k, r$ |

## 2. Automated Displayed-Equation Block Catalog
| # | Source File | Label | Expression Preview |
|---:|---|---|---|
| 1 | `main_sec1_to_4.tex` | `eq:problem` | `\begin{equation} \begin{aligned} \min_{x\in\Xcal}\quad&\big(\mu_1(x),\,\mu_2(x)\big)\\ \text{subject to}\quad&\Prob\big(Y_3(x,\xi)...` |
| 2 | `main_sec1_to_4.tex` | `eq:loc_scale` | `\begin{equation} Y_k(x,\xi)=\mu_k(x)+\sigma_k(x)\,\varepsilon_k(x,\xi), \label{eq:loc_scale} \end{equation}` |
| 3 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} p(x)&=\Prob\big(Y_3(x,\xi)>\tau\big),\\ \Fcal^*&=\{x\in\Xcal:\;p(x)\le\alpha\},\\ \mathcal{P}^*&=\big\{x^*\in\Fcal^...` |
| 4 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} q(x)\coloneqq\inf\big\{z\in\R:\;\Prob(\varepsilon_3(x,\xi)\le z)\ge 1-\alpha\big\}. \end{equation*}` |
| 5 | `main_sec1_to_4.tex` | `eq:chance_margin` | `\begin{equation} c(x)\;\coloneqq\;\mu_3(x)+q(x)\,\sigma_3(x)-\tau\;\le\;0. \label{eq:chance_margin} \end{equation}` |
| 6 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \bar{Y}_{k,i}&=\frac{1}{n_i}\sum_{r=1}^{n_i}Y_{k,i,r},\\ \mathrm{SSE}_{k,i}&=\sum_{r=1}^{n_i}\big(Y_{k,i,r}-\bar{Y}...` |
| 7 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} d_{k,i}=\max\!\left(\frac{\hat\sigma_k^2(x_i)}{n_i},\,d_{\min}\right)+\epsilon_{\mathrm{reg}}, \end{equation*}` |
| 8 | `main_sec1_to_4.tex` | `eq:uk_model` | `\begin{align} \bar{Y}_k&=H_k\beta_k+f_k+e_k,\nonumber\\ \beta_k&\sim\mathcal{N}(0,\Lambda_{\mu,k}^{-1}),\nonumber\\ f_k&\sim\mathc...` |
| 9 | `main_sec1_to_4.tex` | `eq:uk_precision` | `\begin{equation} Q_k \;=\; K_k^{-1}-K_k^{-1}H_k M_k^{-1}H_k^\top K_k^{-1}. \label{eq:uk_precision} \end{equation}` |
| 10 | `main_sec1_to_4.tex` | `eq:uk_mean, eq:uk_var` | `\begin{align} \hat\beta_k &= M_k^{-1}H_k^\top K_k^{-1}\bar{Y}_k, \nonumber\\ \hat\mu_k(x) &= h_k(x)^\top\hat\beta_k + k_{f,k}(x)^\...` |
| 11 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \eta_a(x)&=\hat\eta_3(x)+\sqrt{2\hat v_{\eta,3}(x)}\,\zeta_a^{\mathrm{GH}},\\ \sigma_a(x)&=\exp\big\{\eta_a(x)/2\bi...` |
| 12 | `main_sec1_to_4.tex` | `eq:gh_pfeas` | `\begin{equation} \widehat{P}_{\mathrm{feas}}(x) \;=\; \sum_{a=1}^{7} \omega_a^{\mathrm{GH}}\, \Phi\!\left(\frac{\tau-\hat\mu_3(x)-...` |
| 13 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} L_{\mathrm{lev},t}(x)=\varphi_v(x)^\top\big(H_{v,t}^\top H_{v,t}+\lambda_0 I\big)^{-1}\varphi_v(x), \end{equatio...` |
| 14 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \E[\epsilon_v]&=0,\\ \mathrm{Var}(\epsilon_v)&=\psi_1(\nu/2),\\ \log\E[e^{t\epsilon_v}]&\le\tfrac12 t^2\psi_1(\nu/4...` |
| 15 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} \E[\log e^2-c_{\mathrm{res}}\mid\hat\mu]-\log\sigma^2(x)&=B_{\mathrm{nc}}(\delta_{\mathrm{nc}})>0\quad(\delta_{\mat...` |
| 16 | `main_sec1_to_4.tex` | `eq:post_sse` | `\begin{align} \delta_{\mathrm{post},k}&=\log\!\left(\frac{\sum_{i\in\mathcal{R}}\mathrm{SSE}_{k,i}}{\sum_{i\in\mathcal{R}}\nu_i\ex...` |
| 17 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \sup_{x\in\Xcal}\big\|\varphi_v^+(x)^\top(\hat\theta^{\mathrm{Lasso}}-\theta)\big\| \le \frac{12 B_\psi \lambda_{\...` |
| 18 | `main_sec1_to_4.tex` | `eq:explore_score` | `\begin{equation} \alpha_{\mathrm{cEHVI}}(x)=\mathrm{EHVI}(x;\mathcal{P}_t)\,\widehat{P}_{\mathrm{feas}}(x), \label{eq:explore_scor...` |
| 19 | `main_sec1_to_4.tex` | `eq:replicate_score` | `\begin{equation} \alpha_{\mathrm{rep}}(x_i) =d_{\mathrm{pool}}\,S_{\mathrm{front},i}\,\mathcal{H}_{\mathrm{bin},i}\,I_i, \label{eq...` |
| 20 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} e_{-i,k}&=(Q_k\bar Y_k)_i/(Q_k)_{ii},\\ v_{-i,k}^{\mathrm{LOO}}&=1/(Q_k)_{ii},\\ V_k&=D_k-D_k Q_k D_k. \end{align*}` |
| 21 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \delta_{k,i}=\max\!\left(\frac{\hat\sigma_k^2(x_i)}{n_i+1},\,d_{\min}\right)-\max\!\left(\frac{\hat\sigma_k^2(x_...` |
| 22 | `main_sec1_to_4.tex` | `eq:uk_rank1` | `\begin{equation} (V_k)_{ii}-(V_k^{\mathrm{new}})_{ii}=\frac{-\delta_{k,i}\big(1-d_{k,i}(Q_k)_{ii}\big)^2}{1+\delta_{k,i}(Q_k)_{ii}...` |
| 23 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} v_{\mathrm{comb},i}=\left(v_{\mathrm{spatial},i}^{-1}+v_{\mathrm{pe},i}^{-1}\right)^{-1}. \end{equation*}` |
| 24 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \|\tilde q-q\|\le (1-w)\|q_0-q\|+w\!\left(\Delta_{\tilde\varepsilon}+\frac{a_\delta}{f_{\min}}\right). \end{equation...` |
| 25 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{align*} w_{\mathrm{hyb},i}&=\frac{n_i}{n_i+4},\\ \tilde s_{3,i}^2&=\frac{\mathrm{SSE}_{3,i}+4\hat\sigma_{3,\mathrm{surr}}^2...` |
| 26 | `main_sec1_to_4.tex` | `eq:hyb_mu, eq:hyb_sig, eq:hyb_var` | `\begin{align} \mu_{3,i}^{\mathrm{hyb}}&=\max\!\big(\hat\mu_3(x_i),\,(1-w_{\mathrm{hyb},i})\hat\mu_3(x_i)+w_{\mathrm{hyb},i}\bar{Y}...` |
| 27 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \|\hat c(x)-c(x)\|\le\|\hat\mu_3(x)-\mu_3(x)\|+\|\hat q\|\sigma_3(x)\!\left(e^{\|\hat\eta_3(x)-\eta_3(x)\|/2}-1\right)+\...` |
| 28 | `main_sec1_to_4.tex` | `(unnumbered display)` | `\begin{equation*} \Prob(E\le E^\star(n))\le\exp\{-n D_{\mathrm{KL}}(E^\star(n)/n\\|p_1)\}. \end{equation*}` |
| 29 | `main_sec1_to_4.tex` | `eq:hv_decomp` | `\begin{equation} \begin{aligned} \HV(\Fcal^*)-\HV(\widehat{\mathcal{P}}) &\le\underbrace{\big[\HV(\Fcal^*)-\HV(\mathcal{I})\big]}_...` |
| 30 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} N_1&=\min\!\big(\max(24,\mathrm{round}(\pi_1 N)),\, N_{1,\max}\big),\\ N_3&=\mathrm{round}(\pi_3 N),\\ N_2&=N-N_1-N...` |
| 31 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} y_{v,k,i}&=\log\!\left(\frac{\mathrm{SSE}_{k,i}+\nu_0 s_{0,k}^2}{\tilde\nu_i}\right)-\psi(\tilde\nu_i/2)+\log(\tild...` |
| 32 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{equation*} \omega_{k,i}=\min\!\left\{\tilde\omega_{k,i},\ c_{\mathrm{cap}}\,\mathrm{median}_{j\in\mathcal{R}\setminus\mathc...` |
| 33 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} \tilde{s}_{\mathrm{med},k}^2&=\max\!\bigl(\mathrm{median}_{l\in\mathcal{S}}(e_{-l,k}^2)/0.4549364,\,10^{-7}\bigr),\...` |
| 34 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} M_{\mathrm{cal},k} &=\frac{\mathrm{median}_{i\in\mathcal R} \left(e_{-i,k}^2/v_{-i,k}^{\mathrm{LOO}}\right)}{0.4549...` |
| 35 | `ec_appendix_a_algorithms.tex` | `ec:eq:epi_filter` | `\begin{align} \kappa_{\mathrm{epi}}& =\begin{cases} 0.90,&\kappa_{\mathrm{cal},k}>0.65,\\ 0.50,&\text{otherwise}, \end{cases}\nonu...` |
| 36 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} \pi_{\mathrm{rel},k,j}&=\frac{s_{\max,k,j}^2}{\max\{s_{\max,k,j}^2+v_{\mathrm{epi},k,j},\,10^{-10}\}},\\ c_{\chi^2_...` |
| 37 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} y_{v,k,j}&=\log\!\left(\max\!\left\{\frac{e_{-j,k}^2\sqrt{\pi_{\mathrm{rel},k,j}}+0.20\,s_{\mathrm{geom},k,\mathrm{...` |
| 38 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} F_k&=\frac{\max\{(\mathrm{RSS}_0-\mathrm{RSS}_1)/\mathrm{df}_1,0\}}{\max\{\mathrm{RSS}_1/\mathrm{df}_2,0.70\}},\\ p...` |
| 39 | `ec_appendix_a_algorithms.tex` | `ec:eq:eta_working_var` | `\begin{equation} \hat v_{\eta,k}(x)=\operatorname{trunc}_{[10^{-5},2.5]}\!\left( (1-\rho_k)^2(\Sigma_{\theta,k})_{00} +\rho_k^2 h_...` |
| 40 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} \beta_{0,k}&=(H_k^\top W_kH_k+\Lambda_{\mu,k})^{-1}H_k^\top W_k\bar Y_k,\\ \boldsymbol r_k&=\bar Y_k-H_k\beta_{0,k}...` |
| 41 | `ec_appendix_a_algorithms.tex` | `ec:eq:ard_objective` | `\begin{equation} \mathcal L_k(\vartheta_{\mathrm{ARD},k})=\frac12\log\|K_k\|+\frac12\boldsymbol r_k^\top K_k^{-1}\boldsymbol r_k +\f...` |
| 42 | `ec_appendix_a_algorithms.tex` | `ec:eq:gh_working` | `\begin{equation} \log\widehat P_{\mathrm{feas}}(x) =\operatorname{LSE}_{a=1}^7\left[ \log\omega_a^{\mathrm{GH}}+\log\Phi\!\left( \...` |
| 43 | `ec_appendix_a_algorithms.tex` | `ec:eq:rep_candidates` | `\begin{equation} \mathcal C_{\mathrm{rep}} =\left\{i:\; 0.16\le P_i\le0.90,\quad n_i<8,\quad \big(n_i<4\ \text{or}\ E_i/n_i\le2.2\...` |
| 44 | `ec_appendix_a_algorithms.tex` | `ec:eq:rep_score` | `\begin{align} S_{\mathrm{front},i}&=\max\{\Delta\mathrm{HV}_i,\mathrm{EHVI}(x_i;\mathcal P_t)\},\nonumber\\ u_{\mu,i}&=\operatorna...` |
| 45 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} u_{\mathrm{tail}}&=\min\{(m_{\mathrm{tail}}+1)(1-\alpha)/m_{\mathrm{tail}},\,0.985\},\\ q_{\mathrm{tail,up}}&=\math...` |
| 46 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{align*} m_{\mathrm{tail}}^{-1}\sum_{i\in\mathcal S_{\mathrm{tail}}}(z_i^{\mathrm{tail}})^3&>0.35,\\ q_{\mathrm{tail,up}}+q_...` |
| 47 | `ec_appendix_a_algorithms.tex` | `ec:eq:tail_calibration` | `\begin{equation} \hat q_{1-\alpha}=\operatorname{trunc}_{[z_{1-\alpha},\,z_{1-\alpha}+0.38]}\!\left\{ \frac{25z_{1-\alpha}+m_{\mat...` |
| 48 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{equation*} \mathcal E_i=\begin{cases} \mathbb I(E_i=0),&n_i=1,\\ \mathbb I(p_{\mathrm{bin}}(E_i;n_i,\alpha)\ge p_{\mathrm{s...` |
| 49 | `ec_appendix_a_algorithms.tex` | `ec:eq:empty_return` | `\begin{equation} i^*=\begin{cases} \arg\max_{i\in\mathcal{A}_{\mathrm{exc}}}\{L_{\mathrm{feas},i}+0.02\min(n_i,8)\},&\mathcal{A}_{...` |
| 50 | `ec_appendix_a_algorithms.tex` | `(unnumbered display)` | `\begin{equation*} \pi_{\mathrm{pe},i}=\begin{cases} 0,&n_i=1,\\ \big[\max\{\psi_1((n_i-1)/2),10^{-6}\}\big]^{-1},&n_i\ge2. \end{ca...` |
| 51 | `ec_appendix_a_algorithms.tex` | `ec:eq:hybrid_var_eta` | `\begin{equation} v_{\eta,3,i}^{\mathrm{hyb}}=\operatorname{trunc}_{[10^{-5},2.5]}\!\left( \left[\frac{1}{\max\{\hat v_{\eta,3}(x_i...` |
| 52 | `ec_appendix_a_algorithms.tex` | `ec:eq:hybrid_objectives` | `\begin{align} w_{\mathrm{obj},i}&=\mathbb I(n_i\ge 4)\frac{n_i}{n_i+6},\nonumber\\ \widetilde\mu_{k,i}&=(1-w_{\mathrm{obj},i})\hat...` |
| 53 | `ec_appendix_a_algorithms.tex` | `ec:eq:confirmation_se` | `\begin{align} \hat c_i&=\hat\mu_3(x_i)+\hat q_{1-\alpha}\exp\{\hat\eta_3(x_i)/2\}-\tau,\nonumber\\ s_{c,i}&=\left[\max\{\hat v_{\m...` |
| 54 | `ec_appendix_a_algorithms.tex` | `ec:eq:confirmation_priority` | `\begin{equation} \alpha_{\mathrm{conf}}(x_i)=\frac{s_{c,i}}{\|\hat c_i\|+0.025} \frac{\phi_{\mathrm{rep}}(n_i)\,d_{\mathrm{cert},i}}...` |
| 55 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \Prob\big(Y_3(x,\xi)\le\tau\big) =\Prob\!\left(\varepsilon_3(x,\xi)\le\frac{\tau-\mu_3(x)}{\sigma_3(x)}\right) =F_{\varepsilon,...` |
| 56 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \begin{pmatrix}\mu_k(x)\\ \bar Y_k\end{pmatrix} \sim\mathcal{N}\!\left(0,\; \begin{pmatrix} k_{f,k}(x,x)+h_k(x)^\top\Lambda_{\m...` |
| 57 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ K_{\epsilon_v}(t)=\log\Gamma(\nu/2+t)-\log\Gamma(\nu/2)-t\psi(\nu/2),\qquad t>-\nu/2. \]` |
| 58 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ (2y+1)\psi_1(y)=2+\int_0^\infty e^{-yv}\big\{2\gamma_0'(v)+\gamma_0(v)\big\}\,dv. \]` |
| 59 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \frac{\operatorname{Var}_{r=3}}{\operatorname{Var}_{r=2}} =\frac{\psi_1(1)/m_3}{\psi_1(1/2)/m_2} =\frac{\lfloor B_{\mathrm{pe}}...` |
| 60 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ B_{\mathrm{nc}}(\delta_{\mathrm{nc}}) =\E[\log e^2-c_{\mathrm{res}}\mid\hat\mu]-\log\sigma^2(x) =\sum_{a=1}^\infty e^{-\delta_{...` |
| 61 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \exp(\delta_{\mathrm{post}})=\frac{\sum_{i\in\mathcal{R}}\mathrm{SSE}_i}{\sum_{i\in\mathcal{R}}\nu_i\exp(\tilde\eta(x_i))} \]` |
| 62 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \sum_{i\in\mathcal{R}}\nu_i \bar v_{\mathrm{pool}}^{1-\rho}v_i^\rho \le\left(\sum_{i\in\mathcal{R}}\nu_i \bar v_{\mathrm{pool}}...` |
| 63 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \E[\hat s_{\mathrm{proj}}\mid\mathcal{D}_{\mathcal{S}}] =\frac{\log\sigma_0^2\sum_{i\in\mathcal{R}}\omega_i(\hat d_{v,i}-\bar d...` |
| 64 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \lambda_{\mathrm{Lasso}}=2B_\psi\!\left(\kappa_{\mathrm{sub},\nu}\sqrt{2t_\delta/m}+2\beta_{\mathrm{sub},\nu} t_\delta/m\right)...` |
| 65 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \kappa_{\mathrm{RE}}^2\\|\Delta\\|_2^2\le\frac{1}{m}\\|H_v^+\Delta\\|_2^2\le 3\lambda_{\mathrm{Lasso}}\sqrt{s_v^*}\\|\Delta\\|_2. \]` |
| 66 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ V_k = B_{f,k}-B_{f,k}Q_k B_{f,k} = D_k - D_k Q_k D_k. \]` |
| 67 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ (Q_k')_{ii}=\frac{(Q_k)_{ii}}{1+\delta_{k,i}(Q_k)_{ii}}. \]` |
| 68 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ (V_k')_{ii}=(d_{k,i}+\delta_{k,i})-(d_{k,i}+\delta_{k,i})^2(Q_k')_{ii}, \]` |
| 69 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ v_{\mathrm{comb},i}=\frac{v_{\mathrm{spatial},i}v_{\mathrm{pe},i}}{v_{\mathrm{spatial},i}+v_{\mathrm{pe},i}}. \]` |
| 70 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} v_{\mathrm{spatial},i}-v_{\mathrm{comb},i}&=\frac{v_{\mathrm{spatial},i}^2}{v_{\mathrm{spatial},i}+v_{\mathrm{pe},i...` |
| 71 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \sup_u\|\widehat F_n(u)-F(u)\|\le a_\delta=\sqrt{\frac{\log(2/\delta)}{2n}} \]` |
| 72 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \widehat F_n(u_{-,h})\le F(u_{-,h})+a_\delta\le1-\alpha-f_{\min}h<1-\alpha. \]` |
| 73 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \|\widehat F_n^{-1}(1-\alpha)-q\|\le a_\delta/f_{\min}. \]` |
| 74 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \|q_{\tilde\varepsilon}-q\|\le\Delta_{\tilde\varepsilon}+a_\delta/f_{\min}. \]` |
| 75 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \|\tilde q-q\|\le(1-w)\|q_0-q\|+w\left(\Delta_{\tilde\varepsilon}+a_\delta/f_{\min}\right). \]` |
| 76 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \|\hat c(x)-c(x)\|\le\|\hat\mu_3(x)-\mu_3(x)\|+\|\hat q\|\sigma_3(x)\big(e^{\|\hat\eta_3(x)-\eta_3(x)\|/2}-1\big)+\sigma_3(x)\|\hat q-q(...` |
| 77 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ (1-w)\mathrm{Var}(A)+w\mathrm{Var}(B)-\mathrm{Var}((1-w)A+wB)=w(1-w)\mathrm{Var}(A-B)\ge 0. \]` |
| 78 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \Prob(E\le E^\star(n))\le\Prob(\mathrm{Bin}(n,p_1)\le E^\star(n))\le\exp\{-nD_{\mathrm{KL}}(E^\star(n)/n\\|p_1)\}. \]` |
| 79 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \mathcal{D}(A)=\bigcup_{x\in A}[\mu_1(x),R_1]\times[\mu_2(x),R_2]. \]` |
| 80 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\[ \HV(A)-\widehat{\HV}(A)\le(R_2-L_2)\epsilon_1+(R_1-L_1)\epsilon_2. \]` |
| 81 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} L_{\mathrm{HV}}&=(R_2-L_2)\epsilon_1+(R_1-L_1)\epsilon_2,\\ \|\HV(A)-\widehat{\HV}(A)\|&\le L_{\mathrm{HV}}. \end{ali...` |
| 82 | `ec_appendix_b_proofs.tex` | `(unnumbered display)` | `\begin{align*} \HV(\mathcal{I}_{\mathrm{vis}}) &\le\widehat{\HV}(\mathcal{I}_{\mathrm{vis}})+L_{\mathrm{HV}}\\ &\le\widehat{\HV}(\...` |
| 83 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{equation} \check{x}_j=\frac{x_j}{x_{U,j}}\in[0,1],\qquad j\in\{1,\ldots,5\}, \end{equation}` |
| 84 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{equation} g_{\mathrm{ZDT}}(\check{x})=1+\frac{9}{4}\sum_{j=2}^{5}\check{x}_j, \end{equation}` |
| 85 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{align} \mu_{1,\mathrm{P1}}(\check{x})&=\check{x}_1, & \sigma_{1,\mathrm{P1}}(\check{x})&=0.02\exp(\check{x}_1),\\ \mu_{2,\m...` |
| 86 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{align} \mu_{1,\mathrm{P2}}(\check{x})&=\check{x}_1, & \sigma_{1,\mathrm{P2}}(\check{x})&=0.02\exp\bigl(0.9(1-\check{x}_1)\b...` |
| 87 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{align} \mu_{1,\mathrm{P3}}(\check{x})&=\check{x}_1, & \sigma_{1,\mathrm{P3}}(\check{x})&=0.02\exp(0.8\check{x}_1),\\ \mu_{2...` |
| 88 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{equation} \log\Upsilon_{\mathrm{day}}\sim\mathcal N(-0.16^2/2,\,0.16^2), \end{equation}` |
| 89 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{equation} \Prob\{W_{90}(x,\xi)\le 0.75\text{ hr}\}\ge 0.95. \end{equation}` |
| 90 | `ec_appendix_c_specs.tex` | `(unnumbered display)` | `\begin{equation} \Prob\Bigl\{\max_{\iota\in\{1,\ldots,24\}} G_{\mathrm{grid},\iota}(x,\xi)\le 3.65\text{ MW}\Bigr\}\ge 0.95, \end{...` |
| 91 | `ec_appendix_c_tables.tex` | `ec:eq:hv_metric` | `\begin{equation} \HV(\mathcal{Y}_{\mathrm{ret}};R)=\lambda_2\!\left(\bigcup_{y\in\mathcal{Y}_{\mathrm{ret}}}[y_1,R_1]\times[y_2,R_...` |
| 92 | `ec_appendix_c_tables.tex` | `ec:eq:gd_metric` | `\begin{equation} \mathrm{GD}=\frac{1}{\|\mathcal{Y}_{\mathrm{ret}}\|}\sum_{y\in\mathcal{Y}_{\mathrm{ret}}}\min_{z\in\mathcal{Y}_{\ma...` |
| 93 | `ec_appendix_c_tables.tex` | `ec:eq:igd_metric` | `\begin{equation} \mathrm{IGD}=\frac{1}{\|\mathcal{Y}_{\mathrm{ref}}\|}\sum_{z\in\mathcal{Y}_{\mathrm{ref}}}\min_{y\in\mathcal{Y}_{\m...` |
| 94 | `ec_appendix_c_tables.tex` | `(unnumbered display)` | `\begin{equation} p_{\max}^{(s)}=\max_{x\in\widehat{\mathcal{P}}_s}\hat p_{\mathrm{OOS},s}(x). \end{equation}` |

## 3. Automated Reading-Order First-Use Acronym Scan
| # | Acronym | Canonical Expansion | Reading-Order Scan Status |
|---:|---|---|---|
| 1 | **ZDT** | Zitzler--Deb--Thiele | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 2 | **ARD** | Automatic Relevance Determination | Main: expanded at/before 1st use; EC: expanded in EC |
| 3 | **BESS** | Battery Energy Storage System | Main: expanded at/before 1st use; EC: expanded in EC |
| 4 | **BO** | Bayesian Optimization | Main: unused; EC: unused |
| 5 | **CAISO** | California Independent System Operator | Main: expanded at/before 1st use; EC: expanded in EC |
| 6 | **CDF** | Cumulative Distribution Function | Main: expanded at/before 1st use; EC: expanded in EC |
| 7 | **CRN** | Common Random Numbers | Main: unused; EC: unused |
| 8 | **CV** | Coefficient of Variation | Main: expanded at/before 1st use; EC: expanded in EC |
| 9 | **CVR** | Constraint Violation Rate | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 10 | **DCT** | Discrete Cosine Transform (DCT-II) | Main: expanded at/before 1st use; EC: expanded in EC |
| 11 | **DES** | Discrete-Event Simulation | Main: expanded at/before 1st use; EC: expanded in EC |
| 12 | **DKW** | Dvoretzky--Kiefer--Wolfowitz | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 13 | **DOvS** | Discrete Optimization via Simulation | Main: expanded at/before 1st use; EC: unused |
| 14 | **EB** | Empirical Bayes | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 15 | **EC** | Electronic Companion | Main: expanded at/before 1st use; EC: unused |
| 16 | **EHVI** | Expected Hypervolume Improvement | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 17 | **EI** | Expected Improvement | Main: unused; EC: expanded in EC |
| 18 | **EV** | Electric Vehicle | Main: expanded at/before 1st use; EC: expanded in EC |
| 19 | **GD** | Generational Distance | Main: expanded at/before 1st use; EC: expanded in EC |
| 20 | **GLS** | Generalized Least Squares | Main: expanded at/before 1st use; EC: expanded in EC |
| 21 | **GMRF** | Gaussian Markov Random Field | Main: expanded at/before 1st use; EC: unused |
| 22 | **GP** | Gaussian Process | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 23 | **HV** | Hypervolume | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 24 | **HVI** | Hypervolume Improvement | Main: unused; EC: expanded in EC |
| 25 | **IGD** | Inverted Generational Distance | Main: expanded at/before 1st use; EC: expanded in EC |
| 26 | **IMSPE** | Integrated Mean-Squared Prediction Error | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 27 | **KG** | Knowledge Gradient | Main: expanded at/before 1st use; EC: unused |
| 28 | **KL** | Kullback--Leibler | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 29 | **LHD** | Latin Hypercube Design | Main: expanded at/before 1st use; EC: expanded in EC |
| 30 | **LOO** | Leave-One-Design-Out | Main: expanded at/before 1st use; EC: expanded in EC |
| 31 | **LSE** | Log-Sum-Exp | Main: unused; EC: expanded in EC |
| 32 | **MCMC** | Markov Chain Monte Carlo | Main: unused; EC: expanded in EC |
| 33 | **MEI** | Modified Expected Improvement | Main: expanded at/before 1st use; EC: unused |
| 34 | **MLE** | Maximum Likelihood Estimation | Main: unused; EC: expanded in EC |
| 35 | **MOBO** | Multi-Objective Bayesian Optimization | Main: expanded at/before 1st use; EC: unused |
| 36 | **MOCBA** | Multi-Objective Optimal Computing Budget Allocation | Main: expanded at/before 1st use; EC: unused |
| 37 | **MSE** | Mean Squared Error | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 38 | **NUTS** | No-U-Turn Sampler | Main: unused; EC: expanded in EC |
| 39 | **OCBA** | Optimal Computing Budget Allocation | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 40 | **OOS** | Out-of-Sample | Main: expanded at/before 1st use; EC: expanded in EC |
| 41 | **PV** | Photovoltaic | Main: expanded at/before 1st use; EC: expanded in EC |
| 42 | **QMC** | Quasi-Monte Carlo | Main: unused; EC: expanded in EC |
| 43 | **R&S** | Ranking-and-Selection | Main: expanded at/before 1st use; EC: unused |
| 44 | **RBF** | Radial Basis Function | Main: unused; EC: expanded in EC |
| 45 | **RMSE** | Root Mean Squared Error | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 46 | **SD** | Standard Deviation | Main: expanded at/before 1st use; EC: expanded in EC |
| 47 | **SE** | Standard Error | Main: expanded at/before 1st use; EC: expanded in EC |
| 48 | **SK** | Stochastic Kriging | Main: expanded at/before 1st use; EC: inherits Main expansion |
| 49 | **SO** | Simulation Optimization | Main: expanded at/before 1st use; EC: unused |
| 50 | **SP15** | South-of-Path-15 | Main: unused; EC: expanded in EC |
| 51 | **SSE** | Sum of Squared Deviations | Main: expanded at/before 1st use; EC: expanded in EC |
| 52 | **TR** | Trust Region | Main: expanded at/before 1st use; EC: expanded in EC |
| 53 | **UK** | Universal Kriging | Main: expanded at/before 1st use; EC: expanded in EC |
| 54 | **eBIC** | Extended Bayesian Information Criterion | Main: expanded at/before 1st use; EC: inherits Main expansion |
