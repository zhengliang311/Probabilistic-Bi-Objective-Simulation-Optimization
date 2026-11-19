# 当前异方差问题表达与跨设计信息共享审计

2026-09-24，内部研究说明。只读核对指定代码、现行研究方案及一手文献；不新增仿真、不修改算法。

**结论：当前问题定义数学上成立，是一个强结构的异方差机会约束离散仿真优化特例。跨设计共享合理，但既不是从单次观测识别任意均值/方差函数，也不是已有一般多目标贝叶斯优化算法的成功证据。当前最需要修正的是研究主张范围和随机量的解释，而非将异方差或共享机制本身判为错误。**

## 1. 实际研究的问题

设计域为 \(X=\{0,\tfrac14,\tfrac12,\tfrac34,1\}^5\)，变量为 \((a,r,b,d,h)\)，共 \(5^5=3125\) 个设计。两个目标均已知且确定：
\[
f_1=.06+.55a+.12r+.08b+.08d+.06h,\qquad
f_2=.06+.55(1-a)+.08r+.12b+.06d+.08h.
\]
随机性仅进入约束响应。秩六分支的公开 offset 为零，模型为
\[
Y(x,\xi)=\mu_\beta(x)+\sigma s(x)\xi,\quad
\mu_\beta(x)=\phi(x)^\top\beta,\quad
\phi(x)=(1,a,r,b,d,h)^\top,\quad \xi\sim N(0,1).
\]
未知量是六个共同均值系数和一个全局方差倍数 \(v=\sigma^2\)；公开信息包括全部特征、目标和相对标准差 \(s(x)>0\)，以及 \(\beta_0\in[-.7,-.2]\)、\(v\in[.5,1.6]\)，其余五个系数域为 \(\mathbb R^5\)。因此 \(s(x)\) 不是未知异方差函数，也不是标准误。

物理可行集与终端质量分别为
\[
F_\theta=\{x:\Pr_\theta[Y(x,\xi)\le0]\ge.9\}
        =\{x:\mu_\beta(x)+z_{.9}\sigma s(x)\le0\},
\quad
H_\theta^*=\max_{\substack{P\subseteq F_\theta\\|P|\le3}}HV(P).
\]
最终非空推荐须全部可行，并以 \(HV(P)\ge.9H_\theta^*\) 评价质量。物理概率 0.9、统计安全覆盖 0.95、质量比例 0.9 是三个不同要求；安全覆盖不等于质量成功概率。

代码依据：

| 事实 | 实际位置 |
|---|---|
| 目标公式 | [medium_budget_problem.py:42–51](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/medium_budget_problem.py:42) |
| 公开参数域、已知尺度、零 offset、五个无界斜率 | [regression_information.py:47–91](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/regression_information.py:47) |
| 三种真实梯度与三种公开尺度结构 | [model_structure_panel.py:18–59](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/model_structure_panel.py:18) |
| 每设计一个独立 Gaussian 标量、真实全局方差为 1 | [run_model_structure_development.py:41–105](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/run_model_structure_development.py:41) |
| 782/2343 公开固定分割及其信息矩阵 | [split_validation_geometry.py:15–64](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/split_validation_geometry.py:15) |

九个模型改变真实梯度与相对尺度，但全部仍为正确设定的 Gaussian 线性均值模型，且真实 \(v=1\)。尺度可以含交互项，**不表示均值模型已经具有非线性学习能力**。

## 2. 每点一次为何仍可共享信息

对已观测固定集合 \(D\)，令
\[
M_D=\sum_{x\in D}\frac{\phi_x\phi_x^\top}{s_x^2},\quad
C_D=M_D^{-1},\quad
\widehat\beta_D=C_D\sum_{x\in D}\frac{\phi_xY_x}{s_x^2}.
\]
将响应和特征同时除以已知 \(s_x\)，即得到方差为 \(\sigma^2\) 的标准线性回归。因此在模型正确、观测独立、\(M_D\) 满秩时，
\[
\widehat\beta_D-\beta\sim N(0,\sigma^2C_D),\quad
\mathrm{SSE}_D/\sigma^2\sim\chi^2_{|D|-6},
\]
且二者独立。单个设计没有重复观测，并不妨碍利用不同设计共同估计六个系数及全局尺度；全域、S、V 的残差自由度分别为 3119、776、2337。[WLS 信息矩阵](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/regression_information.py:195)与[加权统计、残差构造](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/regression_information.py:234)均与这些公式一致。

