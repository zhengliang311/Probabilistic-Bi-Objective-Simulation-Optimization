# 一手文献与证据映射 v2.0

日期：2026-09-08。用途：支撑结构先验、压缩感知、无重复学习与决策理论的研究设计；不是系统综述或文献穷尽性证明。

**阅读边界：**本轮核对了下列一手论文页面、作者机构页面或正式文档中的题名、作者及相关研究范围；并非逐式复验所有原论文证明。本文档中的“可借鉴”不表示原定理已经覆盖本项目。新版提供的短命题及完整证明见 `Theory_Notes_v2.0.md`；其余算法率属于待证目标。

## A. 压缩感知与结构恢复

**[C01] Candès, E. J., Romberg, J. K., Tao, T. (2006). Stable signal recovery from incomplete and inaccurate measurements. Communications on Pure and Applied Mathematics, 59(8), 1207–1223.**
DOI：`10.1002/cpa.20124`；一手页面：`https://arxiv.org/abs/math/0503066`；作者存档：`https://authors.library.caltech.edu/records/30qza-azn23`。
可借鉴：带噪、近似稀疏恢复的误差分解，以及测量矩阵条件。不能直接移植：自适应异方差残差的统计误差率、最终机会约束认证。

**[C02] Donoho, D. L. (2006). Compressed sensing. IEEE Transactions on Information Theory, 52(4), 1289–1306.**
DOI：`10.1109/TIT.2006.871582`；学会页面：`https://www.itsoc.org/publications/papers/compressed-sensing`。
可借鉴：可压缩性及少量测量恢复思想。术语使用“压缩感知”；不是陶哲轩一人的独立理论。

**[C03] Bickel, P. J., Ritov, Y., Tsybakov, A. B. (2009). Simultaneous analysis of Lasso and Dantzig selector. Annals of Statistics, 37(4), 1705–1732.**
一手预印本：`https://arxiv.org/abs/0801.1095`。
可借鉴：限制特征值、预测误差和系数误差分开处理。不能把积分预测率直接写成整个决策域的统一误差率。

**[C04] Rauhut, H., Ward, R. (2012). Sparse Legendre expansions via ℓ1 minimization. Journal of Approximation Theory, 164(5), 517–533.**
一手预印本：`https://arxiv.org/abs/1003.0251`。
可借鉴：函数点值可以成为稀疏系数的线性测量，且采样分布与预条件十分重要。其随机多项式采样结果不自动适用于有限可行域上的自适应无放回采样。

**[C05] Baraniuk, R. G., Cevher, V., Duarte, M. F., Hegde, C. (2010). Model-Based Compressive Sensing. IEEE Transactions on Information Theory.**
DOI：`10.1109/TIT.2010.2040894`；一手预印本：`https://arxiv.org/abs/0808.3572`。
可借鉴：结构化支持族可比任意稀疏支持更有信息效率。不能对任意自建特征库声称线性样本复杂度。

**[C06] Ravikumar, P., Lafferty, J., Liu, H., Wasserman, L. (2009). Sparse Additive Models. JRSS Series B, 71(5), 1009–1030.**
DOI：`10.1111/j.1467-9868.2009.00718.x`；一手页面：`https://academic.oup.com/jrsssb/article/71/5/1009/7092930`；`https://arxiv.org/abs/0711.4555`。
可借鉴：函数分组、可加性和稀疏性可以组合。可加性本身不等于少数变量有效。

**[C07] Cohen, A., Migliorati, G. (2017). Optimal weighted least-squares methods. SMAI Journal of Computational Mathematics, 3, 181–203.**
DOI：`10.5802/smai-jcm.24`；期刊页面：`https://smai-jcm.centre-mersenne.org/item/SMAI-JCM_2017__3__181_0/`。
可借鉴：表示与采样测度应共同设计。其固定近似空间与独立采样条件不能被自适应结构选择悄悄替换。

## B. 不可忽视的相邻算法与新颖性边界

