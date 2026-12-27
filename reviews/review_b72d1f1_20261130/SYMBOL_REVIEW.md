# 主文与电子补充材料的符号、公式与简称专项复核

审阅对象：`b72d1f1` 导出的修订副本 `s_hetmoo_2026/paper/review_revision_b72d1f1_20261130`。本记录对应 2026-11-30 当前文本快照；不改变原生产稿、算法实现或实验记录。

## 1. 本次核验回答的问题

核验公式、文字和代码是否使用同一数学对象，以及读者在首次需要一个量时能否找到它的定义。发现歧义时修改相应数学段落；对已成立的恒等式保留其结论，对依赖固定输入的工作规则写清输入。此处统计用于完整阅读和修订定位，不代替数学证明或实现审查。

## 2. 统计口径与实测数量

| 项目 | 主文 | EC | 合计 |
|---|---:|---:|---:|
| 显示数学块（equation/align/方括号显示环境） | 21 | 55 | 76 |
| 显示块内公式标签 | 16 | 14 | 30 |
| 行内数学片段出现次数 | 882 | 2301 | 3183 |

EC 的 55 个显示数学块分布为：算法附录 20、证明附录 28、算例规格 3、补充表说明 4。多行 align 计作一个显示块；行内片段包括变量引用、数值和集合，不应称为 3,183 个独立数学公式。

原符号注册表有 **37 组、179 个顶层命名条目**（仅在花括号和括号外按逗号拆分）。这不是全文所有数学符号的自动去重总数：组内含带维数的向量表达、局部证明变量与新增参数也不全在旧表内。原“37 个零碰撞符号组”不得转述为“全文只有 37 个符号，且自动证明了一一对应”。本次按模型、算法和证明的作用域审阅，新增/遗漏项列在第 3 节，旧表逐组列在第 5 节。

显示公式扫描已排除 `\\[4pt]` 这类排版换行。原扫描器的方括号正则会误把其第二个反斜线当成显示数学起点，从标题一直吞到后续公式结尾；本记录用 `(?<!\\)\\\[` 的独立起点约束并先展开正文引用，避免漏计。没有运行旧生成器的 main()，也没有覆盖根目录的历史审计报告。

## 3. 实际补齐、去歧义与一致化的定义

| 数学对象 | 已落实的局部定义/修订 | 为什么需要 |
|---|---|---|
| $\vartheta_{\mathrm{ARD},k}$ | ARD 对数信号方差与对数长度尺度向量 | 与方差回归系数 $\theta_k$ 分开；同时与公共几何类型 $\vartheta_{\mathrm{dom}}$ 区分。 |
| $\boldsymbol r_k\in\mathbb R^m$ | 初始加权岭趋势的残差向量 | 不再与复制索引/复制数 $r$ 混用。 |
| $W_k,\beta_{0,k},\mathcal L_k$ | 初始截断逆噪声权重、初始趋势系数、实际残差负对数似然与长度尺度惩罚 | 准确描述 ARD 优化所用目标，而非声称每步积分掉趋势。 |
| $K_k$ | 保持原有 $K_{f,k}+D_k$ 定义 | 新目标沿用同一协方差符号，未引入第二个同义矩阵。 |
| $k_g,d_k$ | 保留的图特征向量数量、包含截距与交互项的趋势系数总数 | 原来在公式下标/维数中出现，现给出就近数学意义。 |
| $H_{v,t},I$ | 已选设计的方差字典行矩阵、相应维数单位阵 | 使初始化杠杆式可直接读取。 |
| $N_1,N_2,N_3,\pi_1,\pi_3$ | 初始化、搜索、确认预算及相应比例 | 在主算法输入处写清比例对应的阶段。 |
| $\theta,\hat\theta^{\mathrm{Lasso}},s_v^*,\delta$ | 辅助稀疏表示、Lasso 估计量、非零系数上限、失败概率 | Theorem 1 首处明确统计对象，不与实际 eBIC–ridge 算法等同。 |
| $h_{v,k}(x)$ | 方差选中基函数加截距的向量 | 明确通道依赖；解释 $\hat\eta_{\mathrm{het},k}=h_{v,k}^\top\hat\theta_k$。 |
| $s_{\mathrm{geom},k}^2$ | 非零变化 anchor 的截断样本方差几何均值，无此 anchor 时用 pooled 方差 | 与代码的初始纯误差中性目标一致。 |
| $s_{\mathrm{geom},k,\mathrm{fus}}^2$ | 残差融合所用、样本方差大于 $10^{-11}$ 的 anchor 几何均值 | 代码两处使用的 anchor 子集不同，不能用同一未加说明的统计量。 |
| $c_{\chi^2_{1,\mathrm{eb}}}$ | $\psi(0.575)-\log(0.575)$ | 原式首次出现但缺明确取值，现与融合目标的实现对应。 |
| $v_{\mathrm{spatial},i},v_{\mathrm{pe},i},v_{\mathrm{comb},i}$ | 空间 log-variance 不确定性、固定次数高斯纯误差 log-variance 采样方差、工作精度组合 | 不再把组合量称为精确共轭后验，也不把 trigamma 称为 Fisher 逆信息。 |
| $\pi_{\mathrm{pe},i}$ | $n_i\ge2$ 时为 trigamma 倒数，$n_i=1$ 时为零 | 消除单复制情形在文字公式里直接调用 $\psi_1(0)$ 的歧义。 |
| $p_{\mathrm{raw}},p_{\mathrm{adj}},F_k$ | $F$ 参考分布尾量与维数调整后的工作收缩分数 | 明确由选特征、ridge 与残差截断共同形成，不声称严格多重检验错误率控制。 |

