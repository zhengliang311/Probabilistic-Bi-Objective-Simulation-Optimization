# OR-v10 算法与理论专项审阅

审阅对象：`b72d1f1`，与 `8b40d06` 的核心方法差异；日期：2026-11-30。源文件行号均指原始 `paper/or_v10_20261130` 和原始算法源码，不指后续修订副本。本专项只读代码、证明、测试和核验脚本；未执行本地数值计算、未重跑优化实验、未修改核心算法。

## 总体结论

分通道均值子空间、ARD Matérn-5/2 残差模型、纯误差锚点权重截断，以及从第二次观测开始的终端经验防护，均有可解释的统计或优化动机。解析核梯度、固定参数 UK 预测、留一设计点恒等式和秩一复制方差更新相互一致。未发现本专项所查新增实现中足以判定既有实验必须作废或全量重跑的错误。

需要修正的是若干**统计解释和实现定义**，其中最重要的是：当前终端精度相加规则不是已证明的共轭后验更新；ARD 实际优化的是固定初始趋势残差的惩罚似然；“均值子空间严格只含本通道均值变量”和“无未证明假设的形式化验证”超出实际实现或验证范围。这些问题可通过精确描述现有算法、保留正确的条件恒等式解决，不能反过来把算法改成另一种方法后继续使用原结果。

## 一、必须修正的统计解释

### C1：精度相加是工作不确定性规则，不是已建立的共轭后验（重要）

**证据位置。** `s_hetmoo/optimizer.py:130–166`；`s_hetmoo/surrogate.py:744–788, 910–943`；`main_sec1_to_4.tex:13,21–22,280–297,320`；`ec_appendix_a_algorithms.tex:191–204`；`ec_appendix_b_proofs.tex:106–113`。

实际计算为

\[
v_{\rm comb}(n)=\left(v_{\rm spatial}^{-1}+\{\psi_1((n-1)/2)\}^{-1}\right)^{-1},\qquad n\ge2,
\]

随后截断到 `[1e-5,2.5]`。这条标量公式及其正性、相对两个正输入的严格收缩性质正确。但是：

1. 空间方差模型已经使用当前设计的纯误差锚点，随后又加入同一个锚点的精度，不具备“独立先验加独立新似然”的共轭更新结构。
2. 正态响应的对数样本方差服从平移后的 log-chi-square 分布，并非正态似然；当前均值更新也不是两个正态信息源的精度加权后验均值。
3. `ψ₁(ν/2)` 是偏差校正对数样本方差的精确抽样方差。对 SSE 的尺度似然而言，log-variance 的 Fisher 信息为 `ν/2`，其逆为 `2/ν`；两者不能都叫 “pure-error Fisher variance”。
4. 严格随复制数下降只在**空间输入方差固定且未触及截断界限**时成立。实际重拟合会改变空间输入，数值下界也会产生平台；因此不能把标量恒等式说成整条自适应轨迹严格收缩。

**影响。** 这会使读者误把合理的工作规则理解为已校准的后验不确定性。Lean 的调和精度恒等式不能补足缺失的独立性或似然假设。现有实验仍是在检验这条工作规则，不能仅凭此认定数值失效。

**最小修正。** 全文改称 `precision-combination rule for log-variance uncertainty`；把 `prior/posterior` 在这条规则中的命名改为 `spatial/combined`；将 `Fisher variance` 改为 `Gaussian pure-error log-variance sampling variance`。命题保留标量结果，补齐固定输入与截断说明，把统计校准归入统一的工作模型说明，不在各段重复防御。原有算法和结果保持不变。

可直接替换命题 (iii) 的英文：

> For a fixed positive spatial uncertainty value \(v_{\mathrm{spatial}}\), let \(v_{\mathrm{pe}}(n)=\psi_1((n-1)/2)\) for \(n\ge2\). The working precision-combination rule \(v_{\mathrm{comb}}(n)=(v_{\mathrm{spatial}}^{-1}+v_{\mathrm{pe}}(n)^{-1})^{-1}\) satisfies \(0<v_{\mathrm{comb}}(n)<\min\{v_{\mathrm{spatial}},v_{\mathrm{pe}}(n)\}\) and decreases strictly with \(n\). Numerical truncation makes this decrease nonstrict at its lower bound. This is an algebraic property of the working rule; the spatial estimate and within-design statistic are computed from the same archive.