**[C08] Hazan, E., Klivans, A., Yuan, Y. (2018). Hyperparameter Optimization: A Spectral Approach. ICLR.**
官方页面：`https://iclr.cc/virtual/2018/poster/280`；一手预印本：`https://arxiv.org/abs/1706.00764`。
HARMONICA 已将正交多项式和压缩感知用于黑箱优化。“首次把压缩感知用于优化”不可作为本项目主张。

**[C09] Baptista, R., Poloczek, M. (2018). Bayesian Optimization of Combinatorial Structures. ICML, PMLR 80, 462–471.**
`https://proceedings.mlr.press/v80/baptista18a.html`。
BOCS 是组合结构建模与昂贵离散优化的直接对照；原任务并不等于本项目的物理机会约束任务。

**[C10] Oh, C., Tomczak, J., Gavves, E., Welling, M. (2019). Combinatorial Bayesian Optimization using the Graph Cartesian Product. NeurIPS.**
`https://papers.neurips.cc/paper_files/paper/2019/hash/2cb6b10338a7fc4117a80da24b582060-Abstract.html`。
COMBO 提供图结构组合建模对照。其变量图上的谱，不应与信号控制变量沿物理路网的谱不加说明地等同。

**[C11] Jain, A., Pal, S., Choudhary, S., Narayanam, R., Chopra, H., Krishnamurthy, V. (2026). Sparse Linear Bandits with Blocking Constraints. AISTATS, PMLR 300, 1108–1116.**
`https://proceedings.mlr.press/v300/jain26b.html`。
本轮检索确认：该文明确研究每个臂只能选择一次的稀疏线性 bandit。故“不重复＋稀疏学习”并非新空白。需比较其累积收益目标与本项目有限预算、物理机会约束、终端 Pareto 推荐的区别；不直接套用其 regret 率。本轮页面直接打开一度失败，论文信息由同一官方 PMLR 页面的搜索返回核对，尚未逐式审查全文。

**[C12] Kone, C., Kaufmann, E., Richert, L. (2025). Bandit Pareto Set Identification in a Multi-Output Linear Model. AISTATS, PMLR 258, 1189–1197.**
`https://proceedings.mlr.press/v258/kone25b.html`。
多输出结构化 Pareto 识别与最优设计的直接相邻工作。不能把共享特征、多输出和设计导向采样单独包装成原创。

**[C13] Kone, C., Kaufmann, E., Richert, L. (2025). Constrained Pareto Set Identification with Bandit Feedback. ICML, PMLR 267, 31342–31378.**
`https://proceedings.mlr.press/v267/kone25a.html`。
研究已知线性约束下的均值 Pareto 识别；不同于未知响应尾部概率约束。应借鉴替代实例、信息下界与识别任务的定义方法。

**[C14] Mukherjee, S., Xie, Q., Hanna, J. P., Nowak, R. (2024). SPEED: Experimental Design for Policy Evaluation in Linear Heteroscedastic Bandits. AISTATS, PMLR 238, 2962–2970.**
`https://proceedings.mlr.press/v238/mukherjee24a.html`。
说明异方差信息配置已有专门研究；目标是策略价值估计，不是本项目的机会边界与 Pareto 推荐。

## C. 无重复分布学习与诚实推断

**[C15] Kolar, M., Sharpnack, J. Variance function estimation in high-dimensions.**
一手预印本：`https://arxiv.org/abs/1205.4770`（2012 起的预印本记录）。
HIPPO 研究高维均值和对数方差的惩罚伪似然估计。本文仅借鉴模型与优化路线，不宣称其 oracle 性质覆盖当前序贯算法。

**[C16] Zhu, X., Sudret, B. Emulation of stochastic simulators using generalized lambda models.**
一手预印本：`https://arxiv.org/abs/2007.00996`；作者团队说明：`https://sudret.ibk.ethz.ch/research/past-projects/GeneralizedLambda.html`。
以结构化参数表示响应分布且不要求同点重复；用于尾部分布建模外部对照。