这些是正文数学定义修订，不涉及算法参数调整。UK 后验、LOO、秩一更新、纯误差 cumulant、聚合 SSE 恒等式仍保留原有有效结论。主文和 EC 的共用符号继承主文定义；局部证明中的辅助变量具有明确局部作用域，例如不等式证明中的 A、B，不要求全稿禁用所有重复字母。

## 4. 简称首用检查与人工判读

旧清单注册 **55 个简称**。按主文→EC 的阅读顺序扫描，当前仅 2 个自动提示：MLE 与 SSE。它们均属于表达合法但正则不兼容：

- EC 已有 “maximum likelihood estimation, MLE”；扫描器只接受紧接圆括号的形式。
- 主文已改为 “within-design sum of squared deviations (SSE)”；扫描器错误要求圆括号里出现 `\mathrm{SSE}`，不接受普通文字 SSE。

实际缺失或过晚的 ARD、UK、LOO、HV、DKW 已在数学正文首处补齐；CAISO、OOS、POSLS-KG 由主编修订同步处理，当前扫描已通过。这支持“55 个注册简称人工复核通过”，不等同于自动证明全文无任何其他简称。S-HetMOO、基线专名及软件名需按其专名定义读取，不能靠全大写词形自动判成未展开数学简称。

## 5. 原注册表的逐组复核索引

下表保留原 37 组目录用于定位；“工作精度”等内容以新正文和第 3 节为准。下标 k 表示响应通道，i 表示设计，r 表示复制；帽号表示估计量，波浪号表示中间或修正量，空间/纯误差/组合下标按各自定义区分。

