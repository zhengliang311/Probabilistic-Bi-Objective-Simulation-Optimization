# 1914ef4（OR-v8）核心方法、理论与公式呈现审阅

审阅日期：2026-11-28。对象：`1914ef4`，参照 `cc2dd95`。本次仅静态读取已提交源码、主文、EC、证明脚本与轻量回执，没有运行优化仿真、科学数值分析或改动生产文件。

本次工作的科学目的，是确认本轮理论范围收束是否成立，以及读者能否根据论文准确重建实际用于实验的分配与终端决策规则。下面的问题均可通过补全数学定义、校正文稿条件与改善排版解决；本次未发现据以重跑优化实验的新实现缺陷，也不重新提出已修复的 C1/C2。

## 1. 可以明确肯定的修订

1. **B.4 的等号条件修复正确。** `paper/or_v8_20261128/ec_appendix_b_proofs.tex:84–97` 明确分开 `w=0,1` 与内部权重。对内部权重，条件 `v_mu=v_emp=Cov` 同时覆盖正方差下等方差、完全正相关情形及零方差情形；差额分解与 Cauchy–Schwarz 推导相符。这项问题已关闭。
2. **Lean 范围已准确收缩。** `S_HetMOO_Proofs.lean:2–28` 明确是 `Rat` 上六类标量代数核心；不是随机变量、GP 正定矩阵或自适应收敛的全面形式化。EC `:162` 与主文 `main_sec1_to_4.tex:284` 的说法一致。当前无需为投稿继续扩大形式化工程。
3. **新 15 项检查确实检查了 k* 与 KL 上界。** `verify_symbolic_proofs.py:158–176` 对五个 n、三个 p1 计算 `binom.sf(k−1,n,alpha)` 确定 k*，再比较精确二项 CDF 与二元 KL Chernoff 上界。它还检查 p=alpha 的通过概率。`SYMBOLIC_PROOF_AUDIT.json` 保存 15 项通过计数。它是 EC B.5 的有限实例核验，不是全部 n 的证明，也不是 Stage-3 全部混合准入与自适应停时的保证；当前范围说明已正确作此区分。
4. **数学核心与主要算法组织相符。** 物理机会约束、确定性目标的独立处理、给定拟合状态的 Bayesian UK 均值/方差、完整 UK 的 LOO 与秩一复测公式、后混合 SSE 守恒、辅助 Lasso 参考结论及条件性 HV 分解，均有明确的条件层级。当前主文把结构化估计与算法放在第 3–4 节、实验放在第 5 节，EC A/B 分开伪代码和证明，组织方向合理。
5. **v8 没有改动优化核心。** `cc2dd95 → 1914ef4` 的受控变更没有修改 `optimizer.py`、`surrogate.py`、`acquisition.py`；以下发现是论文尚未完整描述现有实现，而非新代码回归。补写这些定义不改变已有结果。

## 2. 必须补全的算法描述：Stage-2 复测分数

**位置：** 主文 `main_sec1_to_4.tex:267`，EC A.3 `ec_appendix_a_algorithms.tex:68–72`；源码 `s_hetmoo/acquisition.py:386–437,444–526`。

EC 现在仅说“用精确秩一方差下降构造 alpha_rep”，随后直接将 alpha_rep 与 cEHVI 比较。秩一下降本身单位是约束均值方差，不能唯一确定以 HV 单位比较的决策分数。实际代码还使用前沿相关性、二元熵、相对信息下降、截断与弱异方差阻尼；缺失这些定义会使从论文重建的算法与实验算法不同。这属于核心方法可复现性缺口，值得在投稿前补齐，不能仅依赖读者读 Python。

建议保留主文的一段机制解释，把以下精确规则放在 EC A.3；每个关系独占一行。

令 `P_t=ND{mu_hat_1:2(x_i): P_feas(x_i)>=0.60}`。记 `H_i` 为设计 i 的边际 HV 贡献：不在当前前沿时为加入它所得增量；若其预测目标已在前沿内，则为删除该代表点所损失的 HV（实际目标匹配容差为 `1e-8`）。记 `E_i=EHVI(x_i;P_t)`，`Delta v_mu,i` 为主文秩一公式。定义：