正文只需解释它为何有用：获得首次复制后即可把局部纯误差信息纳入确认排序，而不必等待多个重复后突然切换不确定性口径。

### C2：ARD 的实际目标应写成初始趋势残差的惩罚似然（重要）

**证据位置。** `s_hetmoo/surrogate.py:52–194,1209–1254`；`main_sec1_to_4.tex:280`；`ec_appendix_a_algorithms.tex:103`。

实现先固定加权岭趋势 `β₀`，构造 `r=Ȳ−Hβ₀`；再用 `Kθ=ς²Rℓ+D` 计算 `0.5 log|Kθ|+0.5 rᵀKθ⁻¹r`，加上 log-lengthscale 的二次惩罚。优化结束后才基于该核重新计算完整 UK 趋势后验。它不是对 `Cθ=Kθ+HΛ⁻¹Hᵀ` 的完整趋势边缘似然，也不是在每个核参数处重新拟合 GLS 趋势的 profile likelihood。

该插件式残差拟合可以作为计算方法保留；问题是当前表述 `maximizing penalized marginal log-likelihood` 紧接完整 Bayesian UK 定义，容易使复现者优化另一个目标。此外，实际 L-BFGS-B 最多执行 12 或 16 步，保留较优 warm/grid 解；应称 `approximately minimizing`，`exact` 仅修饰解析梯度。

**最小修正。** 在 EC 给出以下目标，并交代先固定初始趋势、后重算 UK；正文一行交代“核参数由固定初始趋势残差的惩罚高斯似然拟合”。无须改变现行核优化器。

```latex
\begin{equation}
r_k=\bar Y_k-H_k\beta_{0,k}.
\end{equation}
\begin{equation}
\mathcal L_k(\theta_k)
=\frac12\log|K_{\theta_k}|+
\frac12r_k^\top K_{\theta_k}^{-1}r_k+
\frac{1}{2(1.5)^2}\sum_j(\log\ell_{k,j}-\log1.5)^2.
\end{equation}
```

其中 `β₀,k` 为当前选定趋势的初始加权岭估计，`Kθ` 包含按复制数缩放的噪声与数值正则项。有限步 L-BFGS-B 使用解析梯度，在既定参数界限内近似最小化此目标；随后以所得核更新完整 UK 预测。

### C3：有效维数缩放的 F 参考分数不是已证明的多重检验校正（中等）

**证据位置。** `surrogate.py:900–980`；`main_sec1_to_4.tex:231`；`ec_appendix_a_algorithms.tex:72–75`。

`profile` 的两组线性字典张成同一 d 维空间，用 d 而非 2d 调节惩罚强度有明确的降低重复表示惩罚的动机。但是“字典秩为 d”本身不能把在多组候选方向上选模的多重检验数严格降为 d。实际统计量还经过 eBIC 选模、岭估计和残差均方下界 0.70，因此不是标准预先固定线性模型的精确 F 检验。

EC 的最终理论分层已经正确把 F 收缩列为经验自适应规则，故无需推翻此机制。应把局部措辞统一为 `F-referenced shrinkage with a dimension-based adjustment`，说明 d_eff 是工作调节量，避免 `null-protected` 或 `multiplicity-protected` 被读成家族错误率保证。主文无须新增一段限制；在 EC 定义该统计量处给出一句准确定位即可。代码旧注释“never overfits spurious noise columns”也不属于可保证结论，宜以后作纯注释勘误。

## 二、必须对齐的实现与文字

### C4：均值子空间按均值筛选来源解耦，不是已识别真实支撑（中等）

**证据位置。** `surrogate.py:1088–1156`，尤其 `1139–1155`；`main_sec1_to_4.tex:20,112`；`ec_appendix_a_algorithms.tex:103`。

实现优先本通道均值筛出的组，必要时以其他通道均值组补齐；所有通道均未筛出组时，回退到前 `min(d,8)` 个公开坐标。方差筛选组继续进入搜索子空间。这是合理的机制分工，但当前 `strictly on its own mean-screened subspace` 和 `excluding pure-variance coordinates` 太强：它不是仅含本通道组，也不保证有限样本筛选不误纳真实纯方差变量；公开回退也不能称为经过均值筛选。