| 组 | 命名条目数 | 符号组 | 主要数学/物理角色 |
|---:|---:|---|---|
| 1 | 4 | $\mathcal{X}, d, x_{L,j}, x_{U,j}$ | Finite $d$-dimensional integer lattice and integer coordinate bounds ($j=1,\dots,d$) |
| 2 | 1 | $\iota \in \{1,\dots,24\}$ | Operating hour index in 24-hour operational simulators |
| 3 | 1 | $\xi$ | Independent simulation random stream driving one replication |
| 4 | 4 | $Y_k(x,\xi), \mu_k(x), \sigma_k^2(x), \eta_k(x)$ | Channel-$k$ response ($k\in\{1,2,3\}$), true mean, variance, and log-variance $\log\sigma_k^2(x)$ |
| 5 | 1 | $\varepsilon_k(x,\xi)$ | Zero-mean unit-variance standardized simulation innovation |
| 6 | 3 | $\tau, \tau_W, g(\cdot)$ | Constraint threshold on $Y_3$, raw physical threshold, strictly increasing transform |
| 7 | 5 | $\alpha, p(x), \mathcal{F}^*, \mathcal{P}^*, \widehat{\mathcal{P}}$ | Risk level ($0.05$), violation prob., feasible set, true Pareto set, returned Pareto set |
| 8 | 5 | $q(x), \hat{q}_{1-\alpha}, z_{1-\alpha}, c(x), \hat{c}(x)$ | True/calibrated/Gaussian $(1-\alpha)$-quantiles and true/estimated chance margin |
| 9 | 1 | $\Phi(\cdot)$ | Standard normal cumulative distribution function |
| 10 | 5 | $\vartheta_{\mathrm{dom}}, \phi_{j,1..3}, \varphi_v(x)\in\mathbb{R}^{d_v}, \varphi_\mu(x)\in\mathbb{R}^{d_\mu}, A_G$ | Public domain geometry, orthonormal polynomials, variance/mean dictionaries, graph adjacency |
| 11 | 5 | $\mathcal{D}_t, m, n_i, r, \nu_i$ | Archive at step $t$, unique designs, replication count, within-design rep index, df $n_i-1$ |
| 12 | 2 | $\bar{Y}_{k,i}, \mathrm{SSE}_{k,i}$ | Sample mean and within-design sum of squared deviations |
| 13 | 4 | $H_k\in\mathbb{R}^{m\times d_k}, h_k(x), \beta_k, \Lambda_{\mu,k}$ | Mean trend matrix, trend vector, trend coefficients, positive-definite trend prior precision |
| 14 | 4 | $\mathcal{A}_{\mathrm{search}}, \mathcal{Z}_k, \tilde{x}_k(x), d_{\mathrm{sub}}$ | Union search subspace, decoupled per-channel mean subspace, projected vector, cap ($8$) |
| 15 | 4 | $K_{f,k}, k_{f,k}(x), \varsigma_k^2, \boldsymbol{\ell}_k$ | Per-channel ARD Mat\'ern-5/2 covariance, signal variance, per-dimension lengthscale vector |
| 16 | 4 | $D_k, d_{k,i}, d_{\min}, \epsilon_{\mathrm{reg}}$ | Working diagonal noise matrix, entries $\max(\hat\sigma_k^2/n_i,d_{\min})+\epsilon_{\mathrm{reg}}$ |
| 17 | 4 | $K_k, M_k, Q_k, u_k(x)$ | Marginal covariance $K_{f,k}+D_k$, trend precision, full-UK precision, trend residual |
| 18 | 4 | $\hat{\mu}_k(x), \hat{v}_{\mu,k}(x), \hat{\eta}_k(x), \hat{v}_{\eta,k}(x)$ | Posterior mean/variance of $\mu_k$ and log-variance $\eta_k$ |
| 19 | 4 | $\zeta_a^{\mathrm{GH}}, \omega_a^{\mathrm{GH}}, \widehat{P}_{\mathrm{feas}}(x), \widehat{P}_{\mathrm{hyb}}(x)$ | 7-point Gauss--Hermite nodes/weights ($a=1,\dots,7$) and working feasibility probabilities |
| 20 | 7 | $N, N_1, N_2, N_3, \pi_1, \pi_3, N_{1,\max}$ | Total budget, Stage-1/2/3 budgets, fractions ($0.17, 0.10$), Stage-1 cap ($110$) |
| 21 | 7 | $\mathcal{R}, \mathcal{S}, m_0, m_{\mathrm{pe}}, m_{\mathrm{sc}}, r_0, r_0^\star$ | Replicated/single-rep sets, Stage-1 counts, core replication count ($r_0=r_0^\star=3$) |
| 22 | 3 | $\mathcal{L}_0, L_{\mathrm{lev},t}(x), \lambda_0$ | Stratified LHD pool ($1{,}600$), ridge leverage score, leverage penalty ($0.25$) |
| 23 | 7 | $\psi(\cdot), \psi_1(\cdot), \Gamma(\cdot), \phi(r), B_{\mathrm{pe}}, m_r, m_3$ | Digamma/trigamma/Gamma functions, efficiency factor, pure-error budget cap, anchor count |
| 24 | 5 | $\kappa_{\mathrm{sub},\nu}^2, \beta_{\mathrm{sub},\nu}, \delta_{\mathrm{nc}}, c_{\mathrm{res}}, B_{\mathrm{nc}}(\delta_{\mathrm{nc}})$ | Log-Gamma sub-exponential pair, noncentrality parameter, residual bias shift and function |
| 25 | 7 | $y_{v,k,i}, \tilde{\omega}_{k,i}, \omega_{k,i}, c_{\mathrm{cap}}, \alpha_{\mathrm{prior}}, w_{\mathrm{tie}}, \mathcal{C}_k$ | Moderated log-variance targets, raw/capped precision weights, prior quantile ($0.15$), tie weight/set |
| 26 | 6 | $\hat{d}_{v,k,i}, \hat{s}_{\mathrm{proj},k}, M_{\mathrm{cal},k}, \kappa_{\mathrm{cal},k}, v_{\mathrm{epi},k,j}, \pi_{\mathrm{rel},k,j}$ | Disjoint $\mathcal{S}\to\mathcal{R}$ direction/slope, anchor calibration ratio/trust, LOO epistemic var/ratio |
| 27 | 8 | $\widehat{\mathcal{J}}_{v,k}, \theta_k, \Sigma_{\theta,k}, n_{\mathrm{eff}}, c_{\mathrm{eBIC}}, d_{\mathrm{eff}}, \rho_k, \delta_{\mathrm{post},k}$ | Selected variance support, ridge posterior, Kish $n_{\mathrm{eff}}$, eBIC const, dimension-based shrinkage factor, shrinkage, Total-SSE shift |
| 28 | 5 | $B_\psi, \mathcal{J}_v^*, s_v^*, \kappa_{\mathrm{RE}}, \lambda_{\mathrm{Lasso}}$ | Dictionary bound, true support/sparsity, restricted-eigenvalue constant, Lasso penalty |
| 29 | 5 | $R_{\mathrm{TR}}, \Delta_{\mathrm{TR},j_{\mathrm{TR}}}, \mathcal{P}_t, \alpha_{\mathrm{cEHVI}}, \alpha_{\mathrm{rep}}$ | Trust regions ($4$), radii, predicted frontier, exploration/replication scores |
| 30 | 8 | $S_{\mathrm{front},i}, \Delta\mathrm{HV}_i, \mathcal{H}_{\mathrm{bin},i}, u_{\mu,i}, u_{\eta,i}, \omega_{\mathrm{var}}, I_i, d_{\mathrm{pool}}$ | Frontier stake, marginal HV, normalized binary entropy, mean/var info gains, blend weight, damping |
| 31 | 7 | $e_{-i,k},v_{-i,k}^{\mathrm{LOO}},V_k,\delta_{k,i},v_{\mathrm{pe},i},v_{\mathrm{spatial},i},v_{\mathrm{comb},i}$ | LOO 残差/观测预测方差、潜在后验协方差、噪声变化与三种不同 log-variance 方差；原表 v_post 已撤去。 |
| 32 | 5 | $\varrho_q, f_{\min}, a_\delta, \tilde{\varepsilon}_i, \Delta_{\tilde{\varepsilon}}$ | DKW neighborhood radius, density lower bound, CDF radius, perturbed residuals and error bound |
| 33 | 6 | $w_{\mathrm{hyb},i}, \tilde{s}_{3,i}^2, \mu_{3,i}^{\mathrm{hyb}}, \sigma_{3,i}^{2,\mathrm{hyb}}, v_{\mu,3,i}^{\mathrm{hyb}}, v_{\eta,3,i}^{\mathrm{hyb}}$ | Conservative safeguard blend weight ($n_i\ge 2$), moderated local variance, hybrid moments |
| 34 | 6 | $E_i, E^\star(n), \mathcal{E}_i, \mathcal{A}_{\mathrm{exc}}, p_{\mathrm{screen}}, D_{\mathrm{KL}}$ | Physical exceedance count, max admitted count, screen indicator/set, screen level ($0.30$), binary KL |
| 35 | 8 | $K_{\mathrm{fin}}, \mathcal{A}_{t_3}, \mathcal{V}_{\mathrm{excl}}, \gamma_{\mathrm{term}}, \varepsilon_{\mathrm{tie}}, \phi_{\mathrm{rep}}, \alpha_{\mathrm{conf}}, L_{\mathrm{feas},i}$ | Finalist cap ($12$), active/excluded sets, admission threshold ($0.72$), tie tol, Stage-3 priority & log-feas |
| 36 | 9 | $\mathcal{U}_{\mathrm{vis}}, \mathcal{I}, \mathcal{I}_{\mathrm{vis}}, \mathcal{C}_{\mathrm{adm}}, a_{\mathrm{buf}}, \delta_{\mathrm{sel}}, \epsilon_c, \epsilon_k, L_{\mathrm{HV}}$ | Visited set, safe/visited interior, admitted set, margin buffer, selection gap, error envelopes |
| 37 | 6 | $\Upsilon_{\mathrm{day}}, W_{90}, G_{\mathrm{grid},\iota}, \hat{\mu}_k^{\mathrm{OOS}}(x), \hat{p}_{\mathrm{OOS}}(x), p_{\max}^{(s)}$ | ED surge multiplier, 90th-pct wait, hourly feeder import, OOS estimates, run-max exceedance ($s=1..20$) |

