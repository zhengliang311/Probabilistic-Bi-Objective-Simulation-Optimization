# 71b49b0 独立理论与算法对应审阅

审阅范围：只读比较 `7cf4bf9` 至 `71b49b0` 的新理论表述及对应 `surrogate.py`、`optimizer.py`、`acquisition.py`；同时读取本轮突破方案与修订说明。未运行测试、数值分析或仿真。以下行号均指 `71b49b0` 当前文件；`paper/` 路径均在 `s_hetmoo_2026/paper/or_v4_20261124/` 下。外部文献真实性、结果统计与运行账目由其他独立审阅部分负责。

## 总体判断

本轮有实质且合理的改进，不应回滚为旧方法：后池化尺度校准真正解决了先校准后收缩导致的总量下降；singleton-only 辅助模型切断了原来的直接响应复用；均值先更新使后续方差融合读到当前长度的数据；动态终端候选与预算回流也有明确的有限预算动机。

目前不能认定“理论定理与代码 100% 闭合”。主要问题不是全部定理推导错误，而是新叙述把**条件恒等式、辅助模型下的统计性质和实际算法的工作近似**合并成了软件保证。最小修复以准确的理论—算法对应说明为主，无须为此追求整个自适应算法的新渐近理论，也无须重跑全部实验。

## 1. 可以明确保留的数学结构

1. **后池化 Total-SSE 恒等式成立。** `ec_appendix_b_proofs.tex:63–78` 的代数式正确。记 `T=Σ SSE_i>0`、`D=Σν_i exp(tildeη_i)`，则乘以 `exp(δ)=T/D` 后总量恰等于 T。该恒等式不要求拟合方向无偏，也不要求 Gaussian；即使访问路径自适应，给定已实现数据的代数等式仍成立。固定设计与固定计数时 `E[SSE_i]=ν_iσ_i²` 也正确。代码 `surrogate.py:807–829` 确实在池化后计算平移，`:178–202` 确实在池化后应用平移。最终裁剪不激活且尺度下界不激活时，代码对应清楚。
2. **原有辅助理论主体可保留。** EC B `15–52` 的固定计数 Gaussian 纯误差 cumulant、条件下的 r=3 复制效率、非中心卡方残差偏差；`85–102` 的固定 H/K/Λ/D 下完整 UK LOO 与 rank-one 恒等式；`138–155` 的固定 n 二项否决判别；`165–174` 的条件可行 HV 分解，主要推导均正确。不能把这些正确结果说成被新版本推翻。
3. **独立方向构造是实质改善。** `surrogate.py:377–546` 的函数确实只接受和使用 S 的坐标、响应、公开字典；`:629–631` 仅传 S 的数组。这比旧版先使用 R∪S 选方向再回投 R 更清楚，值得作为方法亮点保留。
4. **Cauchy–Schwarz 辅助不等式正确。** 对确定的 `0≤w≤1` 和具有真实方差 `v_A,v_B` 的随机误差 A、B，`Var((1-w)A+wB)≤(1-w)v_A+w v_B`。无需假定 A、B 独立。问题在于把它直接等同于当前实现的后验/经验混合尺度，见第 3 节。
5. **r=3 的结果应保留为条件选择依据。** 主文 `main_sec1_to_4.tex:170–177` 与 EC B `31–40` 都清楚给出最小空间覆盖条件 `3m_min≤N_pe<4m_min`。其目标是平均 log-variance target 的噪声效率，而不是最终 HV 的普遍最优性。无需删除该结果。

## 2. S→R：无直接响应复用，不等于整个自适应过程的独立检验

**位置：**主文 `main_sec1_to_4.tex:196,207,211–220,294`；EC B `61,74,80,181–182`；实现 `surrogate.py:552,603–620,626–656`。

固定设计、预定计数、S/R 独立、未调节 pure-error targets、确定权重以及投影加权方差非零时，EC B(ii) 的零条件均值证明是正确的。实际运行则有两个区别：

- R/S 分别由当前 `n_arr>=2` / `n_arr==1` 确定，设计位置和是否获得重复评价受到既有响应影响；“使用独立随机数”不使这个**选择后的分组**独立。固定数组后改变 R 不改变辅助函数输出，证明的是函数的数据依赖，不能证明随机分组后的统计独立。
- 代码检验用 `w_targets_pe`、`weights_pe_mat`，即共同 quiet-scale 调节、近零 SSE 替换及随机降权后的目标；不是命题所用的未调节 log-χ² target 和确定权重。即使改用未调节 targets，log-χ² 也并非正态，经典 F 参考分布和数据选择后的 Bonferroni 不能自动成为精确 Type-I 控制。

为何缺失条件实质重要：若先观察独立标准正态 Y₁，再仅在 `Y₁>c>0` 时重复得到独立 Y₂，则入选组的 `S²=(Y₁−Y₂)²/2` 满足 `E[S² | Y₁>c]=1+cφ(c)/(2[1−Φ(c)])>1`。独立的新随机数并未恢复固定样本纯误差分布。这里是说明适应性条件不可省略，不是声称项目采用这个具体筛选规则。