```tex
\begin{align}
J_i &= \max\{H_i,E_i\},\\
a_i &= \operatorname{clip}\!\left(
  \frac{\Delta v_{\mu,i}}{\max\{\hat v_{\mu,3}(x_i),10^{-10}\}},0,0.99\right),\\
b_i &= \begin{cases}
  0.35, & n_i=1,\\
  \displaystyle\frac12\max\!\left\{
  \frac{\psi_1((n_i-1)/2)-\psi_1(n_i/2)}
       {\max\{\psi_1((n_i-1)/2),10^{-6}\}},0\right\}, & n_i\ge2,
  \end{cases}\\
I_i &= \min\{(1-\eta_w)a_i+\eta_w b_i,0.90\},\\
h_i &= \frac{-P_i\log P_i-(1-P_i)\log(1-P_i)}{\log 2},\\
\alpha_{\mathrm{rep}}(x_i) &= d_{\mathrm{pool}}\,J_i h_i I_i.
\end{align}
```

这里 `P_i=P_feas(x_i)`；默认 `eta_w=0.35,d_pool=1`。当 `rho_3<=0.1` 且 `|R|>=20` 时，取 `eta_w=0,d_pool=0.35`。若描述敏感性配置，`d_pool` 还乘实际的 `replicate_boost`，默认 1。`J_i<=1e-8` 的点不参与复测评分。数值计算对熵的 P_i 裁剪到 `[1e-12,1−1e-12]`。

**还应补两条实际分支：**

- 复测候选仅含 `0.16<=P_i<=0.90`、`n_i<8`，以及 `n_i<4` 或经验超限率不超过 `2.2 alpha` 的已访问设计。上述 n_i 上限只属于 Stage-2；Stage-3 另行分配。
- 若 `P_t` 为空，则暂不比较复测，选择 `log P_feas` 最大的新点以发现可行区域。当前 EC 写“每轮 cEHVI”遗漏了此正常可达的冷启动分支。源代码注释 `acquisition.py:375` 的“0.50”是旧注释；实际阈值由 `:387` 的 0.60 决定，文稿应跟随实际分支。

主文机制解释可写为：新点分数衡量直接期望前沿增量；复测分数将一个点的前沿重要性乘以其可行性决策的不确定性及可削减信息比例。秩一公式为其中均值信息项提供精确条件更新，完整乘积仍是有限预算工作规则，不是严格 KG 或精确期望 HV 增益。

## 3. 必须补全的终端模型：混合 log-variance 方差、目标均值与确认优先级

**位置：** 主文 `main_sec1_to_4.tex:241–247,282`；EC A.4 `ec_appendix_a_algorithms.tex:85–93`；源码 `optimizer.py:136–180,188–215,299–333,537–557`。

### 3.1 混合 P_hyb 的第四个输入

目前主文给出混合约束均值、物理方差及均值工作方差，但 EC 随后只说代入 GH 积分。代码还修改了 log-variance 的工作方差：

```tex
\begin{equation}
v_{\eta,3,i}^{\mathrm{hyb}}=
\begin{cases}
\min\{\hat v_{\eta,3}(x_i),2/(n_i+1)\},& n_i\ge3,\\
\hat v_{\eta,3}(x_i),& n_i<3.
\end{cases}
\end{equation}
```

这对应 `optimizer.py:154–158`，因为在该分支 df=n_i−1。P_hyb 应明确用四元组 `(mu_hyb,v_mu_hyb,log sigma2_hyb,v_eta_hyb)` 代入同一 GH 规则。它是有限预算的工作方差截断，不应包装为精确 Bayesian 方差公式。

### 3.2 实际前沿选择使用目标的混合均值

代码 `optimizer.py:178–180` 实施：

