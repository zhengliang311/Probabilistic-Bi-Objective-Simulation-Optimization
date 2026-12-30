# Canonical Terminology, Acronyms & Symbol Register (`TERMINOLOGY_AND_SYMBOLS.md`)

**Rule**: Strictly 1-to-1 bijection! One symbol = one mathematical meaning across both Main Text and Electronic Companion. Every symbol and acronym is defined immediately at first occurrence in the Main Text (EC inherits Main Text definitions without re-declaring conflicts).

## 1. Canonical Acronyms (Defined at First Use, Zero Overlap)

| Acronym | Exact Expansion | Notes |
| :--- | :--- | :--- |
| SO | simulation optimization | Standard INFORMS *OR* term |
| DOvS | discrete optimization via simulation | Standard *OR* term (Nelson 2010; Salemi et al. 2019) |
| MOSO | multiobjective simulation optimization | Hunter et al. (2019); Chang & Wild (2026) |
| BO | Bayesian optimization | |
| MOBO | multiobjective Bayesian optimization | |
| KG | knowledge gradient | Frazier, Powell & Dayanik (2008); Ryzhov et al. (2012) |
| HV | hypervolume | |
| HSSP | hypervolume subset selection problem | Bringmann et al. (2014); Kuhn et al. (2016) |
| DP | dynamic programming | |
| CHT | convex hull trick | Monotone envelope maintenance in $O(m^2\log m)$ $L_2$ DP |
| VoI | value of information | |
| CVR | constraint violation rate | Mean report-level infeasible proportion (empty report $= 1$) |
| OOS | out-of-sample | Independent validation estimates for operational simulators |
| QMC | quasi-Monte Carlo | Scrambled Sobol sequences |
| LCB / UCB | lower / upper confidence bound | One-sided 95% Student / Fieller endpoints |
| SK / GMRF | stochastic kriging / Gaussian Markov random field | Ankenman et al. (2010); Salemi et al. (2019) |
| R\&S / MSE / MC | ranking and selection / mean squared error / Monte Carlo | Sec. 2 |
| qNEHVI / qLogNEHVI | parallel noisy / log-transformed expected HV improvement | Daulton et al. (2021); Ament et al. (2023) |
| SAASBO / MORBO / ParMOO / HVKG | sparse axis-aligned subspace BO / multiobjective trust-region BO / parallel MOSO framework / Hypervolume Knowledge Gradient | Sec. 2 |
| SHetKG | Stochastic Heteroscedastic Knowledge Gradient | Sec. 6 |
| ED | emergency department | ED-Staff-24 operational staffing case (roman font!) |
| BESS | battery energy storage system | `Microgrid-BESS-24` operational dispatch case (roman font!) |
| CAISO | California Independent System Operator | 2024 hourly data powering Microgrid-BESS-24 |
| EC | Electronic Companion | Standard INFORMS *OR* supplement title |

## 2. Canonical Mathematical Symbols (Strict 1-to-1 Bijection)

