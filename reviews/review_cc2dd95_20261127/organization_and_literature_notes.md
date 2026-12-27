# OR-v7 论文组织、文献定位与英文应用稿专项审阅

审阅对象：提交 `cc2dd95` 的 `s_hetmoo_2026/paper/or_v7_20261127/`。本专项只读生产稿；没有改写生产 LaTeX、重新仿真或选择新的比较条件。以下英文是供整合审阅使用的原创编辑稿，不是已经应用的修改。

## 1. 总体判断

这轮组织调整有实质进步。主文已经形成“问题与条件信念模型—参数学习与分配算法—数值证据”的链条，完整证明集中在 EC，算例设定和比较方法细节也有对应位置。`main_sec1_to_4.tex` 第 95 行明确采用 Ankenman 等的先条件模型、后未知参数估计顺序；EC 算法开头明确采用 Salemi 等的模块化表达。两处都能在实际内容中找到对应，不能评为仅贴了文献标签。

但“已经绝对分开”不是合适的审稿标准。算法中使用的估计步骤、重筛频率原则、固定参数下的更新公式属于方法；具体预算、算例参数、随机种子和比较方法配置属于实验。方法与其紧邻性质放在一起是合理的；完整推导放 EC。当前这条边界大体成立，真正需要改善的是层次和阅读负担，并非把所有理论另拆一章、把所有实现细节全部赶出主文。

核心叙事应当是：在大规模离散空间中，物理机会约束使设计相关方差成为决策量；跨设计结构共享和适量复测共同支持有限预算下的可行帕累托近似。方差估计、探索与复测、最终确认都服务于这条主线。当前引言与摘要仍把太多修复细节、统计部件和理论分类同时置于前景，削弱了这条主线。无需为改善叙事新增实验。

## 2. 两篇已发表 OR 标的：身份、全文与实际精读

选择原则是方法关系紧密，而不是强行找标题中同时包含双目标、异方差和机会约束的文章。第一篇对应随机仿真的信念模型、未知噪声与实验设计；第二篇对应巨大离散域、跨点学习、算法和数值证据的组织。它们都是正式发表于 *Operations Research* 的方法论文；这里的“最近邻”指这两个方法维度上的近邻，并不宣称已经证明它们是所有文献中唯一最近的两篇。

### 2.1 Ankenman, Nelson, and Staum