```tex
\begin{align}
w_{\mathrm{obj},i}&=\mathbb{I}(n_i\ge4)\frac{n_i}{n_i+6},\\
\widetilde\mu_{k,i}&=(1-w_{\mathrm{obj},i})\hat\mu_k(x_i)
                    +w_{\mathrm{obj},i}\bar Y_{k,i},\quad k\in\{1,2\}.
\end{align}
```

最终非支配筛选、Layer-1/Layer-2 以及目标去重都使用这个二目标向量。EC A.4 第 93 行虽说“hybrid objective means”，却没有定义；第 86 行及主文第 282 行仍写原 `hat mu_1:2`。应统一为新符号 `tilde mu_1:2`。这不是重复提出 C2：C2 的实现正确，问题是描述尚未准确表达它真正比较的量。

### 3.3 确认优先级使用原 surrogate margin/SE

EC A.4 第 90 行的 `SE(hat c_i)` 未定义。实际代码在 `optimizer.py:540–550` 从未混合的当前 surrogate 取得均值及 log-variance，而不是从上面的 P_hyb 四元组计算：

```tex
\begin{align}
\hat c_i&=\hat\mu_3(x_i)+\hat q_{1-\alpha}
                   \exp\{\hat\eta_3(x_i)/2\}-\tau,\\
s_{c,i}&=\left[\max\{\hat v_{\mu,3}(x_i),10^{-10}\}
 +\frac{\hat q_{1-\alpha}^2\exp\{\hat\eta_3(x_i)\}}{4}
       \max\{\hat v_{\eta,3}(x_i),10^{-10}\}\right]^{1/2}.
\end{align}
```

然后取 EC 已写的边界比例、低复制奖励与确认阻尼。说明 P_hyb 用于确认/准入，原 surrogate 的 delta-method margin uncertainty 用于决定下一次确认评价，便能消除二者混用的阅读风险。无需改动实现。

### 3.4 两个简短的实施细节

- EC A.2 第 52 行应说仅 `I_res=1` 或首次拟合时重选方差特征，否则保留已选列再拟合权重；实际条件见 `surrogate.py:738–752`。这与非重筛阶段冻结支持的设计一致。
- 主文 GH 公式可保留理论积分写法，但 EC 补一句：代码使用标准物理型 Hermite 节点乘 sqrt(2)、权重除 sqrt(pi)，在求指数前将每个 log-variance 积分节点裁剪到 `[−12,5]`，两种工作方差均下截为 `1e-10`。证据为 `surrogate.py:1191–1198,1221–1224`。这属于数值实现公开，不需要把全部数值地板塞进主文。

## 4. 三处有限、明确的数学表述精确化

### 4.1 非中心卡方应明确条件于已拟合均值预测器

主文 `main_sec1_to_4.tex:186–190` 写 independent predictor；EC `ec_appendix_b_proofs.tex:37` 写 Fix a predictor。EC 的 Fix 已可标准解释为条件固定，因此不能将现有推导判为错误。为使主文读者也不把随机训练预测器误作无条件固定参数，建议统一澄清：

```tex
Condition on a fitted mean predictor $\hat\mu$ obtained independently of $Y(x)$.
Then
\[
\frac{e^2}{\sigma^2(x)}\,\bigg|\,\hat\mu
\sim\chi^2_1(\delta_{\mathrm{nc}}).
\]
```

偏差公式的期望同步改为 `E[log e²−c_res | hat mu]`。若需要无条件版本，其右侧是 `E[b(delta_nc)]`。这是补齐条件，不改变残差目标存在均值错配污染的正面结论。

### 4.2 DKW 的邻域条件应在 quantile 尺度上给出

EC `ec_appendix_b_proofs.tex:135` 的“a_delta inside the density neighborhood”把 CDF 纵向偏差与变量横向邻域混写。将条件明确为存在 h>0，使 `f(u)>=f_min` 对 `u∈[q−h,q+h]` 成立，并要求 `a_delta/f_min<h`；同时明确 `w∈[0,1]`、q_z 为经验 generalized quantile。随后当前 DKW+order-statistic 扰动证明即足够。这是参考引理条件修订，与实际依赖 LOO 的经验校准仍清楚分开。

