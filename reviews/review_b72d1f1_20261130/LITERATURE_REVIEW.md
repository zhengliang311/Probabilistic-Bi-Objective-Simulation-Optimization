# OR-v10 本地文献盘点、期刊写作对标与谱系核查

审阅对象：提交 `b72d1f1` 的论文组织与相关文献定位。文献目录：`E:/从Dell移动到X1/OR-JOC文献`。审阅日期：2026-11-30。本报告不修改原文献、生产稿、算法或实验结果。

## 1. 结论

当前论文选用 Ankenman–Nelson–Staum 的 stochastic kriging 与 Salemi–Song–Nelson–Staum 的 GMRF 离散仿真优化作为两篇 OR 主标的是合理的：前者提供“随机响应模型—未知参数估计—设计与复制配置—数值说明”的逻辑；后者提供“巨大离散域的统计学习—序贯搜索—可计算实现—有限预算证据”的逻辑。最直接的 IJOC 双目标离散近邻是 Cooper–Hunter–Nagaraj (2020)，而轨迹图的评测口径应以 Eckman–Henderson–Shashaani (2023) 为重要参照。

本轮最有价值的文献定位不是声称前人没有处理大域、异方差或复制，而是说明本项目将跨设计均值与方差学习、新点与复制配置、物理机会约束下的终端推荐连接起来，并用同一有限预算评价这个连接是否改善返回集合。rGMIA 的结论明确把复制数量与搜索进展之间的配置作为仍需解决的问题，这比泛泛声称“现有方法无法处理巨大离散域”更准确，也更有说服力。

发现一项应修改的真实谱系问题：代码仍明确标注 Tan GPR-KG + VEPM 的直接来源，OR-v10 稿件却删去了 OR-v8 对真实未发表 Tan 前稿的引用，并出现两种不一致的 VEPM 全称。这会影响比较器来源透明度，应恢复准确归属；无需因这一文献问题重跑实验。未据此推断作者动机或认定作弊。

## 2. 盘点与阅读范围

目录内共有 **167 个 PDF 文件**。已逐个提取题名、期刊标识和全文文本并筛选，识别 **41 篇不同的 OR/IJOC 主论文：11 篇 OR、30 篇 IJOC**。它们对应 49 个本地 PDF 实例（8 个重复副本），另有 1 份相关电子补充材料，合计 50 个目标期刊相关 PDF。41 篇代表文件合计 800 个物理 PDF 页，包含下载封面、作者稿和附录，不等同于 800 个正式出版正文页。其余 117 个 PDF 不属于该组，不能因为文件夹含“OR”或文章题目含 optimization 就归为这两刊。

四个压缩档案已列目录核对：`2023年多精度仿真问题.rar`、`2024异方差仿真优化.rar`、`仿真优化基础.rar` 及量化分位数论文的 `ijoc.2020.1049.sm1.zip`。前三者所含目标期刊论文在散装目录已有，最后一项为源码/图形依赖；未发现新增不同的 OR/IJOC 主论文，未全量解压大档案。

全部代表论文均已进行全文文本层面的结构定位，并逐篇阅读摘要、引言/研究动机、方法与理论章节组织、数值实验安排、图表说明及结论关键段落；下面逐篇记录可取用的组织经验。**两篇 OR 主标的另做逐页阅读全文与代表图页目检；41 篇的全部证明没有逐行重新证明。**因此，本报告是系统文献与写作对标，不把文本提取成功或标题匹配称为全部数学正确性核验。完整提取文本与文件路径保存在同目录 `literature/inventory.json`、`NNN.txt`，41 篇可读列序文本为 `NNN_reading.txt`。

若干本地文件是旧作者稿。尤其 Nelson 等的 input-model averaging 本地稿为 2017 年四作者稿，正式论文为 2021 年、五作者；Bertsimas–Stellato 的本地在线优化稿是 2020 年旧稿，正式 IJOC 论文发表于 2022 年；Delage–Saif 本地稿为 2018 年，正式卷期为 2022 年。下文用 DOI 定位最终论文，不把本地封面日期自动当作最终出版年。元数据不齐全处不编造卷期页码，完整参考文献核对由本轮主审报告另列。

本次线上发现与核实使用出版商、作者主页及公开学术机构全文库，没有声称直接检索了 Google Scholar 全库。阅读风格可以学习，原句和大段结构不机械复制。

修订稿 71 个引用 key 的逐项论述支持性另见 [CITATION_SUPPORT_REVIEW.md](CITATION_SUPPORT_REVIEW.md)，覆盖当前 126 处引用挂接。补核中确认 Gelbart 等 (2014) 原文已经以二项似然处理所需成功概率，修订副本因此明确承认该先例，并把本文定位于连续异方差响应的结构共享与预算配置；医疗排班引文和 Chen–Zhou 均值表面实验设计的挂接也已据原文收窄。该逐引文文件区分全文、相关段落和原始摘要/目录阅读，没有把 71 项题录核对冒称 71 篇全文精读。

## 3. 两篇 OR 主标的的深度映射

### 3.1 Ankenman, Nelson, and Staum (2010)