注：第 31 组已按新正文以三个有明确物理含义的方差量替换旧“共轭方差”项，因此本修订目录在该组比原 179 条目录多一项；第 3 节补充的是额外审核项，未据此宣称一个语义上完备的自动符号总数。

## 6. 显示公式完整位置目录

| 文件 | 行号 | 标签（无标签者为证明或定义展示） |
|---|---:|---|
| `main_sec1_to_4.tex` | 62 | `eq:problem` |
| `main_sec1_to_4.tex` | 72 | `eq:loc_scale` |
| `main_sec1_to_4.tex` | 83 | `eq:chance_margin` |
| `main_sec1_to_4.tex` | 106 | `eq:uk_model` |
| `main_sec1_to_4.tex` | 118 | `eq:uk_precision` |
| `main_sec1_to_4.tex` | 123 | `eq:uk_mean, eq:uk_var` |
| `main_sec1_to_4.tex` | 137 | `eq:gh_pfeas` |
| `main_sec1_to_4.tex` | 191 | `—` |
| `main_sec1_to_4.tex` | 214 | `—` |
| `main_sec1_to_4.tex` | 226 | `eq:post_sse` |
| `main_sec1_to_4.tex` | 248 | `—` |
| `main_sec1_to_4.tex` | 261 | `eq:explore_score` |
| `main_sec1_to_4.tex` | 266 | `eq:replicate_score` |
| `main_sec1_to_4.tex` | 280 | `—` |
| `main_sec1_to_4.tex` | 286 | `eq:uk_rank1` |
| `main_sec1_to_4.tex` | 291 | `—` |
| `main_sec1_to_4.tex` | 303 | `—` |
| `main_sec1_to_4.tex` | 312 | `eq:hyb_mu, eq:hyb_sig, eq:hyb_var` |
| `main_sec1_to_4.tex` | 328 | `—` |
| `main_sec1_to_4.tex` | 333 | `—` |
| `main_sec1_to_4.tex` | 342 | `eq:hv_decomp` |
| `ec_appendix_a_algorithms.tex` | 18 | `—` |
| `ec_appendix_a_algorithms.tex` | 38 | `—` |
| `ec_appendix_a_algorithms.tex` | 43 | `—` |
| `ec_appendix_a_algorithms.tex` | 50 | `—` |
| `ec_appendix_a_algorithms.tex` | 58 | `—` |
| `ec_appendix_a_algorithms.tex` | 66 | `ec:eq:epi_filter` |
| `ec_appendix_a_algorithms.tex` | 80 | `—` |
| `ec_appendix_a_algorithms.tex` | 87 | `ec:eq:eta_working_var` |
| `ec_appendix_a_algorithms.tex` | 125 | `—` |
| `ec_appendix_a_algorithms.tex` | 130 | `ec:eq:ard_objective` |
| `ec_appendix_a_algorithms.tex` | 140 | `ec:eq:gh_working` |
| `ec_appendix_a_algorithms.tex` | 151 | `ec:eq:rep_candidates` |
| `ec_appendix_a_algorithms.tex` | 160 | `ec:eq:rep_score` |
| `ec_appendix_a_algorithms.tex` | 185 | `—` |
| `ec_appendix_a_algorithms.tex` | 208 | `ec:eq:empty_return` |
| `ec_appendix_a_algorithms.tex` | 217 | `—` |
| `ec_appendix_a_algorithms.tex` | 224 | `ec:eq:hybrid_var_eta` |
| `ec_appendix_a_algorithms.tex` | 232 | `ec:eq:hybrid_objectives` |
| `ec_appendix_a_algorithms.tex` | 240 | `ec:eq:confirmation_se` |
| `ec_appendix_a_algorithms.tex` | 248 | `ec:eq:confirmation_priority` |
| `ec_appendix_b_proofs.tex` | 13 | `—` |
| `ec_appendix_b_proofs.tex` | 23 | `—` |
| `ec_appendix_b_proofs.tex` | 38 | `—` |
| `ec_appendix_b_proofs.tex` | 46 | `—` |
| `ec_appendix_b_proofs.tex` | 52 | `—` |
| `ec_appendix_b_proofs.tex` | 62 | `—` |
| `ec_appendix_b_proofs.tex` | 74 | `—` |
| `ec_appendix_b_proofs.tex` | 78 | `—` |
| `ec_appendix_b_proofs.tex` | 85 | `—` |
| `ec_appendix_b_proofs.tex` | 94 | `—` |
| `ec_appendix_b_proofs.tex` | 98 | `—` |
| `ec_appendix_b_proofs.tex` | 108 | `—` |
| `ec_appendix_b_proofs.tex` | 112 | `—` |
| `ec_appendix_b_proofs.tex` | 116 | `—` |
| `ec_appendix_b_proofs.tex` | 122 | `—` |
| `ec_appendix_b_proofs.tex` | 126 | `—` |
| `ec_appendix_b_proofs.tex` | 135 | `—` |
| `ec_appendix_b_proofs.tex` | 139 | `—` |
| `ec_appendix_b_proofs.tex` | 143 | `—` |
| `ec_appendix_b_proofs.tex` | 147 | `—` |
| `ec_appendix_b_proofs.tex` | 151 | `—` |
| `ec_appendix_b_proofs.tex` | 160 | `—` |
| `ec_appendix_b_proofs.tex` | 166 | `—` |
| `ec_appendix_b_proofs.tex` | 172 | `—` |
| `ec_appendix_b_proofs.tex` | 181 | `—` |
| `ec_appendix_b_proofs.tex` | 185 | `—` |
| `ec_appendix_b_proofs.tex` | 189 | `—` |
| `ec_appendix_b_proofs.tex` | 194 | `—` |
| `ec_appendix_c_specs.tex` | 40 | `—` |
| `ec_appendix_c_specs.tex` | 44 | `—` |
| `ec_appendix_c_specs.tex` | 52 | `—` |
| `ec_appendix_c_tables.tex` | 7 | `ec:eq:hv_metric` |
| `ec_appendix_c_tables.tex` | 14 | `ec:eq:gd_metric` |
| `ec_appendix_c_tables.tex` | 18 | `ec:eq:igd_metric` |
| `ec_appendix_c_tables.tex` | 37 | `—` |