**最小修复：**保留 S-only 方向拟合与固定样本命题；称为“response-disjoint directional screening”，把“zero-leakage null invariance holds identically in software”改成“fixed-design reference property; direct response reuse is eliminated in implementation”。主文 scope 与 EC B181–182 合并写清该区别；无需改算法或新增实验。若确实坚持正式 5% Type-I 保证，才需要另行构造预定/独立保留样本或有效序贯检验，这不是本次有限修订的必需路线。

## 3. Cauchy–Schwarz：辅助界不能直接认证实际混合后验

**位置：**主文 `main_sec1_to_4.tex:239–255,294`；EC A `108–115`；EC B `104–120,181`；`optimizer.py:126–161`；摘要主文件 `:38`、结论 `:164`。

实现把 UK **条件后验方差**与 `s2_within_mod/n` 的经验代入值混合，使用由自适应 n 决定的 w，并在均值上实行 `max(mu_UK,blend)`。这些量不等同于 C–S 定理要求的两个随机估计误差的真实方差；证明也没有覆盖这个非线性 max 估计器。

一个直接的条件后验核对说明区别：给定当前数据 D，若 `μ|D ~ N(m,v)`，m 和样本均值均是已知常数，则任意线性点估计 b 的条件误差方差都是 `Var(b−μ|D)=v`，其条件 MSE 为 `v+(b−m)²`。因此不能仅由“样本均值还带有 σ²/n 噪声”再混一次就推导新的严格后验界；经验调节方差也可能小于 v。新线性尺度比旧平方权重尺度更大，这是可靠的代数事实，但“更大”并不等于“经证明覆盖真实误差”。

另外 EC B111 的“whenever surrogate underestimates local risk 即收敛至真实均值/方差”没有明确 n→∞、w→1、样本一致性和 surrogate 的逐分量条件，证明只证明 max 的逐点顺序。总体 chance margin 被低估，并不意味着均值和方差两分量同时低估；某一分量被 surrogate 高估时 max 会保留该高估。此句宜删或改成带明确逐分量极限条件的简短观察，不应当成已证一致性。

**最小修复：**保留 C–S 不等式作为使用线性权重而非独立平方权重的动机；将实际量称为“correlation-aware working uncertainty scale”，单边均值/方差修正称为“one-sided empirical safeguard”。对固定 `q≥0`，均值和标准差的逐点下界确实保证 plug-in margin 不低于原 surrogate margin；它不自动保证整个改变了 v_mu/v_eta 的 Gauss–Hermite feasibility score 单调，也不构成概率覆盖保证。无需重跑；若要声称正式校准概率，才需要另一个统计构造。

## 4. 非正态尾校准又被写回了 conformal 保证

**位置：**主文 `main_sec1_to_4.tex:31,65,234–237`；EC B `157–162`；`surrogate.py:1075–1112`。

新稿称“distribution-free finite-sample tail calibration”和“conformal quantile”。实现却在 `surrogate.py:1091–1094` 明确说明自适应样本、LOO 依赖、gating/clipping 不支持 conformal claim；仍使用 `np.quantile` 插值，并有残差选择、标准化、skew/Bowley 判定与 `[z,z+0.38]` 截断。EC DKW 引理明确要求 i.i.d. errors 和统一残差扰动界，这些前提尚未为实际残差建立。

**最小修复：**恢复专业且积极的“empirical standardized-residual tail calibration”“finite-sample-adjusted empirical quantile”，保留 DKW 为有明确假设的参考界。不是否定经验校准效果，也不需要额外实验来更名。

同处两项公式口径应一并准确化：

- 主文 `:96` 的“heavy-tailed 或 right-skewed ⇒ q(x)>z_(1−α)”不普遍成立。可以改成“may exceed”，并单独给项目 exponential benchmark 的具体分位数。一个解析反例是小概率大正跳跃加极小连续抖动：均值和方差被尾部主导，标准化 95% 分位数可为负，同时偏度为正。
- 主文 `:141` 从 Gaussian 边际分布直接写条件于 η 的 μ 分布不变，缺少均值—log-variance 后验独立/乘积近似条件。`:263` 的 EHVI×Pfeas 也用到 objective/constraint 工作分布分解；模型允许同次输出相关 (`:82`)。应明确采用 conditionally independent working beliefs，7-point GH 是数值近似，2D EHVI 的解析精确性是相对于该工作模型。无需重做算法。

## 5. “右删失”与“零斜率影响”不是当前零-SSE处理的统计性质

**位置：**主文 `main_sec1_to_4.tex:195`；EC A `49–54`；`surrogate.py:576–619`；修订说明 C4（第 34 行）。