**最小修正。** 主文表述为“variance screening alone does not add a coordinate to a mean kernel; each channel prioritizes its own mean-selected groups and uses a bounded cross-channel mean supplement”。EC 明列无均值组时的公开坐标回退。这既保留核心创新，又与实际路径一致。现有合成回归测试验证了一个种子实例的分离效果，不能替代普遍支撑恢复定理。

### C5：Lean/SymPy 的结果正确，但“without unproved assumptions”需要改（中等）

**证据位置。** `main_sec1_to_4.tex:22,357`；`S_HetMOO_Proofs.lean:5–36,196–308`；`verify_symbolic_proofs.py:3–18,33–97,108–170`。

九项 Lean 证明覆盖 Rat/Nat 上的选定代数与整数核心。各定理含非零分母、正性、权重区间等显式假设，证明本身没有 `sorry`；文件开头也准确排除了随机变量、实分析、矩阵正定性与完整自适应收敛。这种范围声明是科学合理的，不应将其贬为“没有证明”。

需要修正的是主文 `without unproved assumptions`：无承认证明步骤不等于无数学假设，也不等于证明了整套方法的统计性质。推荐写为：

> Nine selected scalar and integer identities are machine checked under their stated hypotheses, complementing the matrix and probabilistic arguments in the electronic companion.

SymPy 的七类核验也并非“七个残差都为 0”：前六类含符号恒等式，第七类包括 trigamma 特殊值、比值 2 和有限精度校核。25 个 ARD 矩阵实例是数值交叉验证，不是矩阵定理的形式化证明。现有脚本开头已清楚分开，报告、README 和文稿应沿用其实际口径。没有必要扩展 Lean 去形式化整篇论文。

### C6：右偏不推出标准化 95% 分位数一律高于正态（简短勘误）

**证据位置。** `main_sec1_to_4.tex:99`。

`Exp(1)−1` 的例子和相应分位数正确；“Under right-skewed operational noise, q(x) exceeds ... markedly”却把这个例子推广为一般关系。偏度不能决定某个固定上分位数，尤其工程算例包含钳位和原子质量。

将开头改成 `For some right-skewed distributions, the standardized upper quantile can exceed its Gaussian counterpart; for example, ...` 即可。保留由尾部形状进入物理机会约束的科学动机，不改变尾校准程序或数值结果。

### C7：一处代码注释的阈值为旧值（低）

`optimizer.py:612` 写 `p_feas < 0.96`，实际条件 `optimizer.py:620` 是 `<0.90`，与主文和 EC 相符。修正注释即可；这是说明残留，不是生产参数错误。`unexplained_eta_var` 的 DL 注释也属于被否决变体的遗留：当前拟合始终赋 0，不应将这些注释当成生产方法仍含 DL 的证据。

## 三、确认正确且应保留的部分