**[C17] Zhu, X., Sudret, B. (2023). Stochastic polynomial chaos expansions to emulate stochastic simulators. International Journal for Uncertainty Quantification, 13(2), 31–52.**
DOI：`10.1615/Int.J.UncertaintyQuantification.2022042912`；`https://arxiv.org/abs/2202.03344`。
通过潜变量与额外噪声表述随机响应分布，无须同点重复；可处理不止高斯单峰的分布。应优先作为外部统计基线，而不是先重新发明整套方法。

**[C18] Wasserman, L., Ramdas, A., Balakrishnan, S. (2020). Universal Inference.**
一手预印本：`https://arxiv.org/abs/1912.11436`。
可借鉴：用拆分／序贯预测似然构造有限样本推断。新版 T5 的预测似然比论证是标准思想的具体应用，不是独创定理；真正困难在大稀疏模型族的有效置信集计算和决策效率。

**[C19] Howard, S. R., Ramdas, A., McAuliffe, J., Sekhon, J. (2021). Time-uniform, nonparametric, nonasymptotic confidence sequences. Annals of Statistics, 49(2), 1055–1080.**
DOI：`10.1214/20-AOS1991`；`https://arxiv.org/abs/1810.08240`。
可借鉴：自适应与停止时有效的覆盖。不能把总体均值置信序列直接当成每个未观测设计的条件概率带。

## D. 实现与工程来源

**[C20] BoTorch 官方 Multi-Objective Bayesian Optimization 文档。**
本轮可读取的版本化页：`https://botorch.org/docs/v0.16.0/multi_objective`。
已核对 qLogNEHVI、qLogNParEGO 等接口存在；这不是宣称 v0.16.0 是当前最新版本。实验前固定可安装版本、源码 revision 和适配代码。普通预测可行性与物理机会约束不可混淆。

**[C21] SimOpt 官方 Facility Sizing 文档。**
`https://simopt.readthedocs.io/en/latest/models/facilitysizing.html`。
提供容量、随机需求和缺货概率机制。已知低维分布版本可有廉价概率计算，应作为机制基准，不应夸大其黑箱昂贵性。

**[C22] SimOpt 官方 Stochastic Activity Network 文档。**
`https://simopt.readthedocs.io/en/latest/models/san.html`。
提供任务网络和随机最长工期机制。原 SAN-2 文档约束是期望约束；新版建议的截止期机会约束是本项目另行声明的改造，不是原问题照搬。

## E. 本轮仓库核查

**[R-HEAD]** GitHub 分支 `ingolstadt21-case-study` 当前头提交已重新读取，仍为 `0dc83b5cb7465c1d17f3813c62040c0d832203bc`。

**[R-PLAN]** `GPR_KG_Code/POSLS_KG_RESEARCH_AND_UNIFIED_EXECUTION_PLAN_20260829.md`，本轮重新读取第 1–210 行，确认每点一次、公开结构族、均值污染、成熟度和共享稀疏制度。

**[R-REVIEW]** 用户指定的原始 Markdown 报告已完整读取。其 R1–R13 证据索引和负结果在更新版中保留。本轮没有重跑仓库优化器或 SUMO，也没有重新逐式审核原报告列出的所有旧文献。

## F. 创新主张检查表

| 不足以成立的主张 | 需要进一步完成的增量 |
|---|---|
| 首次使用压缩感知优化黑箱 | 比较 HARMONICA／BOCS 后，说明机会概率与终端决策带来的新问题 |
| 首次稀疏地处理每点一次 | 比较 Blocking Bandits 后，给出新的机会可行推荐任务及信息容量结果 |
| 首次无重复估计响应分布 | 对比 HIPPO、GLD 与 SPCE，证明新信息配置的实际价值 |
| 首次正交特征或图谱 | 证明该表示来自工程语义，实际改善受限信息与可靠推荐 |
| 有效 e-process 即顶刊理论贡献 | 给出可计算的稀疏置信外包、非平凡性能上界或新的决策复杂度 |