SSE=0 是实际观察到的复制样本统计量，不是未知 log variance 超过一个已知右删失阈值的观测；代码也没有删失似然。尤其存在点质量时，若 Y 以概率 1−ε 等于 c、以概率 ε 等于 c+M，则“全部 n 次等于 c”的概率为 `(1−ε)^n`，但总体方差为 `ε(1−ε)M²`，可随 M 任意改变。因此 SSE=0 本身不提供正文所述的右删失界。

赋 `log(s_geom²)` 与权重 .15 是可以接受的**弱化零样本方差影响的正则化插补**。它减少旧 `log(.28*s_geom²)` 的人为低值，但仍进入加权回归，不能保证“never manufactures spurious negative slopes”或完全没有斜率影响。

**最小修复：**改成“clamping-aware regularized zero-SSE targets”或“neutral-scale imputation with reduced weight”；保留全部锚点进入 Total-SSE 的正面设计。无需改变实现或新增模拟。

## 6. 稀疏浓缩、r=3与最终可行集：应保持条件结论的对象

### 6.1 辅助 Lasso 与实际 eBIC+ridge 不是同一个估计器

主文 `main_sec1_to_4.tex:207,224–232` 用实际方差回归的同一 `hatγ` 符号，宣称建立“this construction”的高维浓缩，却未定义 Lasso。EC B125 正确定义的是固定锚点 Lasso；实际 `surrogate.py:738–766` 是加权 forward/backward eBIC 加 Bayesian ridge。

**修复：**主文明确这是 auxiliary fixed-anchor Lasso reference，使用独立符号并列出 estimator；保留 RE/稀疏条件，不宣称实际 stepwise/ridge 的一致性。全域 `sup_x` 还应把字典有界条件写成 `sup_x ||h(x)||∞≤B`，单独训练矩阵 `|H_ij|≤B` 不足以控制未访问 x。公开有限字典允许直接取该上界，不需实验。

Kish 有效样本量和 0.70 F 分母下界可保留为有限样本正则化选择；修订说明第35行将原始 innovation 的单位标准化关系直接当作拟合后残差关系，并援引一般 eBIC 一致性为当前自适应加权选择背书，依据不足。即使经典正确线性回归，拟合残差的 `E[w_i r_i²]` 一般是 `1−h_ii` 而非 1。实际 EB/选择后权重更不具该恒等式。不能把 CVR 接近零当作特征选择 Type-I 错误等于零。

### 6.2 r=3 是条件效率依据，不是本算法的普遍 HV 最优性

保留上述正确命题；将主文 `:163` 的“follows directly”与主文件 `:100` 的“directly corroborating”收敛到“motivates / supports the default under tested budgets”。实际固定核心 14/18/22 是有限预算设计，不能从 `s_v≤6` 单独推出任何样本量充分性或渐近一致性。该点只需精确叙述。

### 6.3 二项 veto 与动态确认不是物理可行性证书

主文 `main_sec1_to_4.tex:37,280` 的 certified / strongly verified 与 EC A119 的确认规则（n≥2、K=0、模型 P≥.99 等）属于操作性筛选。固定 n 二项命题是“不拒绝可行零假设的概率”和对远离边界备择的判别界，不是“通过即以95%可信度可行”。算法按不确定性决定重复与停止，且 `optimizer.py:228–255` 明确保留 singleton 与最低阈值/最小经验违约回退；若无 empirically clean 点，仍可返回一个有违约点。EC A124 只写 safest empirically clean fallback，不完整。

**修复：**统一称 screen / screening-qualified / terminal verification effort；准确补一行最低回退规则。保留动态刷新和固定支撑的实际改进，删“新晋 singleton 都会在结束前得到确认”的保证（尾步仍可探索、最终仍可返回 singleton）。HV 定理的误差界和 `B⊂D⊂{hatc≤−a}` 条件应保留，并明确它是解释损失来源的条件分解，不是实际 admission 已实现这些条件的证明。无需为此增加全局收敛理论或新仿真。

## 7. 建议的最小收束方式

一次性统一主文末尾 scope 与 EC B 的映射：

- **实现中直接成立：**明确条件下的后池化代数守恒；固定工作模型下 UK 线性代数；S-only 方向函数不直接读取 R；单边点估计的顺序关系。
- **辅助模型的条件性质：**固定样本 Gaussian pure-error、固定独立 S/R null、Lasso 浓缩、常权重真实方差 C–S、固定 n 二项判别、条件 HV 分解。
- **有限预算方法选择，由实验评价：**EB/零-SSE插补、Kish/eBIC/F参考分数、相关性启发的工作方差、经验尾校准、终端筛选与回退。

这能保留本轮合理机制与实际优势，消除“100%闭合”“exact independent calibration”“certification”的误称。本次审阅没有发现必须推倒重建全部理论或据此重跑全部数值结果的理由；是否有独立实现缺陷，需要结合代码审阅部分另行决定。