1. **广义分位数机会约束改写包括带原子分布。** `main_sec1_to_4.tex:85–97`、`ec_appendix_b_proofs.tex:11–20` 定义 `q=inf{z:F(z)≥1−α}`。CDF 右连续保证集合为 `[q,∞)`，故在正尺度下物理机会约束与相应分位数裕量等价。不能因为工程分布有原子就否定此引理。后续 DKW 引理另有连续正密度条件，这是不同层次的结果。
2. **ARD 解析梯度正确。** `surrogate.py:144–173` 的 `∂R/∂logℓ_j=(5/3)(1+√5r)e^(−√5r)Δ_j²/ℓ_j²` 系数、正负号和零距离延拓正确；似然梯度使用 `K⁻¹−ααᵀ` 也正确。`verify_symbolic_proofs.py:70–79` 检查相同核导数。无证据要求更换核函数或重新搜索超参数。
3. **固定模型 UK、LOO 与秩一更新一致。** 最终 GLS 更新 `surrogate.py:1242–1254` 与主文 Lemma 2 / Proposition 3 的正定趋势先验模型对应。非重筛步冻结每个通道的支撑、投影和核参数，噪声更新后重新计算因子。ARD 不破坏这些固定参数恒等式。
4. **纯误差 log-variance 矩与非中心残差偏差解释正确。** 正态固定设计、固定复制数下，偏差校正及 trigamma 方差成立；均值模型残差与纯误差不是同一个统计对象。主文/EC 已说明这些固定样本前提，不应以自适应数据“自动满足”这些前提。
5. **三次初始化复制的命题是受约束参考，而非普遍最优。** Proposition 1 在 `3m_min≤B_pe<4m_min` 时只比较可行的 r=2,3；其整数预算与方差比推导正确。固定空间覆盖约束、共同均值的平均目标方差准则必须保留，否则会把参考性质夸大为整个算法的最优配置定理。
6. **锚点权重截断有清楚的有限预算动机。** `surrogate.py:784–788` 将高复制数锚点影响限制为正权重中位数的四倍，防止一个反复评价点支配空间方差拟合。它是稳健化选择，不是新的无偏或最优加权定理；现有正文不必为它扩展新实验。
7. **首次复制防护与第一复核优先的实现对应。** `optimizer.py:140–150,619–625` 从 n=2 引入经验均值/方差的单侧防护，并给尚无纯误差的边界候选优先首复核。分配意义明确；不能把它写成所有任务上必然优于晚启用防护的理论定理。
8. **混合方差不等式及等号条件正确。** 固定 w 下线性混合方差上界与相关性无关；端点自动取等号，内部等号要求两个误差之差方差为 0。它是线性混合的参考界，不自动成为经过 `max` 非线性防护、估计权重和自适应采样后的精确方差，EC 的三层范围说明应继续承担这一定位。
9. **固定计数二项筛选界与条件 HV 分解可保留。** 前者明确针对固定 n 的筛选组成部分，后者明确要求统一误差界和安全准入集合。两者解释方法组成，不等于已经证明完整自适应算法的全局收敛速度或统一有限预算安全概率。

## 四、两处可直接加强的证明书写

这两处不改变结论或实验，只使推导更加可读、完整。

**HV 集合扰动。** EC B:144 当前以“下左包络的条带”说明一般支配区域的面积界，随后引用矩形标量恒等式。建议改为切片证明，清楚区分几何结论与 Lean 的矩形代数核：令 D 为盒内向右上封闭的支配区域，先将其水平平移 ε₁ 并裁入盒内。每条水平切片损失长度至多 ε₁，积分得到损失面积至多 `(R₂−L₂)ε₁`；再垂直平移 ε₂，每条垂直切片损失长度至多 ε₂，得到第二项 `(R₁−L₁)ε₂`。统一坐标误差使两次平移后的区域包含于预测支配区域，交换真值和预测即得绝对面积差界。无需对不规则包络声称一个固定 `−ε₁ε₂` 重叠角面积。

**DKW 下端点。** EC B:117 从 `F̂(u_−)≤p` 直接推出经验广义逆不少于 `u_−`，等号处的严格性可以写得更严谨：对任意正小量 h，以 `q−aδ/f_min−h` 取得 `F̂<p`，再令 h↓0；上端点照旧。定理无需改动，也无需为这一书写完善增加随机实验。

## 五、修订执行边界

本轮应完成 C1–C6 的文稿/说明更正，C7 的注释勘误，以及上述两处短证明补充；保留正确公式、算法、全部既有结果与不利发现。修订后的验收问题是“读者能否按文稿实现实际方法、能否准确辨认条件恒等式与工作规则”，而不是机械重复已有 55 项测试或再优化一次算法。

新增测试中，`test_s_hetmoo.py:990–1034` 覆盖固定 ARD 模型的 LOO/秩一公式；`1037–1061` 在一个具体运行上检验 trace 开关等价；`1064–1095` 在一个构造实例上验证支撑分离，并独立计算固定空间方差的收缩序列。这些测试有价值，但最后一项没有证明生产模型的每次自适应重拟合都严格收缩，也没有证明真实支撑普遍恢复。准确说明覆盖范围即可，不必为报告中的泛化用词增加无边界测试。

没有发现通过输入真实均值、真实方差或理论前沿来拟合上述核心方法的新增路径。对选择性报告、试验身份、合并完整性和基线公平性的结论，应依据另外的结果/管线专项，不能仅从本代码专项推断有或没有不当操作的主观意图。