这里共享的是共同参数信息。原始观测噪声可以独立，但两个位置的估计误差仍相关：
\[
\operatorname{Cov}(\widehat\mu_x-\mu_x,\widehat\mu_y-\mu_y)
=\sigma^2\phi_x^\top C_D\phi_y.
\]
这不是把设计 \(x\) 的观测冒充为 \(y\) 的物理重复。相反，若每点均值独立未知且每点仅一次观测，便不能沿用上述六参数残差自由度。共享本身属于 WLS/GLS、线性模型与代理模型的常规原理，不能作为新的理论贡献。

## 3. 物理波动、估计误差和计算抽样误差必须分开

\[
\underbrace{\operatorname{Var}(Y_{\rm new}(x)\mid\theta)}_{\text{物理响应方差}}
=\sigma^2s_x^2,\qquad
\underbrace{\operatorname{Var}(\widehat\mu_D(x)-\mu_\beta(x))}_{\text{均值估计方差}}
=\sigma^2h_D(x),\quad h_D(x)=\phi_x^\top C_D\phi_x.
\]
对于独立的新物理响应，预测误差方差为 \(\sigma^2(s_x^2+h_D(x))\)。增加训练信息可以降低 \(h_D\)，不能据此把物理项 \(\sigma s_x\) 除以训练样本量的平方根。

当前 Gaussian 单次响应可一致地解释为一次独立系统运行或情景的性能量。若工程仿真返回的是“许多内层复制的平均值”，则该均值估计量的 Monte Carlo 方差不能直接作为单次系统性能的物理方差；必须先明确机会约束究竟针对单次性能还是某个运行平均量。Stochastic kriging 原文明确区分复制噪声与未知响应面的不确定性，其复制输出本身还可能是大量基础事件的平均；其预测 MSE 结果不能自动解释成物理机会约束。[Ankenman、Nelson、Staum，2010，§§2–3](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf)

另外，校准枢轴和工作参考分布的数值抽样只是计算资源，不是新系统评价，也不是新的物理风险证据。当前核心的参数—未来 V 抽样与联合事件分开实现：前者使用 \(C_S\) 和条件未来误差 \(C_V\)，后者要求非空、所有保留点可行及质量达标。[joint_safe_quality_selection.py:84–158](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/joint_safe_quality_selection.py:84)

## 4. 保证依赖什么，当前证据不能说明什么

强结构是可研究的合理起点，而非数据泄漏：六个真实系数没有传入推荐函数，生成器可持有真值，评价器在推荐保存后读取真值；两种全数据方法使用同一统计快照。[run_model_structure_development.py:151–193](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/research_v3/run_model_structure_development.py:151)

但以下外推尚无依据：

- 当前两个目标不含仿真噪声，不能据此宣称已经解决随机多目标响应建模。
- \(N=|X|=3125\)，所有设计均已观测一次；这是固定设计推断与终端组合推荐证据，不是未评价区域探索、自适应采样或低预算 BO 样本效率证据。
- 九种结构仍全部匹配模型；未验证未知相对异方差、非 Gaussian 尾部、均值失配、跨设计相关仿真噪声或工程案例适用性。
- 最新工作参考概率只在 S 生成的有限候选族上比较；未截断参考分布也不是公开有界参数类的后验。独立工作 MC 比较不能代替真实验证成功或独立确认。
- 统计安全与 HV 质量之间仍需要额外分析；安全上界有效、数值求解正确和推荐质量优秀是不同结论。

误设会实质改变推断。若真实均值为 \(\phi_x^\top\beta+b_x\)，WLS 均值偏差为
\[
E[\widehat\mu_x]-\mu_{\rm true}(x)
=\phi_x^\top C_D\Phi_D^\top W_Db_D-b_x.
\]
即使观测增多，固定的模型偏差也未必消失，残差平方和不再服从原中央卡方分布。若真实噪声协方差不等于 \(\sigma^2W_D^{-1}\)，则系数协方差变为
\(C_D\Phi_D^\top W_D\Sigma_{\rm true}W_D\Phi_DC_D\)，原尺度枢轴也不能照搬。CRN 若使 S 与 V 噪声相关，还会破坏独立选择—验证论证。非 Gaussian 物理响应则不能仅凭均值和方差采用 \(z_{.9}\) 得到同一机会约束。

## 5. 与一手方法的关系及创新边界