**Stochastic Kriging for Simulation Metamodeling. Operations Research 58(2):371–382.** DOI：[10.1287/opre.1090.0754](https://doi.org/10.1287/opre.1090.0754)。本地代表 `050`；[作者提供的正式全文](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf)。出版商在线日期为 2009 年 12 月，卷期年份为 2010 年，引用应避免两种日期混写。

**叙事推进。** 引言 pp.371–372 先解释仿真为何有价值、为何逐次运行成本高，再提出需要响应曲面替代。接着指出随机仿真同时包含系统内部随机性与未知均值曲面的不确定性，异方差使两者不能混为一个误差项。贡献由这个问题自然产生，未靠罗列核函数、优化器和工程检查来制造创新。

**数学组织。** §2 pp.372–375 从熟悉的回归/确定性计算机试验逐步引出随机仿真元模型。先定义随机量与协方差，再给条件已知参数下的预测公式，并用两个点、排队模型等可理解的例子解释相关性与复制为何重要。§3 pp.375–378 再处理实际未知参数：先列统计条件，再分别估计内部方差、模型参数和设计配置。公式后的文字说明哪一项是噪声、哪一项是跨设计信息、哪一项影响评价分配，而非公式连续堆叠。

**数值与理论的关系。** §4 pp.379–380 在展示结果前交代实验目的：说明方法、考察估计噪声的影响、考察误差估计质量。用有解析真值的模型解释机制，用多次独立重复展示结果分布；发现误差估计偏低时明确报告。其条件已知参数代数结果与实际估计参数的经验表现是两层证据，不互相替代。§5 p.381 用结果与研究延伸收束。

**图表风格。** 曲线、真值、观测均值、误差条使用可区分线型/点型，图注说明各对象。比较 achieved IMSE 与 estimated IMSE 时用同量纲坐标与对角参照线；不是仅展示拟合曲线漂亮。已目检本地第 10 页图形，字号与线型简洁、两类误差含义清楚。

**对本项目的具体取用。** 主文模型节应先给物理随机响应、均值、内在方差与机会约束；代理节再定义估计量和后验量。均值预测、均值预测方差与响应方差须分别说明。固定模型下的 UK/秩一恒等式置于相应机制之后，选模、重筛与终端混合规则另给实际定义。Lean 验证的是哪些标量恒等式应进入复现说明，不应占据引言核心创新。原论文证明不能自动替代本项目自适应选模后的保证。

### 3.2 Salemi, Song, Nelson, and Staum (2019)

**Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms. Operations Research 67(1):250–266.** DOI：[10.1287/opre.2018.1778](https://doi.org/10.1287/opre.2018.1778)。本地代表 `101`。

**叙事推进。** 引言以整数有序决策仿真优化为对象，明确比较有限备选选择与可扩展随机搜索各自能解决什么；由大域搜索缺少统计推断引出 GMRF。三项贡献围绕统计表示、多分辨率搜索与可解释的停止信息，均与核心难点对应。

**章节安排。** §2 先介绍 GMRF 的邻域和精度矩阵，并用图说明局部条件依赖，再建立带噪声观测模型、已访问/未访问点划分与条件分布；随后定义完全期望改进和最优性间隙推断。§3 给点层算法及计算方法，再给渐近性质。§4 因大域计算瓶颈而引出多分辨率版本，配机制示意图、算法和理论。§5 集中进行实证，方法章节不夹带某个测试问题上的胜负数字。

**实验结构。** 实验先声明目的，再分库存、扩大离散域和高维示例展开。库存实验比较模型与采样准则的组合，保持初始化可比；固定预算表现和按统计准则停止的表现分开。图分别回答终端质量分布、随实际仿真评价变化的进度、评价在空间中的分配；表同时给质量、访问设计数、复制成本及标准误。读者能判断优势来自搜索、统计学习还是成本分配，不只看到一项均值获胜。

**值得直接采用的透明图示范式。** Fig.3 图注明确给出三个被裁出显示范围的离群值，未让裁切隐形。Fig.4 图注明确说明一条曲线因与另一条几乎重合而未画出。Fig.5 用单独的空间图解释评价分配；这比把拥挤曲线全部叠在同一坐标上更清楚。已目检本地第 11–12 页。我们的裁切、不可计算值、空返回集、共线算法或省略曲线，也必须在图注或相邻表中给出相应人数/条件，不能靠读者猜测。

**对本项目的具体取用。** §算法开头用一段话说明三项决策：从何处共享信息、下一次评价在哪里做、终端返回哪些点。§实验开头列三个科学问题并使小节一一回答。HV、GD、IGD 的曲线必须区分同一运行前缀的轨迹与分别配置总预算后的终端结果；不同算法若没有同种快照，不制造虚假的逐步公平对比。图轴应计实际仿真响应数；新设计数与重复数可以放一张机制图或 EC 表。该文的全局收敛/停止结果依赖自己的有限域和模型条件，不能移植为本项目一般黑箱的保证。

### 3.3 最直接 IJOC 邻居与评测补充

**Cooper, Hunter, and Nagaraj (2020), Biobjective Simulation Optimization on Integer Lattices Using the Epsilon-Constraint Method in a Retrospective Approximation Framework, IJOC 32(4):1080–1100**，[10.1287/ijoc.2019.0918](https://doi.org/10.1287/ijoc.2019.0918)。该文先区分决策空间有效集和目标空间前沿，再以样本路径问题与 retrospective approximation 组织算法，最后在理论和数值实验中研究局部有效集。它是“离散、随机、双目标”的直接近邻，比仅因标题含 Bayesian 或 multiobjective 而列入的文献更应在综述占据实质位置。其 Fig.11–12 对 1,000 次独立运行给 coverage error 的分位数，并写明总仿真预算；本项目无需照搬其重复数，但应借鉴明确误差对象、预算和分位数母体的方式。

**Semelhago et al. (2021), Rapid Discrete Optimization via Simulation with Gaussian Markov Random Fields, IJOC 33(3):915–930**，[10.1287/ijoc.2020.0971](https://doi.org/10.1287/ijoc.2020.0971)。其 §8 明确讨论 EI/CEI 不直接衡量仿真成本与后续搜索进展，并指出每轮复制配置仍需研究。这给本项目提供一个真实而具体的研究动机：共享异方差学习能否改善有限预算下的新点—复制配置与可行前沿质量。无需声称前人只做同方差或不能访问大域。

**Eckman, Henderson, and Shashaani (2023), Diagnostic Tools for Evaluating and Comparing Simulation-Optimization Algorithms, IJOC 35(2):350–367**，[10.1287/ijoc.2022.1261](https://pubsonline.informs.org/doi/10.1287/ijoc.2022.1261)。文章分别定义进度曲线、积分表现、达标时间等，并讨论 budget-specific solvers 与两层仿真评测。本项目的重点是借用清晰口径，不是再加一批指标或无限延长预算。已经具备 HV/GD/IGD 的原始保存信息即可复算；没有保存的前缀不能用终端点集倒推。

## 4. 41 篇目标期刊论文逐篇结构与取用判断

以下编号可直接对应 `literature/inventory.json` 与全文文件。每篇均给题名/DOI，避免把未核实的旧稿日期当作正式出版信息。后面的“取用”是对本项目写作的判断，并非要求扩大实验或新增比较器。

### 004. SimOpt: A Testbed for Simulation-Optimization Experiments（IJOC）

DOI：[10.1287/ijoc.2023.1273](https://doi.org/10.1287/ijoc.2023.1273)。

从问题与求解器规范进入性能度量，再讲使用场景、软件设计及随机数流。均值进度、终端分布、曲线面积和达标表现分别回答不同问题。取用：主文解释评测对象与独立重复，复现档案记录软件接口；它是软件论文，命令行和界面图不宜搬进本项目算法主文。

### 005. Diagnostic Tools for Evaluating and Comparing Simulation-Optimization Algorithms（IJOC）

DOI：[10.1287/ijoc.2022.1261](https://doi.org/10.1287/ijoc.2022.1261)。

以实验设计为基础，依次建立进度曲线、汇总表现、达标概况和不确定性估计，再讨论预算相关求解器。取用：每条曲线明确推荐集、真实评价次数、聚合方法与失败/空集处理；禁止把不同总预算独立运行拼为同一运行的迭代轨迹。

### 006. Finite Difference Gradient Approximation: To Randomize or Not?（IJOC）

DOI：[10.1287/ijoc.2022.1218](https://doi.org/10.1287/ijoc.2022.1218)。

这是短篇 Challenge 文章，以问题条件、有限差分、随机方向、比较讨论推进，重点是条件下的权衡，不提供单一普适赢家。取用：评价成本按真实调用计数，结论说明比较条件；不能把这种短评结构当成完整算法论文模板。

### 007. Gradient-Based Simulation Optimization Algorithms via Multi-Resolution System Approximations（IJOC）

DOI：[10.1287/ijoc.2023.1279](https://doi.org/10.1287/ijoc.2023.1279)。

从系统近似与梯度估计定义进入误差及收敛，再扩展多分辨率方法，最后比较仿真效率。取用：数学假设分别属于原系统和近似系统，不能跨层混用；多分辨率资源的概念不等于调度器并行分片。

### 008. Distributionally Constrained Black-Box Stochastic Gradient Estimation and Optimization（OR）

DOI：[10.1287/opre.2021.0307](https://doi.org/10.1287/opre.2021.0307)。

围绕概率单纯形中的黑箱决策定义估计器，以矩条件、偏差/方差、构造方法和随机逼近实验逐层推进。取用：先精确界定约束对象，再列方法。题名的 distributionally constrained 不是本项目的物理机会约束，不宜作为直接处理同一问题的证据。

### 010. Reference Vector Assisted Candidate Search with Aggregated Surrogate for Computationally Expensive Many Objective Optimization Problems（IJOC）

DOI：[10.1287/ijoc.2022.1260](https://doi.org/10.1287/ijoc.2022.1260)。

从多目标覆盖难点进入参考向量与候选生成机制，再给整体算法、性质、合成和应用实验。图中对最好/最差前沿的选择有说明。取用：用可解释图表示覆盖机制；选种子展示须披露规则。确定性昂贵多目标结果不能直接充当未知异方差优势的证据。

### 027. An Asymptotic Test of Optimality Conditions in Multiresponse Simulation Optimization（IJOC）

DOI：[10.1287/ijoc.1100.0438](https://doi.org/10.1287/ijoc.1100.0438)。

先列响应模型与统计技术，再给三阶段 KKT 检验，使用同方差、异方差与库存算例研究错误率。结论保留名义第一类错误率未完全达到的发现。取用：可行性检验与最优性检验应分开命名；不利结果集中解释，不让限制句打断每个机制段。

### 029. Search in the Dark: The Case with Recall and Gaussian Learning（OR）

DOI：[10.1287/opre.2023.0150](https://doi.org/10.1287/opre.2023.0150)。

由搜索与回忆的决策问题进入未知均值方差学习，再用结构性结果和小例子解释几种效应，逐步建立指数决策。取用：在复杂算法前给一段具体机制解释。其模型特定最优策略不是本项目 KG 式工作评分最优性的依据。

### 033. Multiobjective Linear Ensembles for Robust and Sparse Training of Few-Bit Neural Networks（IJOC）

DOI：[10.1287/ijoc.2023.0281](https://doi.org/10.1287/ijoc.2023.0281)。

相关工作按剪枝、训练与验证任务组织；随后定义低比特训练模型与多目标集成，实验按数据集、泛化、稀疏性等问题展开。取用：消融围绕要检验的作用组织，保留更复杂模型未必更好的现象。神经网络训练与随机仿真不是同一噪声模型。

### 050. Stochastic Kriging for Simulation Metamodeling（OR）

DOI：[10.1287/opre.1090.0754](https://doi.org/10.1287/opre.1090.0754)。

详见 §3.1。先区分内部噪声与曲面不确定性，再从已知参数预测走向参数估计和实验配置；数值例子检查预测精度及误差估计。取用：这是代理与异方差叙事的首要标的，不能仅借用若干公式而不解释各层随机性。

### 053. Faster Kriging: Facing High-Dimensional Simulators（OR）

DOI：[10.1287/opre.2019.1860](https://doi.org/10.1287/opre.2019.1860)。

从高维和样本规模造成的计算瓶颈进入方法与计算性质，再分别研究训练、预测和应用表现。取用：决策维数、特征字典维数、独立设计点数、复制总数分别报告；不能用“高维”一个词遮住它们的差别，也不能只给相对速度不解释精度。

### 063. A Model Reference Adaptive Search Method for Global Optimization（OR）

DOI：[10.1287/opre.1060.0367](https://doi.org/10.1287/opre.1060.0367)。

先给一般 MRAS 框架，再研究理想精确版本及其收敛，说明与交叉熵方法的关系，随后给 Monte Carlo 可实现版本与数值实验。取用：理想算法、可计算近似及其保证分层写；只对前者成立的定理不能自动写成生产算法的保证。

### 066. A Multilevel Simulation Optimization Approach for Quantile Functions（IJOC）

DOI：[10.1287/ijoc.2020.1049](https://doi.org/10.1287/ijoc.2020.1049)。

用尾部分位数成本引出多层学习，先介绍协同克里金，再定义分位数估计协方差、非交叉处理、搜索与分配，最后研究收敛和组合投资等例子。配套 EC 处理似然与近似推导。取用：先解释所估计的物理分位数，再讲统计模型；保留主体机制，推导移 EC，不能把响应尾部与均值不确定性混同。

### 080. Approximation Methods for Multiobjective Optimization Problems: A Survey（IJOC）

DOI：[10.1287/ijoc.2020.1028](https://doi.org/10.1287/ijoc.2020.1028)。

先区分近似质量与表示质量，再按通用方法及问题类别归纳。取用：有限点集对前沿的近似、有限八点表示及完整有效集识别是不同任务；HV 改善不等于完全恢复前沿。它是综述来源，不是现成仿真基线。

### 083. Biobjective Simulation Optimization on Integer Lattices Using the Epsilon-Constraint Method in a Retrospective Approximation Framework（IJOC）

DOI：[10.1287/ijoc.2019.0918](https://doi.org/10.1287/ijoc.2019.0918)。

先给挑战、贡献、术语和有效集图示，再由样本路径问题进入主算法与子算法，§8 讨论渐近行为，§9 数值比较，§10 总结。取用：在综述中明确其局部有效集目标与本项目有限预算可行前沿目标的关系；不是把它简化为一般确定性 ε-约束法。

### 087. Convex Optimization for Group Feature Selection in Networked Data（IJOC）

DOI：[10.1287/ijoc.2018.0868](https://doi.org/10.1287/ijoc.2018.0868)。

以网络分组特征的实际含义引出稀疏模型，再给凸近似与迭代方法，随后研究收敛、敏感性和预测表现。取用：先说特征组对应什么结构，再谈稀疏化；网络分类的分组条件不能替代本项目自适应仿真设计上的稀疏恢复条件。

### 090. Discrete Optimization via Simulation Using COMPASS（OR）

DOI：[10.1287/opre.1050.0237](https://doi.org/10.1287/opre.1050.0237)。

从局部与全局随机搜索定位进入整数有序问题、最有希望区域的构造与采样，再给收敛及实验。取用：局部目标和全局目标明示；几何区域机制用图解释。确定盒约束与随机响应的机会约束不是同一件事。

### 092. Domination Measure: A New Metric for Solving Multiobjective Optimization（IJOC）

DOI：[10.1287/ijoc.2019.0920](https://doi.org/10.1287/ijoc.2019.0920)。

从被支配程度的直观量进入数学定义及单目标转化，再讲理想/可实现搜索与比较实验。取用：新的质量量必须说明它度量什么；不能因为多了指标就声称增加证据。当前 HV/GD/IGD 已有明确分工，不因本篇另开实验。

### 097. Enumeration of the Nondominated Set of Multiobjective Discrete Optimization Problems（IJOC）

DOI：[10.1287/ijoc.2020.0953](https://doi.org/10.1287/ijoc.2020.0953)。

定义确定性多目标枚举目标，再讲搜索区、削减和计算加速，最后按实例族比较。取用：算法设计中的几何对象与返回目标应明确；完整枚举的定理和成本不适用于未知均值、有限预算的随机近似集合。

### 101. Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms（OR）

DOI：[10.1287/opre.2018.1778](https://doi.org/10.1287/opre.2018.1778)。

详见 §3.2。模型、采样准则、点层算法、多分辨率扩展及数值问题顺序清楚；终端质量、进度与空间分配分图呈现。取用：这是离散域学习与搜索叙事的首要标的，并提供裁图、重合曲线和重复数透明披露的直接范例。

### 109. Learning for Constrained Optimization: Identifying Optimal Active Constraint Sets（IJOC）

DOI：[10.1287/ijoc.2020.1037](https://doi.org/10.1287/ijoc.2020.1037)。

用重复求解参数化问题引出活跃集表示，再构造学习/发现方法和概率保证，最后在约束优化实例中验证。取用：表示学习必须服务于决策求解。学习已知确定约束的活跃集与学习未知随机物理可行性不是同一缺口。

### 110. Learning to Approximate Industrial Problems by Operations Research Classic Problems（OR）

DOI：[10.1287/opre.2020.2094](https://doi.org/10.1287/opre.2020.2094)。

先说明复杂工业问题与易解 OR 结构之间的联系，再讲结构化学习如何产生更有用的代理问题，以应用与实验检验最终决策。取用：特征学习的价值以优化结果证明，不止以预测误差证明；可借鉴“为何该表示改善决策”的段落逻辑，不移植问题专属保证。

### 118. Network Models for Multiobjective Discrete Optimization（IJOC）

DOI：[10.1287/ijoc.2021.1066](https://doi.org/10.1287/ijoc.2021.1066)。

依次定义离散多目标问题、网络表示、递归构造、保效变换及前沿枚举，再研究计算表现。取用：用一个结构图串起表示与算法，不把代码对象依次平铺。已知精确网络模型与本项目学习得到的统计代理应清楚区分。

### 119. Nonconvex Robust Optimization for Problems with Constraints（IJOC）

DOI：[10.1287/ijoc.1090.0319](https://doi.org/10.1287/ijoc.1090.0319)。

从既有无约束方法进入约束与实施误差模型，再构造鲁棒局部搜索、处理参数不确定性和应用。取用：约束数学形式先于算法保障；最坏情形邻域鲁棒性不等于物理概率可行性，不以标题 robust 为依据混用。

### 120. Online Mixed-Integer Optimization in Milliseconds（IJOC）

DOI：[10.1287/ijoc.2022.1181](https://doi.org/10.1287/ijoc.2022.1181)。

离线定义并学习解策略，在线使用策略与矩阵分解快速形成解，随后分析计算及三个应用。取用：离线准备、在线求解和训练成本分开，速度优势配合质量结果。稿件采用正式版准确题名与 2022 年元数据，不照搬本地旧稿的强措辞。

### 121. Online Risk Monitoring Using Offline Simulation（IJOC）

DOI：[10.1287/ijoc.2019.0892](https://doi.org/10.1287/ijoc.2019.0892)。

先把实时风险事件和可用信息定义清楚，再用离线仿真建立概率模型，讨论正则化、数据结构与样本增加，最后验证。取用：风险预测量先有物理事件含义，再有统计估计；它不是双目标优化方法，不宜强加为直接比较器。

### 123. Parallel Bayesian Global Optimization of Expensive Functions（OR）

DOI：[10.1287/opre.2019.1966](https://doi.org/10.1287/opre.2019.1966)。

问题与 GP/qEI 定义之后给可计算梯度、优化方法与理论，再分别检验内层计算和外层优化表现。取用：采集函数应给实际计算定义，内层数值误差与最终搜索质量分开。服务器同时运行独立实验不等于本文研究的批量并行采集。

### 126. PyMOSO: Software for Multiobjective Simulation Optimization with R-PERLE and R-MinRLE（IJOC）

DOI：[10.1287/ijoc.2019.0902](https://doi.org/10.1287/ijoc.2019.0902)。

分别面向实践者使用求解器与研究者实现/测试算法，先用图解释局部有效集，再展示 oracle 与随机流管理。取用：承认这是具体可运行算法软件及其局部收敛目标；软件教程式代码、调用输出属于它的贡献，不应模仿到本项目科技主文。

### 128. Rapid Discrete Optimization via Simulation with Gaussian Markov Random Fields（IJOC）

DOI：[10.1287/ijoc.2020.0971](https://doi.org/10.1287/ijoc.2020.0971)。

先简述 GP/GMRF 与原 GMIA，再由计算瓶颈引出快速/全局搜索分工，随后分析复杂度并做实证。结论明确留下复制配置与搜索进展问题。取用：用这一真实缺口强化本文动机；计算加速与评价效率两条成本口径分开。

### 130. Reducing Conservatism in Robust Optimization（IJOC）

DOI：[10.1287/ijoc.2019.0913](https://doi.org/10.1287/ijoc.2019.0913)。

从标准鲁棒模型进入违反量、期望违反量和违反概率等替代目标，分析左右端不确定性，再以 NETLIB 实例画出性能与鲁棒性权衡。取用：图表准确写明改善的是哪种风险/成本量；保守性不是单个词可覆盖的统一统计性质。

### 131. Reducing Simulation Input-Model Risk via Input Model Averaging（IJOC）

DOI：[10.1287/ijoc.2020.0994](https://doi.org/10.1287/ijoc.2020.0994)。

先用活动网络、排队、可靠性例子解释输入分布风险，再构造模型平均与交叉验证，最终研究输出保真度。取用：输入模型不确定性、响应内在方差与均值预测不确定性三者分开。本地 2017 年四作者稿不是正式五作者书目信息，亦不能用输入平均理论解释当前终端混合规则。

### 132. Relative Robust and Adaptive Optimization（IJOC）

DOI：[10.1287/ijoc.2018.0860](https://doi.org/10.1287/ijoc.2018.0860)。

由绝对最坏目标与相对 regret/competitive ratio 的区别进入重构和割平面方法，再在流、库存等例子比较。取用：先定义评价参照及量纲，再称相对优势。其绝对/相对鲁棒目标不是 HV 归一化或统计风险控制的同义词。

### 134. Robust Maximum Likelihood Estimation（IJOC）

DOI：[10.1287/ijoc.2018.0834](https://doi.org/10.1287/ijoc.2018.0834)。

先对比已有稳健估计范式，区分对抗与分布型输入误差，再构造局部/全局估计方法，以受控模拟和临床数据验证。取用：研究假设不同的“robust”方法要分开介绍；本项目对数正态轻先验不自动具有该文的鲁棒估计保证。

### 136. Robust Optimization for Unconstrained Simulation-Based Problems（OR）

DOI：[10.1287/opre.1090.0715](https://doi.org/10.1287/opre.1090.0715)。

先定义实施误差的最坏情形目标，配几何图解释鲁棒下降方向与局部极小，再给可实现搜索及电磁设计案例。取用：先图解机制再给公式，效果明确对应最坏局部成本。不能将该文作为 Tan VEPM 或机会约束概率模型的来源。

### 140. Simulation Allocation for Determining the Best Design in the Presence of Correlated Sampling（IJOC）

DOI：[10.1287/ijoc.1050.0141](https://doi.org/10.1287/ijoc.1050.0141)。

先定义预算和正确选择概率，两设计给精确解，多设计给近似问题与算法，最后检验收益。取用：精确结果、近似准则、动态实施分别陈述；相关采样与异方差对复制配置的影响不同，若本项目使用独立流，不把 CRN 的优势归给自己的模块。

### 145. Statistical Tests for Cross-Validation of Kriging Models（IJOC）

DOI：[10.1287/ijoc.2021.1072](https://doi.org/10.1287/ijoc.2021.1072)。

先定义 Kriging 交叉验证问题与同时误差控制，给基础和 bootstrap 两种检验，再用 Monte Carlo 研究错误率和实例。取用：预测—观测图要配误差定义与区间；有限样本数值通过不等于统计覆盖已被普遍证明。该文主要针对确定性仿真元模型，引用时保留范围。

### 148. Stochastic Localization Methods for Convex Discrete Optimization via Simulation（OR）

DOI：[10.1287/opre.2022.0030](https://doi.org/10.1287/opre.2022.0030)。

先定义精度、成功概率与仿真成本，按一维到多维建立 localization 算法和复杂度界，再以数值问题检验。取用：巨大离散域的优势来自明确凸性结构；应在综述说明它解决结构化问题，不能概括成所有高维仿真优化已有通用保证。

### 150. Surrogate Optimization of Computationally Expensive Black-Box Problems with Hidden Constraints（IJOC）

DOI：[10.1287/ijoc.2018.0864](https://doi.org/10.1287/ijoc.2018.0864)。

将“评价能否返回数值”作为可评价性问题，先介绍 RBF 与可评价性模型，再给全局/局部搜索及基准和燃烧仿真。取用：失败评价比例和目标质量同时呈现。隐藏约束是仿真代码不可评价，与有数值响应但不满足物理概率约束不同。

### 151. Surrogate-Based Promising Area Search for Lipschitz Continuous Simulation Optimization（IJOC）

DOI：[10.1287/ijoc.2017.0801](https://doi.org/10.1287/ijoc.2017.0801)。

先用示意图解释缩球估计、响应曲面和有希望区域的结合，再给算法、局部收敛、10 个加噪函数与库存例子。取用：机制图减少抽象公式负担；其连续 Lipschitz、局部收敛对象应准确说明，不能笼统归入所有整数格方法。

### 154. The Value of Randomized Solutions in Mixed-Integer Distributionally Robust Optimization Problems（IJOC）

DOI：[10.1287/ijoc.2020.1042](https://doi.org/10.1287/ijoc.2020.1042)。

相关工作后先给两节点设施选址例子，说明随机化决策为何有价值，再研究性质、精确列生成算法及数值结果。取用：一个简明机制例子可替代长串修饰词。随机化最终决策不同于优化算法的随机采样，也不同于本项目多点返回集合。

### 160. Virtual Statistics in Simulation via k Nearest Neighbors（IJOC）

DOI：[10.1287/ijoc.2018.0839](https://doi.org/10.1287/ijoc.2018.0839)。

先区分虚拟性能与常规稳态统计，定义条件估计问题，再研究最近邻一致性、误差估计、选择 k 与排队实验。取用：保留已有轨迹可支持新的统计问题，但前提是信息真实存在。它研究条件虚拟性能，不是跨设计异方差学习的直接近邻，不建议为扩充引用而硬加。

## 5. OR-v10 引言与综述的可直接应用重组

### 5.1 引言建议为五段连续论证

**第一段：运营问题与目标。** 保留排班、资源配置等具体决策背景，说明设计离散、仿真昂贵、目标均值未知、单次响应必须满足物理概率要求。段末落在“有限评价预算下返回可行且覆盖良好的权衡集合”，不以巨大域规模本身作为故事终点。

**第二段：两类信息与一项配置难题。** 解释新点减少未探索区域的不确定性，复制提供当地均值、方差和尾部信息；异方差使不同设计的一次评价价值不同。已有 v10 关于 intrinsic variability 与 epistemic uncertainty 的区分有价值，应保留。删除“新模型包含哪些优化器、哪几个保护常数”的先行堆叠。

**第三段：已有能力与尚未统一的缺口。** 用 SK/hetGP 说明异方差学习，用 GMRF/rGMIA 说明大域统计搜索，用 R-PERLE/MOBO 说明多目标解集近似。引用 rGMIA 对复制配置的具体讨论，提出本文问题：利用可解释结构共享有限复制信息，能否同时支持搜索和物理风险下的终端推荐。不要把 convex localization 归为 spatial metamodel，也不要把异方差已被处理这一事实写没。

**第四段：本文方案的因果机制。** 一段讲清 pure-error anchors 为什么帮助隔离均值失配，通道分别选择均值子空间为什么减少无关距离，更新的异方差怎样进入新点/复制和终端确认。只保留这条因果链；ARD、L-BFGS-B、权重上限、特定阈值、具体重筛间隔移方法/EC。

**第五段：三项贡献与主要证据。** 用三项可检验贡献收束：结构化均值—方差共享；有限预算下的联合搜索与确认；在明确问题类和预算上的比较证据。若单列理论贡献，应说明它是条件恒等式、固定样本参考及误差分解，不把“9 个 Lean 定理/55 个测试”写成科学贡献。性能表述按问题组给最强被数据支持的结论，同时在结果讨论集中交代明确反例。结束后用短路线段引导模型、算法、实验、EC。

当前 `main_sec1_to_4.tex:13,20–23` 每段包含过多内部模块；`Following the two-level ...` 出现于贡献和建模导语，属于“说明自己采用何种写作模板”，可以删掉并实际实施该顺序。移除段内粗体小标题不会削弱逻辑：每段首句本身承担主题句。

### 5.2 文献综述建议保留三条主线，分别给继承与差异

1. **大域仿真搜索与多目标集合。** COMPASS、MO-COMPASS、R-PERLE 说明整数格邻域/局部有效搜索；Salemi/rGMIA 说明模型推断；有限候选 R&S/MOCBA/MO-SCORE 另起一句。SPAS 是连续 Lipschitz 问题，凸 localization 有更强结构条件，不能与上述算法用同一个“整数格局部收敛”描述。PyMOSO 为软件实现与评测来源，不赋予它一套未定义的新理论。
2. **异方差代理与评价配置。** SK、hetGP、IMSPE 新点—复制策略、kriging 加 OCBA 形成一条主线。本文差异放在有限纯误差信息下的结构化共享及其决策用途；“所有潜变量方差 GP 在 20–50 维都失败”不是文献已经建立的定理，应改为本项目所检验的有限样本困难。
3. **物理机会约束与终端集合质量。** 先定义个体随机响应违反概率与确定/均值约束下的后验可行概率之别，再介绍本文可计算做法。DKW 与 conformal 条件比较在理论范围说明处集中一次即可，不宜在综述末尾形成未经需要的防御旁支。最后准确交代 Tan 先导模型与本项目比较器的谱系。

当前 71 条参考文献已有相当完整的近邻覆盖。**本地 41 篇不应全部塞入正文。** 特别是隐藏约束、输入分布平均、DRO 随机化、分类特征选择和离线活跃集学习，在本项目没有实际借用时无需新增。优先是把已有近邻的目标、假设与贡献写准，而非增加参考文献数量。

如果强调“三阶段”结构的创新，应补查并适度引用 Xu–Nelson–Hong 的 *Industrial Strength COMPASS*（ACM TOMACS，本地编号 105），以承认全局搜索、局部搜索与清理/选择的分阶段结构已有历史。它不是 OR/IJOC，未计入 41 篇，也不意味着本轮要新增一个昂贵基线。应主张具体信息共享与配置机制的贡献，避免把阶段数当作新发明。

## 6. Tan 原稿的实际继承、术语与来源问题

原始 Word：`Paper submission/A probabilistically constrained bi-objective simulation-based stochastic optimization.docx`。已提取可见段落文本至 `literature/tan_original_paragraphs.txt`。第 4 段摘要和第 27 段贡献明确把 feature-space 方差共享 VEPM 作为该先导工作的组成；第 31 段给出引言、相关文献、具体交通问题、GPR-KG 算法、数值实验和结论的路线。第 508 段结论再次说明此机制。

现有 `baselines/sota_baselines.py:11,467–471` 仍明确称 `TanGPRKGScalableBaseline` 为修正 Tan GPR-KG + VEPM 的直接谱系。OR-v8 的 `ec_appendix_c_specs.tex:57,64` 准确区分了已发表 linear-belief KG、Tan 未发表 VEPM 前稿和无约束 robust formulation，引用 `Anonymous2023Working`。OR-v10 的对应表格与段落（71、78 行）改引 Negoescu/Zheng 而未再给直接前稿来源；`verify_or_v10_manuscript.py:33` 还把该未发表来源键列为禁用文本。未发表不等于不存在，也不构成删除真实来源的理由。

同时，OR-v10 主文第 55 行把 VEPM 展开为 `variance-estimation partition modeling`，EC 第 78 行使用 `variance estimation parametric model`。这不是两种同义专业术语可任意切换，而是同一算法简称的来源和全称应一致。

**具体修订建议。** 恢复一条准确标注为 unpublished working manuscript、满足期刊匿名要求的真实前稿来源；统一使用与原稿一致的 VEPM 全称，并说明 feature-partition 是其实现机制。清楚区分四层：已发表线性信念 KG 基础、既有 robust biobjective 工作、Tan 概率约束前稿、当前可扩展 hash-partition 及错误修正实现。若称“six literature-based comparator implementations”，解释其中有直接前稿的适配实现，而不要写成六个完全原样的已发表算法。验证脚本不应因它是未发表来源而机械拒绝；应检查实际书目和文内来源是否对应。

Tan 的结构可继承“运营问题—研究挑战—相关方法—解决机制—数值与应用”主干，但不能照搬旧稿以特定交通系统先于通用算法的章节顺序：当前主文定位是通用方法与两个运营例子，通用模型应先讲。引用 Tan 不意味着继承其所有旧理论措辞、旧交通数据或旧数值结果。

## 7. 公式、段落、图表与专业语言的应用要求

### 7.1 方法与实验分开，但不切断定义

算法/理论章节不穿插具体算例的胜负、调参历史或服务器记录；数值章节不重新定义另一个算法。需要影响行为的参数和决策规则仍必须在方法或 EC 规格中给出。所谓“绝对分开”不宜理解成把所有实现内容赶进实验：候选集合、复制评分、终端混合均值、阈值和重拟合顺序本来就是算法定义的一部分。合理顺序是模型定义、机制、理论性质、可计算规则、实验验证。

每个主要节开头给一段约 3–5 句的梗概，说明本节要回答什么、各小节如何承接。每段用主题句推进，避免段内黑体标题串联成执行手册。主文展示核心恒等式和决策式，EC 放完整算法、证明、统一参数与全量表，交叉引用到具体命题/算法/表，不让读者反复跳转寻找定义。

公式尽量一个逻辑等式或决策式一行，但不把一个紧密的等式链拆得失去推导关系。第一次出现时，先定义随机对象和每个上下标，再说明公式输入、输出、数学或物理意义及后续用途。重复出现同一定义时引用原式，不为删除“重复公式”而删去证明必需的中间步骤。

例如，在复制更新式后说明：已有点再增加一次独立响应，改变该点样本均值的噪声对角项，进而改变跨设计预测；只有在当前支撑、核参数及空间方差模型固定的条件下，秩一表达才与直接重新求解相同。随后再介绍实际何时重新估计这些量。这比仅写“exact conditional”更利于理解，也比每段追加一次免责说明更精确。

### 7.2 图表内容必须能独立解释

- **目标前沿图：** 真均值用 μ，样本均值用带横线观测记号，后验均值用带帽/预测记号；理论前沿、被访问集和最终返回集分开点型。工程例子没有解析真值时不标为 exact Pareto front。
- **HV/GD/IGD 进度：** 横轴写实际仿真响应次数；说明当前快照还是独立终端运行、20 个种子的聚合、误差带含义、参考前沿来源与目标尺度归一化。GD 看返回点到参考集，IGD 看参考集到返回点，HV 同时反映覆盖与逼近，不能说 HV 仅度量广度。
- **空集与不可计算：** 不得悄悄删除使均值变好的空集运行；图注给处理规则及相应数目。若指标定义使空集为无穷，展示可计算质量与空集率时要分开，不把条件均值称为全体均值。
- **多算法拥挤：** 用小多图、固定颜色和线型、统一图例，保持所有方法信息可恢复；若重合曲线或离群值被省略/裁切，仿照 Salemi 明写对象及数量。无需用动画、额外指标或新实验解决版式问题。
- **表格：** 单位、方向、均值/标准差/标准误含义写入表注；按同一任务和预算对比。显著性符号说明配对单位、校正对象与阈值；不将不同问题量纲混成一个漂亮平均值。
- **机制图：** 只画与问题有关的信息流：观测→均值/方差学习→新点或复制→终端推荐。删除任务 ID、文件路径、重试、合并和验证脚本等复现内部对象。

### 7.3 建议用词替换及保留范围

| 当前倾向或风险表达 | 建议科技论文表达/处理 |
|---|---|
| exact benefit / isolates exact benefit | estimates the contribution under the specified ablation，或直接给比较差值及范围 |
| sharp phase transition（仅有有限网格曲线时） | marked change across the tested regimes；只有定义和证据支持临界现象才用 phase transition |
| certified finalist / certificate（只是工作阈值通过时） | candidate satisfying the stated confirmation rule；有概率保证才给相应 guarantee 及条件 |
| safeguard / gate（作为内部模块绰号时） | variance lower bound / shrinkage criterion / confirmation rule，按真实数学作用选择 |
| zero leakage（结论标签） | diagnostics evaluated after fixing the recommendation；说明数据流即可 |
| exact post-pooling conservation | weighted within-design sum-of-squares calibration；给代数等式，不延伸成全局校准保证 |
| 9 Lean theorems / 55 tests（摘要贡献） | 移至可复现性说明；正文写实际数学性质与它解释的决策机制 |
| pipeline / shard / receipt / fingerprint / version gate | 留复现档案，主文与 EC 不出现 |
| does not prove / is not intended / not a guarantee（重复） | 把条件写入首次定义或定理，限制统一放一处；真实反例在结果讨论保留 |

这些替换不要求弱化结果。正确方式是用具体条件、机制与数值结果让贡献更清楚，而不是把积极结论删成一串保守声明。

## 8. 有界执行建议与停止点

本报告带来的必要动作是三类：修正 Tan/VEPM 来源与简称；修正综述中连续、整数格、凸结构、软件和元模型的分类混用；用两篇 OR 主标的重排引言/方法/结果衔接，并按真实量与真实样本集合校正图注。它们均可在已有数据上完成。

现有 71 条引用不需要因为本目录有 41 篇而膨胀。没有依据仅为写作对标增加 N=1000、追加方法或重新生成仿真响应。本轮停止条件是：直接谱系可追溯、相关方法被准确定位、模型与算法定义贯通、现有图表传达真实指标及不确定性、主线阅读无需理解内部工程过程。文献中的某篇有更复杂实验，不意味着本项目也必须复制。

本报告不把所引用论文的每项定理重新验算，也不宣称文献集合穷尽全球所有最近邻。上述限制集中说明，不影响本次已确认的结构、来源和用词修订结论。两篇 OR 正式全文、41 篇本地目录阅读记录与原始 Word 段落提供了实际依据；未用浏览搜索摘要替代核心标的全文阅读。