### 4.3 r0 参考命题应区分实际使用预算与预算上限

主文 `main_sec1_to_4.tex:172–176`、EC `ec_appendix_b_proofs.tex:25–29` 先用 `N_pe=m_pe r` 得到精确方差 `phi(r)/N_pe`，随后转向 `floor(N_pe/r)>=m_min` 的预算上限条件。这里 `phi(r)/N_pe` 作为预算归一化效率代理及其单调最优结论正确，不应报告为一般定理错误。脚本 `verify_symbolic_proofs.py:140–147` 的实际例子是 `m_min=16,N_pe=55`，可简短区分这个代理与精确使用整数锚点时的平均方差。

在整除、全部纯误差预算都使用时，现有等式正确。若 N_pe 表示固定上限 B，则 `m_r=floor(B/r)`，精确方差应为

```tex
\begin{equation}
\operatorname{Var}\!\left(\frac1{m_r}\sum_{i=1}^{m_r}w_i\right)
=\frac{\psi_1((r-1)/2)}{m_r}
=\frac{\phi(r)}{r\lfloor B/r\rfloor}.
\end{equation}
```

3m_min<=B<4m_min 时仍只有 r=2、3 可选，r=3 的最优结论保留：方差比为 `floor(B/2)/(3 floor(B/3))<1`。B=55 时两种分配都实际使用 54 次评价，r=2、3 的方差分别为 pi²/54、pi²/108。建议保留全局 phi(r) 单调性的正确证明，只补这个整数预算说明，并让有限例子的脚本以精确方差评分。无需新增优化实验或重新选择 r0。

## 5. 公式排版和解释：属于编辑改善，不是新数学错误

以下均为源文件具体位置。每一行一个主要关系；相关定义可以同一 `align` 环境分行，不必给每一行独立编号。长表达式分行不等于每个符号拆成一个编号。

| 位置 | 当前阅读负担 | 建议 |
|---|---|---|
| 主文 `:66–79` | 优化问题及 location–scale/矩条件挤在一行 | `aligned` 分开 min 与 s.t.；响应方程、零均值、单位方差分行，在正文说明标准化只对随机通道定义。 |
| 主文 `:107–116` | 同段同时定义 H、z、K、Lambda、D，再同一公式堆三个先验 | 先交代线性趋势/残差GP/观测噪声三层，再每行一个独立分布。数值 nugget 留 EC。 |
| 主文 `:120–131` | K、M、Q 和 beta、mu 同时出现 | 先定义 beta_hat，再给 mu_hat 与 v_hat；解释最后一项传播趋势系数不确定性。 |
| 主文 `:139–146` | GH 嵌套指数与长分子 | 先定义 eta_g 与 sigma_g，再给求和概率；声明权重归一化。解释积分的是风险边界中的 log-variance 不确定性。 |
| 主文 `:165–177` | 一个 lemma 段落列样本方差、偏差常数、中心化误差、方差、CGF；四个 phi 值同排 | 把定义/结论分两段；每个关系独立一行；phi(2),phi(3),phi(4),极限用 align 四行。 |
| 主文 `:186–190`，EC `:37–44` | 非中心参数、混合级数、正性及渐近式紧连 | 条件于 predictor；先写分布，再解释 b(delta) 是附加均值错配偏差，再给级数和小偏差展开。 |
| 主文 `:198–204`，EC `:53–57` | shift 与最终 eta 同行 | 两行并解释 shift 只校准总尺度，保留相对空间形状；代数守恒和期望性质分行。 |
| 主文 `:224–234` | Lasso 条件与两个范数界很密 | main 保留结论与用途，完整 estimator/RE 条件放 EC；至少将两个界分行，不将辅助 Lasso 写成实际 selector。 |
| 主文 `:241–247` | 三式已分行，但 w、s² 仍埋正文且终端 eta方差/目标均值遗漏 | 三个现有公式可保留；新增参数定义分行，解释保守修正与决策用途，完整终端四元组放 EC。 |
| 主文 `:253–258` | 三种不等价分析结果在三个长 item 内 | 每项用完整引导句，核心界独立展示；fixed-n veto 与 adaptive gate 的适用范围集中于本节末一段。 |
| 主文 `:273`，EC `:71–79` | LOO残差、预测方差、V矩阵同句；证明一段连续六步 | 各恒等式一行；证明依次 marginalize、condition、rank-one update，分三段。 |
| 主文 `:288–295`，EC `:143–149` | HV长假设段后接长单行分解 | 定义三个 gap 后写总界或用 aligned 三行；每项紧接解释“边界缓冲、候选发现、选择、目标误差”。 |
| EC `:92–97,104–106,123–138` | B4差额长等式、Lasso双界、binomial等式链、DKW整段压缩 | 每个关系分行；B4可先定义 Delta1/Delta2，差额等于 w(1−w)Var(Delta1−Delta2)，再说明等号条件。 |