## 7. 交付与剩余动作

数学段已完成定义补齐、公式解释、证明小缺口修复及算法条目去除黑体段落标签。原标签保留，新增标签 `ec:eq:ard_objective` 对应实际 ARD 拟合目标。下一步为主编统一编译和版面检查；若后续只改 Intro、图注或实验叙述，应更新本文的片段出现次数，不需要重跑优化实验。

本记录与 `CORE_THEORY_REVIEW.md` 配套：前者回答可读性与符号对齐，后者给出理论/实现依据、已确认正确项与最小修订理由。

## 8. 完整语义目录的续补

已把原 37 组目录扩为独立 `SEMANTIC_SYMBOL_INVENTORY.md`：共 **382 个有明确范围的语义对象条目**，其中模型/算法/模拟器 216、局部证明及绑定变量 106、指标与统计汇报 30、标准算子/分布/记号 30。不是 382 个不同字形；索引实例和更新状态按同族处理，具体计数规则与边界见该文件。每条均列含义和当前源码代表位置。

新增修正包括：辅助 Lasso 明确以增广字典 φ_v⁺、d_v⁺=d_v+1、H_v⁺ 处理截距且惩罚全部参考系数；定义加权方向均值、标准坐标向量和 DKW 参考分位数；统一主文/EC HV reference 与 OOS 概率记法；将去重的“等价类”改为逐次邻域屏蔽。此为理论/符号对齐，不改变生产算法或要求重跑仿真。

最终文本统计已在本轮排版完成后刷新；只更新文本数量，未重做理论、代码或实验检查。