这里引用三篇原文作为结构依据与边界对照，不把其结果移植成当前质量保证：

| 一手文献 | 支持的具体判断 | 不能直接移用的结论 |
|---|---|---|
| [Ankenman、Nelson、Staum (2010), *Stochastic Kriging for Simulation Metamodeling*, OR 58(2):371–382](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf) | 式(3)、(6)–(7)以趋势、空间过程和仿真噪声区分两类不确定性；§3 Assumption 1 明确其 Gaussian、平稳与独立条件。 | 主要分析预测 MSE 和仿真分配，不提供当前的安全加 90% HV 定理；其未知方差估计通常利用复制。 |
| [Abbasi-Yadkori、Pál、Szepesvári (2011), *Improved Algorithms for Linear Stochastic Bandits*](https://papers.nips.cc/paper_files/paper/2011/file/e1d5be1c7f2f456670de3d53c7b54f4a-Paper.pdf) | 共享线性参数及椭球置信集是既有方法；Theorem 2 对自适应观测使用条件次 Gaussian 噪声和参数范数等假设。 | Theorem 3 是相应单目标累计遗憾结果；当前无界斜率、未知尺度及终端安全质量任务不自动满足全部接口。 |
| [Chowdhury、Gopalan (2017), *On Kernelized Multi-armed Bandits*](https://proceedings.mlr.press/v70/chowdhury17a/chowdhury17a.pdf) | 核诱导的 RKHS 结构产生跨设计共享；Theorem 2 在已知 RKHS 范数界和条件次 Gaussian 噪声等条件下给出函数估计误差界。 | GP 计算尺度不是物理响应标准差；函数误差和单目标遗憾界均不等于机会约束或终端 HV 质量保证。 |

因此，更换成 GP 或增加数据共享本身不是现成突破。潜在科学增量须具体落到：怎样在明确模型条件下把共享信息转化为安全且高质量的终端集合、所需信息量或可检验的失配鲁棒性；目前不能宣称这些增量已经建立。

## 6. 不共享信息基准怎样才公平

主要方法比较应使用相同观测、相同公开特征与尺度、同一物理风险和质量定义。已有全域有限方向法与联合似然法符合这种同信息比较；分割法与它们比较时必须承认其可用于选择的样本仅 782 个。

“禁止跨设计共享”可以作为信息结构消融，但不能一面取消共同均值结构，一面仍假定每点一次足以估计各点方差。若严格保持当前一次观测规则，可利用公开 \(\sigma_{\max}=\sqrt{1.6}\) 构造保守的逐点基准，例如
\[
U_x^{\rm local}=Y_x+\sigma_{\max}s_x
\left(z_{.9}+z_{1-.05/3125}\right).
\]
Gaussian 单点尾界与全域并集界给出有效的同时风险上界，随后使用相同容量三 HV 选择。它可能很保守，但没有虚构单点样本方差；其用途是显示共同结构的价值，而不是把结构受限者的低成功率当成一般方法优越性。

若比较需要逐点方差估计的常规 SO 方法，则须在另行规定、总仿真预算相同且允许复制的实验中安排复制与覆盖的取舍；不能在当前禁止复制的规则下要求其完成不可识别的估计，也不能把额外复制隐去。

## 7. 可直接落地的修订

1. 将当前问题表述统一为：“在有限五维离散设计域上，研究具有确定双目标、正确设定的 Gaussian 线性约束均值及已知相对标准差的机会约束终端组合推荐问题。”明确这是基准模型，保留全部已完成负结果。
2. 按[现行风险误差诊断方案](E:/从Dell移动到X1/科研同行/谭真/OR投稿/research_rebuild_20260908/Research_Plan_v3.36.md:1)，在固定候选点上分解均值误差与尺度误差，并比较 S 与全数据信息；这能决定是否优先研究减少分割信息损失。全数据仅作事后诊断，不能直接交回原独立 V 的选择步骤。
3. 在提出一般异方差或工程适用性主张前，另行固定均值/相对尺度失配试验与共同信息基准，首先检验安全覆盖是否保持，再比较真实 HV 质量。现有 Gaussian 枢轴不因数值包围可靠而自动抵抗模型失配。
4. 原始系统评价次数与数值计算成本分别报告。暂不把共享、单次采样、GP 名称或工作 MC 提高写成创新与成功结论；投稿叙事只陈述已建立的模型、统计保证和实际结果。