主文 GH 公式的可直接替换草案：

```tex
\begin{align}
\eta_g(x)&=\hat\eta_3(x)+\sqrt{2\hat v_{\eta,3}(x)}\,\zeta_g^{\mathrm{GH}},\\
\sigma_g(x)&=\exp\{\eta_g(x)/2\},\\
\widehat P_{\mathrm{feas}}(x)
&=\sum_{g=1}^{7}W_g^{\mathrm{GH}}
  \Phi\!\left(\frac{\tau-\hat\mu_3(x)-\hat q_{1-\alpha}\sigma_g(x)}
                    {\sqrt{\hat v_{\mu,3}(x)}}\right).
\end{align}
```

这里 zeta 是未乘 sqrt(2) 的物理型 Hermite 节点，W 是权重除 sqrt(pi)。若改用源码 `_GH7_NODES` 定义，则 eta_g 的系数只用 `sqrt(v_eta)`，不能重复乘 sqrt(2)。

## 6. 段内黑体/小标题的具体位置与处理

- `main_sec1_to_4.tex:101–103` 三种 public dictionary；`:195–198` 四个 variance-learning步骤；`:213,220` 两个命题部分；`:253,257,258` 三种分析结论。它们属于列表的引导标签，不是逻辑错误。用户要求连贯期刊叙述时，把标签改为段首完整句；保留字母或罗马序号用于定理内部引用即可。
- 主文主文件 `S_HetMOO_Operations_Research_Manuscript.tex:85,88,91` 三个 run-in paragraph heading；`:120,122,136,138` 两案例的 setup/results 小标题；`:99–102` 消融黑体标签。可把结果段首改成可判断的主题句。例如将 `\paragraph{Structured variance learning versus homoscedastic pooling.}` 改为 “Structured variance learning improves feasible frontier quality relative to pooled noise on ...”，随后证据跟进。不要只删标题而留下无主语的数据堆叠。
- EC A 的 Algorithm A.1–A.4 标题及 Inputs/步骤名称是伪代码结构，应保留清晰层次。若去掉正文段内黑体，不必同时抹去算法模块标签。主文标题、Area/Keywords、表头不属于应消除的段内小标题。

## 7. 有界修订顺序

先补 Stage-2 完整分数及空前沿分支，再补终端四元组/目标混合/确认SE，随后校正三处理论表述条件；以上均保持代码、预算、推荐规则与既有统计结果不变。接着做公式分行和主题句改写，最后检查编号引用与清洁编译。已有 B4、Lean 范围与 k* 修订可直接认可，不再追加重复验证；只有未来实际改动算法才重新判断受影响实验。

本审阅没有证据支持捏造、挑选样本或改动不利结果的判断。算法描述不完整需要修订，但应与研究不端指控分开。完整实验来源与图表口径由该轮独立数据审阅负责。