| Symbol | Exact Mathematical / Operational Meaning | Scope |
| :--- | :--- | :--- |
| $\mathcal{X} \subset \mathbb{Z}^d$ | Finite $d$-dimensional discrete decision space (design $x \in \mathcal{X}$) | Sec. 3 |
| $\mu_1(x), \mu_2(x)$ | Unknown true expected bi-objective performance measures to minimize | Sec. 3 |
| $G(x, \xi), \tau, \alpha$ | Random constraint response, physical threshold $\tau$, physical exceedance limit $\alpha \in (0,1)$ ($\alpha = 0.05$) | Sec. 3 |
| $n_{\mathrm{eval}} \le N$ | Cumulative simulation evaluation calls spent prior to a checkpoint (history $\mathcal{H}_{n_{\mathrm{eval}}}$) | Sec. 3, 6 |
| $t = (t_1, t_2)$ | Objective-space target point inside $\bigcup_{i \in S} R_i \subseteq (-\infty, 1]^2$ | Sec. 3–5, EC |
| $\mathcal{A} = \{1, \dots, n\}$ | Paid evaluation archive of $n$ distinct observed designs (indices $i, j, k, l$) | Sec. 3 |
| $\eta$ | Common individual rectangle area ($0.24$) in Prop.~\ref{prop:coupled_impossibility} and Cor.~\ref{cor:vanishing_corr} | Sec. 4, EC |
| $\nu = |C(t)|$ | Pointwise cover multiplicity in Theorem~\ref{thm:coverage_uniqueness} proof | EC A |
| $d_u^W, d_u^{L_2}$ | Exact optimal portfolio value after deleting site $u$ (under $W$ and $L_2$, respectively) | Sec. 5 |
| $f_i = (x_i, y_i) \in \mathbb{R}^2$ | Normalized objective vector of design $i$ relative to reference corner $r^{\mathrm{ref}} = (1, 1)$ | Sec. 3 |
| $R_i = [x_i, 1] \times [y_i, 1]$ | Normalized dominated rectangle of design $i$ (empty if $x_i \ge 1$ or $y_i \ge 1$) | Sec. 3 |
| $F_i \in \{0, 1\}$ | Realized binary feasibility indicator of design $i$ ($F_i = \mathbf{1}\{\Pr_\xi(G(x_i,\xi) > \tau) \le \alpha\}$) | Sec. 3 |
| $p_i = \Pr(F_i = 1) \in [0, 1]$ | Posterior marginal feasibility probability of design $i$ | Sec. 3 |
| $\beta \in (0, 1]$ | Portfolio risk-tolerance parameter (benchmark $\beta = 0.25$) | Sec. 3 |
| $c = 1 - \beta,\ \lambda = c / \beta$ | Eligibility probability threshold ($c = 0.75$) and failed-area penalty price ($\lambda = 3$) | Sec. 3 |
| $q_i = (p_i - c) / \beta$ | Signed single-site coverage density of design $i$ ($q_i \ge 0 \iff p_i \ge c$) | Sec. 3 |
| $S \subseteq \mathcal{A}$ | Recommended portfolio (strict antichain in $(x, y)$: $x_{i_1} < \dots < x_{i_s}$ and $y_{i_1} > \dots > y_{i_s}$) | Sec. 3 |
| $\mathcal{S}(\mathcal{A})$ | Family of strict $(x, y)$-antichains over eligible designs $\{i \in \mathcal{A} : p_i \ge c,\ x_i < 1,\ y_i < 1\}$ (including $\emptyset$) | Sec. 3 |
| $H(S), H_+(S)$ | Total union hypervolume $|\bigcup_{i\in S} R_i|$ and feasible union hypervolume $|\bigcup_{i\in S:\, F_i=1} R_i|$ | Sec. 3–4 |
| $B_1(S), B_{\ge 2}(S)$ | Singly covered failed area and multiply covered ($\ge 2$ covers, all infeasible) failed area | Sec. 4 |
| $U_{\mathrm{excl}}(S)$ | Realized exclusive-area risk-penalized utility $H_+(S) - \lambda B_1(S)$ | Sec. 3–4 |
| $U_{\mathrm{cov}}(S)$ | Realized single-charge coverage utility $H_+(S) - \lambda(H(S) - H_+(S)) = (H_+(S) - cH(S))/\beta$ | Sec. 4–5 |
| $I, E$ | Overlap area $|R_1 \cap R_2|$ and exclusive area $|R_1 \triangle R_2|$ of a strict pair | Sec. 4 |
| $J$ | Eligibility-threshold payoff jump $J = \lambda I (1 - p_2)$ | Sec. 4 |
| $\Phi, \phi$ | Standard normal CDF and PDF | Sec. 4 |
| $Z = (Z_1, Z_2, Z_3)$ | Standard normal innovation vector (two objective innovations, one shared crossing innovation) | Sec. 4 |
| $\rho_{jb}, r_{ij}, a_i = \rho_{jb} r_{ij}$ | Own crossing loading for action $(j, b)$, latent crossing-margin correlation, and paid-site loading | Sec. 4 |
| $K(p, \rho, c), T(p, \rho, c)$ | Expected positive threshold excess $\mathbb{E}[(P' - c)_+]$ and admission probability $\Pr(P' \ge c)$ | Sec. 4 |
| $\gamma_k$ | Multiplicity-$k$ failed-coverage penalty in the First-Discount Uniqueness Theorem ($\gamma_1 = \lambda$) | Sec. 5 |
| $W(S), W^*(p)$ | Sharp marginal worst-case coverage value $\int_{\bigcup R_i} \max_{i\in S: t\in R_i} q_i\,dt$ and optimal value over $\mathcal{S}(\mathcal{A})$ | Sec. 5 |
| $N(S), d(S)$ | Neutral two-witness strip score and truncation gap $d(S) = W(S) - N(S) \ge 0$ | Sec. 3, 6 |
| $g_R(a \mid s), e_a$ | Expected per-call gain for action $a = (j, b)$ under rule $R$, and single-site truncation bound | Sec. 4–6 |
| $L_2(S), L_2^*(p)$ | Conservative last-two-witness strip score and its optimum over $\mathcal{S}(p)$ | Sec. 3, 5 |
| $\mathrm{HV}_3(\cdot, (1,1,1))$ | Three-dimensional dominated hypervolume relative to $(1,1,1)$ | Sec. 5 |
| $m$ | Number of eligible in-box sites in sorted archive ($1, \dots, m$, with sentinels $0 = (-\infty, 1)$ and $m+1 = (1, -\infty)$) | Sec. 5 |
| $a \prec b$ | Strict northeast-southeast antichain order: $x_a < x_b$ and $y_a > y_b$ | Sec. 5 |
| $w_{akb}$ | Pivot coverage contribution $q_k (x_b - x_k)(y_a - y_k)$ for $a \prec k \prec b$ | Sec. 5 |
| $D(a, b), E(a, b)$ | Inside optimal value on open interval $(a, b)$ and outside optimal value leaving $(a, b)$ empty | Sec. 5 |
| $d_u^W, d_u^{L_2}$ | Exact optimal portfolio value after deleting site $u$ (under $W$ and $L_2$, respectively) | Sec. 5 |
| $V_{\neg(i \land j)}, P_{ij}$ | Exact value forbidding joint inclusion $\max(d_i, d_j)$ and incremental pair value $V - \max(d_i, d_j)$ | Sec. 5–6 |
| $b$ | Batch replication count of a candidate action $(j, b)$ | Sec. 4, 6 |
| $N$ | Total simulation evaluation budget ($N \in \{300, 500, 800\}$) | Sec. 6 |
| $L_G, L_T, L_{\mathrm{mix}}$ | Cumulative prequential negative log-likelihoods of Gaussian, tilted, and aggregated crossing experts | Sec. 6, EC |

## 3. Strict Notation Guards (Zero Collisions!)
- **Never reuse** $r$ for BOTH correlation and deleted index in the same section: use $\eta_{ij}$ or $r_{ij}$ with explicit index for correlation in Sec. 4 (and $\varepsilon$ or $\delta$ for small-parameter sequences? Better: use $\kappa$ or $r$ ONLY for correlation in Sec. 4, and use $u$ or $v$ for the deleted index in Sec. 5 — wait: using **$u$** for deleted site index $d_u^W$ in Sec. 5 and **$r_{ij}$** / **$r$** exclusively for correlation in Sec. 4 eliminates even cross-section collision! Let's enforce: **$r$ / $r_{ij}$ = correlation ONLY**, **$u \in \{1,\dots,m\}$ = deleted site index ONLY**, **$r^{\mathrm{ref}} = (1,1)$ = reference point ONLY** (`u` never used for uniform random variable — use **$U \sim \mathrm{Unif}(0,1)$** for common uniform variable!). Zero collisions across all 60+ pages!).
- **Never use** `\texttt{}` for method names — write `SHetKG`, `BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`, `hetGP-cParEGO`, `SK-MOO-MOCBA`, `mean-Pareto` in plain roman font!