Bruce Ankenman, Barry L. Nelson, and Jeremy Staum. **Stochastic Kriging for Simulation Metamodeling.** *Operations Research*, **58**(2), 371–382, 2010. DOI: [10.1287/opre.1090.0754](https://pubsonline.informs.org/doi/10.1287/opre.1090.0754)。出版页显示 2009 年 online-first，但卷期和版权年份为 2010；本稿使用 2010 合理。[作者机构公开的正式全文](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf)。

精读覆盖全文正文 §1–§5，包括 §2.1/2.2、§3.1–3.3 和全部数值说明，依据 12 页期刊排版全文。以下是压缩的结构摘要：

| 正文章节 | 文章中的组织功能 |
|---|---|
| §1 Introduction | 应用需求、仿真开销、已有建模路线与双重不确定性缺口，最后交代论证顺序。 |
| §2 The Metamodel | 先固定参数建立预测模型，再用小例子解释噪声相关性和采样位置的影响。 |
| §3 Parameter Estimation | 依次处理仿真方差、模型参数和实验设计，使理想公式转为可实行方法。 |
| §4 Illustration | 先说明所考察问题，再给配置、图形与重复实验；区分已知噪声和估计噪声。 |
| §5 Conclusions | 用已有分析和数值观察限定后续问题。 |

它直接支持本稿的“条件模型先行、估计随后”组织，但不是双目标机会约束优化算法的同题比较对象。

### 2.2 Salemi, Song, Nelson, and Staum

Peter L. Salemi, Eunhye Song, Barry L. Nelson, and Jeremy Staum. **Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms.** *Operations Research*, **67**(1), 250–266, 2019. DOI: [10.1287/opre.2018.1778](https://pubsonline.informs.org/doi/10.1287/opre.2018.1778)。精读的是 [Lancaster 机构库开放作者全文](https://eprints.lancs.ac.uk/id/eprint/141688/1/GMRF4DOvS_final.pdf)，29 页作者稿；出版身份与页码由出版页核对，不把作者稿页数误报成期刊页数。

精读覆盖正文全部五节及结尾讨论；本地留存公开论文与文本于本审阅目录 `literature/Salemi_2019.{pdf,txt}`。

| 正文章节（作者稿页码） | 文章中的组织功能 |
|---|---|
| §1，2–4 页 | 从离散仿真优化及停止推断的需求，进入空间共享模型的动机。 |
| §2，4–10 页 | 模型、条件更新、决策准则及停止解释逐层建立。 |
| §3，10–12 页 | 算法、稀疏计算和收敛条件紧邻陈述。 |
| §4，12–14 页 | 以计算规模引出多分辨率扩展和相应性质。 |
| §5，14–26 页 | 先声明实验问题，再分别检验有限预算表现、推断、规模与高维概念验证。 |

它与本稿共享大离散域和跨设计学习动机；但其单目标和最优性差距推断不同于本稿的双目标物理机会约束。其高维例子已有 15 维、约十亿方案，不能归为仅支持可枚举中小域。

### 2.3 对本稿的实际吸收，而非照搬

从以上两篇选取的是可通用的论证功能：先告诉读者为什么需要某个对象，再定义对象；紧接着说明它如何改变采样或推荐；最后用有明确问题的实验检验它。不是逐句替换术语，不复制独特段落。下面的结构、段落和英文均针对本项目重新撰写。

本轮不能据上述结构相似性认定“抄袭”，也不能只凭零未定义引用等技术指标认定文字和归因完全正确。可以确认的是结构借鉴有合理依据；仍存在下述具体文献能力概括和来源映射需要纠正。

## 3. 与 Tan Word 原稿的继承关系

审阅使用既有 Word 提取资产 `reviews/review_0acef13_20261127/tmp/tan_source_1.txt` 至 `tan_source_4.txt`；其中最终题为 *A probabilistically constrained bi-objective simulation-based stochastic optimization* 的 Word 文稿提取见 `tan_source_2.txt`。其主线是：Introduction（背景/贡献）—Literature review—具体交通问题—GPR/参数信念/VEPM/KG—合成与交通实验—Conclusion，附录放算法和算例。

OR-v7 保留了背景、贡献、文献、模型、算法、实验、结论的熟悉顺序，且把交通专用问题抽象成一般问题，再以两个新算例展示。这种提升层级是合理的，不需要把新主文退回到以交通应用先行的原结构。旧稿可继续提供 SO、parametric belief、simulation replication、non-dominated solutions 等专业术语和自然段逻辑；旧稿中的过度概括和不够准确的表达不应被当作必须遵循的标准。

需要明确：Tan 原稿已经研究概率约束、双目标、大离散域和未知异方差，并以特征空间分区共享方差信息。新工作的突破应落在结构化稀疏方差估计、复测信息利用、不同采样行动的协调和更强的实证范围，而不能叙述成“原方法没有异方差，现方法首次考虑异方差”。

VEPM 在 `tan_source_1.txt` 中确实展开为 *variance estimation parametric model*；最终 Word 则写成 *variance estimation scheme based on a parametric model*。本轮采用前一短语有原始资产依据，不应再次制造缩写错误。真正需补的是 POSLS-KG (VEPM) 的来源映射：主文目前主要给 Negoescu 2011/Zheng 2022，EC 已解释它与 Zheng 的区别，但尚未清楚标明哪些部件继承 Tan 项目。建议在复现说明中列出 Tan Word/Matlab 的具体资产版本和本稿适配；若主文需要引用未发表前作，应按真实作者、题名和未发表身份列出，而不把 VEPM 归到并未提出该实现的文献。

## 4. 需要处理的具体文字与组织问题

### 4.1 文献定位与计数：应改正，均不需要重跑

1. **qNEHVI 被误称为 log-space 方法。** `main_sec1_to_4.tex` §2.3 第 64 行把 qNEHVI 和 qLogNEHVI 一起称作 log-space noisy formulations。Daulton 等原文建立的是对潜在前沿不确定性积分的 noisy EHVI；Ament 等才处理 log-space 数值稳定化。这是明确的小型技术表述错误。可替换为：

   > Noisy expected hypervolume improvement integrates uncertainty in the latent Pareto frontier, whereas logarithmic reformulations improve the numerical behavior of improvement-based acquisition functions. We use the qLogNEHVI implementation in BoTorch as one comparator.

   分别引 [Daulton et al. 2021 官方全文](https://proceedings.neurips.cc/paper_files/paper/2021/file/11704817e347269b7254e744b5e22dac-Paper.pdf) 和 [Ament et al. 2023 官方全文](https://papers.nips.cc/paper_files/paper/2023/file/419f72cbd568ad62183f8132a3605a2a-Paper-Conference.pdf)。

2. **Table 1 把方法家族能力与本项目配置混在一起。** Noisy MOBO 一行将 qNEHVI/qLogNEHVI 一律标为 Homoscedastic、Mean-only，不能据本项目的 surrogate 配置推断 acquisition family 的能力上限。Daulton 原文允许给每次观测提供噪声协方差；物理机会约束是否被构建则取决于所建响应模型和可行性定义。更稳妥也更有信息量的列是“主要建模/分配贡献”和“与本文所需机制的差别”。对本项目具体实现的噪声/约束配置，另列在实验配置表。

3. **Table 1 对 Salemi 的分类过粗。** `Moderate / Enum.` 把空间随机场搜索与枚举 R&S 放在一行，损害前作能力的准确呈现。应分开两类；Salemi 的区别是单目标、格点精度结构和最优性差距准则，而不是“不能处理巨大域”。

4. **摘要比较方法数量错误。** 当前 abstract 的 “all nine comparators” 与合成实验九个总方法（主方法加八个比较方法）不一致。§5.1 的 eight comparators 已正确。案例段落 “ten comparator policies” 也应按十个总方法、九个比较方法表达。建议摘要直接用 “the compared methods”，在实验配置中给准确名单，避免摘要承载无助于结论的计数。

5. **不必要的排他性措辞。** §2.1 “global metamodels are indispensable” 比证据更强；§2.2 “unstructured variance GPs ... require ... sparse structural dictionaries” 暗示唯一解决路径。改为适用于本研究预算下的明确动机：全局共享有价值，所提结构正则化减少需由有限复测估计的自由度。这样保留创新性而不贬低现有方法。

### 4.2 主线表达与段落配置：建议精进

- **摘要和贡献段压缩组件清单。** 低权重零方差处理、singleton direction、冻结核参数、确认前刷新、若干定理名称都重要，但属于方法机制或正确实现，不应在摘要与贡献段逐一争夺主线。三个贡献分别对应方差学习、分配/确认和证据，每个用两三句即可。
- **把“修复记录”还原成科学对象。** 主文 §5.1 出现 0/5,400 和 349,540 次无异常回退的 archive-level verification 叙述。这是复现证据，保留在复现档案或 EC 中恰当位置；主文要说明独立评估、可行性准则和有效比较，不需要叙述如何清理历史资产。
- **理论性质紧邻算法决策，证明集中 EC。** 当前总和恒等式解释为何不应损失总体纯误差；条件秩一公式解释复测信息价值；有限样本 veto 分析解释其区分能力。让这些性质服务于对应算法步骤。不要把一列互不衔接的定理名称当作“理论闭环”。
- **每个实验段先给结论，再给证据和解释。** ED/Microgrid 段目前多处列出全部比较方法的均值、原始 p 值、调整 p 值。这些应主要由表承载。主文应先说在哪个预算、哪种质量定义下有优势，是否有经多重比较支持的差异，再说风险代价；一个句子不能把“均值较优”和“统计显著”合并。
- **保留不利结果并让它们回答问题。** 无复测变体某些 HV 更高、工程案例未全面达到安全推荐、Microgrid 对外部方法的均值优势不等于全体显著，这些不是自贬，而是解释质量与风险的实际代价。集中在结果解释和一处 scope 段落即可，不必每段重复免责声明。
- **术语边界。** independently evaluated / post-optimization validation 是科学表述；archive receipts、commit、gate、stage acceptance 等属于复现档案。Stage 1/2/3 若确实是算法阶段可保留，不能与项目验收阶段混用。

## 5. 建议直接采用的章节与自然段安排

保持现有六节骨架即可，无需为了形式重写整篇或改变实验规模。

| 位置 | 调整后的内容顺序与自然段任务 | 当前材料如何处理 |
|---|---|---|
| Abstract | 问题/预算 → 方差与复测困难 → 两个核心机制 → 主要实证发现及质量风险权衡 | 用第 6 节应用稿替换组件长链；不放回执和精确排名个数 |
| §1 Introduction | ①经营决策；②物理风险与均值不确定性区别；③为什么已有方法组合仍留下问题；④方法思想；⑤三项贡献；⑥证据和行文路线 | 合并重复挑战陈述，保留两个算例动机；把组件细节移到 §4 |
| §2 Related literature | ①大离散域与跨设计共享；②异方差学习与复测；③多目标/物理机会约束；④明确本稿与 Tan 的增量 | 修正 qNEHVI 与表格家族归类；删绝对化必要性判断 |
| §3 Problem and conditional model | ①问题及评价对象；②物理概率与预测不确定性；③公共结构与条件 UK；④推荐/学习目标的连接 | 不放具体算例参数；明确 Gaussian 等价与非正态工作近似的层级 |
| §4 Estimation and sequential allocation | ①一段全算法概览；②初始复测设计；③均值/方差更新；④新点和复测分配；⑤终端确认；⑥统一列清条件性质和自适应规则的关系 | 证明留 EC；正确同步描述以状态一致性原理呈现，而非历史 bug 名称 |
| §5 Numerical experiments | ①要回答的三个问题与共同评价定义；②合成主结果；③机制消融与结构/噪声变化；④两个操作案例；⑤预算分配与成本 | 表放全比较，正文精选解释性对比；保留 adverse findings |
| §6 Conclusions | ①方法带来的决策能力；②本轮证据支持的实证范围；③一个集中 limitations 段；④由实际不足导出的后续方向 | 不宣称普遍可靠识别真前沿；不增加泛化实验承诺 |
| EC A | 四个算法模块、输入/输出、更新与计数语义 | 保留模块化伪代码，避免用调度器/提交语言解释算法 |
| EC B | 与主文性质逐一对应的假设、证明、适用范围 | 形式化脚本回执放复现档案；主文数学命题仍需完整自身成立 |
| EC C | 算例/基线配置、全部预算表、补充图、独立评估规则 | 解释原方法和本项目适配差异；精确计数在这里统一 |

## 6. 原创英文应用稿

以下文字直接针对当前论文撰写，不复用两篇标的论文的句子。摘要的数值性内容只取当前主文已经报告的定性汇总；不新引入结果。根审阅若发现数值源另有冲突，应一并调整相关结果句。

### 6.1 Abstract 替换草稿

Operational planning often requires balancing two expected performance measures while limiting the probability of a physical constraint violation. When decisions lie in a large discrete space and simulation noise varies across designs, a limited evaluation budget must support both spatial learning and replication. We develop a structured heteroscedastic simulation optimization method that shares information through public coordinate, spectral, and graph dictionaries. Replicated designs provide pure-error information for sparse variance estimation, while a post-pooling scale adjustment preserves aggregate within-design variation. The resulting surrogate guides new-design evaluations and replication, followed by a confirmation procedure for candidate Pareto solutions. We derive conditional update identities and fixed-sample properties that explain these components, and evaluate the adaptive procedure empirically. Across ten synthetic problems with up to fifty decision variables, the method attains the lowest average infeasible recommendation rate at moderate and large budgets and the highest average feasible hypervolume among the pooling method and six external comparators. Emergency-department staffing and battery-microgrid dispatch studies further show favorable mean feasible hypervolume relative to the external comparators. The results identify where structured variance learning and replication improve finite-budget decisions and where residual feasibility errors and quality–risk trade-offs remain.

### 6.2 Introduction 前四段替换草稿

Operational planning problems frequently require a choice among discrete schedules whose consequences can only be evaluated by stochastic simulation. A hospital may trade staffing expenditure against patient delay, while an energy operator may trade operating expenditure against emissions. In both settings, a plan can also be unacceptable if a physical service or capacity limit is exceeded too frequently. The resulting problem is to approximate the Pareto frontier of two expected objectives subject to an individual-replication chance constraint. Evaluating only a small fraction of a large discrete decision space makes the allocation of simulation effort central to solution quality.

Two forms of uncertainty affect this allocation. Limited data leave uncertainty about mean responses at unvisited decisions, while intrinsic simulation variability determines the probability of a physical constraint violation. Replication reduces the former and helps estimate the latter; it does not remove the physical variability of the system. A method that shares only mean information, or pools substantially different noise levels, can therefore rank candidate plans well while misclassifying their feasibility. Conversely, allocating too much of the budget to confirmation can leave useful regions of the trade-off surface unexplored.

Existing methods provide important parts of a solution. Stochastic kriging and heteroscedastic Gaussian processes model noisy response surfaces and support adaptive replication. Discrete simulation optimization exploits relationships among alternatives, while multi-objective Bayesian optimization searches for improving trade-offs. The setting considered here combines these requirements with structured, high-dimensional discrete decisions and a physical tail constraint. Our focus is how to use publicly specified structure and replicated observations together when the available budget supports accurate direct evaluation at only a limited number of designs.

We address this question with a sequential method that links structured variance learning to exploration and replication. An initial design combines replicated anchors with broader spatial coverage. A sparse variance model learns from within-design variation, and a scale adjustment preserves its aggregate pure-error information after pooling. Mean and variance predictions are updated consistently before they guide further evaluations. New-design search then competes with replication, and a terminal confirmation procedure concentrates remaining effort on the candidate Pareto set. This organization connects each use of simulation effort to the quality and feasibility of the final recommendations.

编辑整合时分别在第三段相应句后恢复 Ankenman、Binois、Salemi 与相关多目标文献引文；原稿内已定义的 S-HetMOO 缩写在第四段首次出现处补入。第一段的两个算例概述不需要加入未经数据支撑的现场效果。

### 6.3 三项贡献替换草稿

Our first contribution is a structured approach to variance learning under sparse replication. Public feature dictionaries permit information sharing across designs, replicated anchors separate within-design variation from mean-model error, and an exact scale adjustment preserves aggregate pure-error sums of squares after pooling. These components address complementary estimation problems rather than treating all residual variation as simulation noise.

Our second contribution is a coordinated allocation procedure for probabilistically constrained bi-objective search. The procedure updates its surrogate consistently, compares new-design search with replication, and uses the remaining budget to confirm prediction-distinct candidate solutions. Conditional update identities and fixed-sample analyses explain the information supplied by these operations; the performance of their adaptive combination is evaluated numerically.

Our third contribution is an empirical characterization of the resulting quality–risk trade-off. Synthetic problems vary structural alignment and noise behavior, and two operational simulation studies examine staffing and dispatch decisions. Comparisons and component ablations report feasible hypervolume, feasibility errors, and evaluation effort together, so that gains in frontier quality can be distinguished from gains obtained by retaining less reliable recommendations.

### 6.4 §3 → §4 过渡

The preceding model describes prediction conditional on the selected features and estimated covariance parameters. A sequential algorithm must also learn these quantities and decide where additional observations are most useful. We next describe the initialization, estimation, and allocation procedures that implement this model. The conditional identities are used at the current fitted state; the subsequent empirical study assesses the complete adaptive procedure.

### 6.5 §4 → §5 过渡与实验问题

The analysis identifies the information preserved by the variance estimator and the effect of replication on a fixed fitted model. It does not determine the finite-budget behavior of the complete adaptive search. The numerical study therefore examines three questions: whether the proposed estimator improves the quality and feasibility of the recommended Pareto approximation; how replication and terminal confirmation change that trade-off; and how these effects depend on structural alignment, noise behavior, and the evaluation budget. The same reporting conventions are used for the synthetic problems and the operational studies, with their respective feasibility evaluations specified below.

### 6.6 工程结果的写法模板

For the microgrid study, the proposed method has higher mean strict feasible hypervolume than the external comparators at the reported budgets. At the largest budget, however, the multiplicity-adjusted pairwise tests do not establish a difference against every comparator. The pooling and unreplicated variants also retain advantages in some quality–risk comparisons. These results show a useful shift in the observed trade-off, rather than uniform dominance across all methods and criteria.

此段适合放在 Microgrid 表后；应保留原表的全部数值和不利比较，并由根审阅核对“各预算均值”范围。它区分样本均值排序与推断结论，同时不会把优势写没。

### 6.7 结论开头替换草稿

This study develops a structured heteroscedastic approach to probabilistically constrained bi-objective simulation optimization over large discrete decision spaces. Its central idea is to use cross-design structure and replicated pure-error information jointly, then allocate the remaining simulation budget between discovering trade-offs and confirming candidate solutions. The numerical results show favorable quality–risk trade-offs in the settings studied and explain how these trade-offs change when structural assumptions, noise behavior, or replication policies change.

## 7. 本专项的有界修改与验收

先改正 qNEHVI 归类、方法数量、Table 1 家族概括和 Tan 来源映射；这些改变准确性，不改变算法与已有数值。随后按第 5 节重排/压缩引言、方法过渡和结果段落，采用第 6 节适用的英文草稿，保留全部不利结果。最后只核对本轮实际修改触及的引文、数字指向、术语和 PDF 排版，不重复做全套科学重算。

通过标准是读者可以明确说出本稿的中心问题、三个实际贡献、每个实验回答的问题，以及均值优势和统计支持的区别；不能用关键词扫描或“0 issues”替代这项编辑判断。本专项未发现必须因组织问题新增算例或重跑仿真的理由。
