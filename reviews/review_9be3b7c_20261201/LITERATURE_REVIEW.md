# OR-v11 文献定位、学术叙事与投稿信专项审阅

审阅基线：`9be3b7c`，对照 `b72d1f1`；日期：2026-12-01。

## 1. 判断

OR-v11 的引言和综述已经形成合理的核心叙事：有限仿真预算下，跨设计学习怎样同时改善新点发现、重复评价和物理机会约束下的终端帕累托近似。它正确承认 stochastic kriging、hetGP、GMRF、受约束 MOBO、双目标仿真优化及 Tan 直接前身的已有能力；其主要方法贡献落在这些统计与配置机制的具体连接，而不是把成熟工具重新包装为全新发明。这种定位适合 *Operations Research* 的仿真方向，应保留。

本轮发现的实质文献问题在**新增投稿信**，不是已披露的数值结果：投稿信把物理概率约束写成与 Tan 前稿的差异，并声称实验基准及比较器完全无重合；原始 Word 明确否定这种绝对表述。需据实说明共同问题谱系和新的方法/证据。正文已恢复直接前身引用，方向正确。除此之外，正文有数句重复解释“什么不是贡献、什么没有被证明”的防御性语言，可以在保留必要数学条件的同时简化。

未发现本轮引文修改构成伪造文献或删除不利证据的依据。不能由投稿信的夸大用语推断作者作弊意图；也不能用题录核验或文字审阅代替实验真实性审计。此专项不建议新实验，不建议新增比较器，也不建议重跑已经完成的算法检查。

## 2. 阅读资产与覆盖范围

本轮核对的文献目录为 `E:/从Dell移动到X1/OR-JOC文献`，当前仍有 **167 个 PDF**。先前已纳入提交的系统阅读记录识别 **41 篇不同的 OR/IJOC 主论文（11 OR、30 IJOC）**，并区分重复副本和电子补充材料。本轮沿用这一稳定分类与逐篇结构阅读成果，下面完整保留逐篇索引和取用判断；不把沿用结果冒称为重新阅读了 41 篇全部证明。

先前完整记录见 `reviews/review_b72d1f1_20261130/Review_b72d1f1_20261130.md` 附录 C；其逐引文支持性记录见 `CITATION_SUPPORT_REVIEW.md`，题录记录见 `REFERENCE_AUDIT.md`。旧未跟踪文本提取缓存部分已不可用，本轮重新从原 PDF 提取两篇 OR 核心标的；原文献没有修改。当前再读重点是两篇标的的引言、章节结构、实验目的与图注，以及 Tan 原 Word 中的问题式、方法说明、测试问题和轨迹定义。两篇 PDF 含下载封面分别为13和18页，不能把这些物理页数直接当作正式正文页数。

本轮阅读文件：

- `Stochastic Kriging for Simulation Metamodeling.pdf`；正式正文 pp.371–382。
- `Gaussian Markov Random Fields for Discrete Optimization via Simulation Framework and Algorithms (离散-Important).pdf`；本地为 Articles in Advance 1–17页，对应正式67(1):250–266。
- `Paper submission/A probabilistically constrained bi-objective simulation-based stochastic optimization.docx`；本轮重新提取818个段落。
- OR-v11 的 `main_sec1_to_4.tex`、主文/EC题录、文献定位表、投稿信与先前支持性核查记录。

对 Google Scholar 域名的两篇题名检索本轮没有返回可用结果，因此未声称访问了其完整语料库。书目信息和标的判断来自本地正式全文、作者全文与 INFORMS 出版记录。以 Google Scholar 找到条目和阅读原文是不同工作，不能混写。

## 3. 两篇 OR 主标的及实际应用

### 3.1 Ankenman、Nelson、Staum (2010)

**Stochastic Kriging for Simulation Metamodeling. Operations Research 58(2):371–382.** [出版记录](https://pubsonline.informs.org/doi/10.1287/opre.1090.0754)；[作者提供全文](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf)。在线发表2009年，正式卷期2010年；现稿采用2010年正确。

文章先从昂贵仿真支持运营决策的实际目的出发，再区分模拟自身的随机变异与未知响应曲面造成的认知不确定性。问题—统计表示—参数已知时的预测—参数未知时的估计与评价配置—数值证据按依赖顺序推进。它不把拟合器选择或求解器配置列为核心贡献。读者首先明白“哪些不确定性必须分开”，然后才看到克里金公式。

对本稿最应借鉴的不是具体句式，而是解释顺序：先定义真实响应、均值、内在方差；再给条件代理预测；最后说拟合误差、结构选择和复制怎样影响预测。每个公式之后解释其在决策链中的作用。OR-v11 §§3–4已经采用这种层次，合理；需要继续避免把响应方差、均值预测方差和对数方差估计不确定性写成同一个“variance”。

图表的重点是把真值、预测、观测与误差估计区分开；图注不是重复轴名，而是说明线、点和统计汇总分别代表什么。对应本稿应保留 `sample mean` 与真实均值的区别，统一 HV/GD/IGD 单位及参考前沿。其比较估计误差与实际误差的图示启发是“诊断解释机制”，不是要求本项目再增加一个实验分支。

### 3.2 Salemi、Song、Nelson、Staum (2019)

**Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms. Operations Research 67(1):250–266.** [出版记录](https://pubsonline.informs.org/doi/abs/10.1287/opre.2018.1778)；[机构全文](https://eprints.lancs.ac.uk/141688/1/GMRF4DOvS_final.pdf)。

引言先区别可枚举备选的 R&S 与无法穷尽的大域搜索，再明确空间学习要解决什么决策困难。正文从 GMRF 的邻域/精度矩阵进入统计推断与采样准则，继而给单分辨率算法，再由计算瓶颈引出多分辨率算法。理论属于明确的算法与条件；实证集中回答固定预算表现、停止行为和空间配置三个问题。

本稿适合借鉴这种“每个模块由前一问题引出”的组织。方法章节先解释共享什么信息，再解释下一次仿真在哪里做，最后解释返回哪些解；实验章节则分别评价可行前沿质量、重复配置作用及工程取舍。OR-v11 已把方法/理论集中在前半、实验设置/结果集中在后半，整体正确。数学意义与经验结果应相互解释，不必为了“绝对分开”而切断它们的联系。

该文图注明确交代裁出显示范围的离群值和因重合而省略的曲线。这支持现稿将 `t=760` 的14–18个可用重复以及 `t=110` 有限 GD/IGD 样本数写清楚。样本数说明是解释统计图必需的信息，不能作为“防御语句”删除。反之，任务编号、退出码、运行回执和版本编号不属于图注。

### 3.3 应保留的近邻组合

两篇 OR 标的提供代理统计与大域搜索骨架；**Cooper、Hunter、Nagaraj (2020)** 的整数格双目标 retrospective approximation 是问题层最近的 IJOC 邻居，当前单独说明其局部有效集目标是正确的；**Semelhago等 (2021)** 对复制次数与后续搜索进展的讨论提供实际研究动机；**Eckman、Henderson、Shashaani (2023)** 为同一运行轨迹、终端质量与预算口径提供评测参照。当前71项引用不需要因文献库中还有其它 OR/IJOC 论文而继续扩充。准确的定位优于堆积引用。

## 4. 实质修正：Tan 谱系与新增投稿信

### 4.1 原稿已经定义物理概率约束

Tan 原 Word 引言式(1)为两个响应期望的最小化，并约束随机响应超过物理阈值的概率；紧接公式的段落解释超限概率至多为预设容许值。摘要也已提出通过方差估计学习约束分位数。因而投稿信中将当前工作的 `physical individual-replication chance constraint` 与前身的 `mean-variance approximations` 对立，混淆了**前身的问题定义**与**其求解近似**。

正确写法：共同问题是概率约束下的双目标随机仿真优化；当前推进在纯误差锚定的跨设计方差学习、响应分开的均值代理、探索/复制/确认配置及更广实验验证。前身采用分区方差与线性信念，是模型/算法差异；不能改写成前身没有物理概率约束。

### 4.2 “完全没有实验或比较器重合”过强

原稿§5.1已经使用 RZDT1、RZDT2、RZDT5，并记录 IGD 随评价次数的变化。当前使用高维、异方差和结构控制等扩展，应明确“继承并扩展该问题谱系”，而不是称十个合成测试与前稿完全无关。当前 POSLS-KG (VEPM) 比较器又明确来自该前身，与“六个比较器均不重合”的绝对表述不相容。方法更换、算例扩展和更严格证据已经足以展示实质进步，无需这种无重合宣言。

### 4.3 作者事实不能由自动审阅代签

投稿信的 `All authors have approved`、`not under consideration elsewhere` 和公开代码时点不是本地文件能够证明的事实。它们应作为作者待填声明，不由代码测试、题录审阅或本报告代为确认。编辑可见作者身份，投稿信不需要以匿名作者代替真实通讯作者。按本轮核对的 [OR官方投稿指南](https://pubsonline.informs.org/page/opre/submission-guidelines)，还应有财务利益/相关利益关系声明。具体替换稿已交付 `EDITORIAL_REPLACEMENTS.md`，不会向外发送或提交。

## 5. 引言、综述与表达的差分审阅

引言的研究意义、预算瓶颈、两类不确定性、已有能力、方法机制和三项贡献已清晰。实验优势没有被写成所有问题/所有方法的统一胜出；常方差、置换结构和微电网取舍保留，科学合理。建议仅作局部精简，不再整篇拆掉重写。

可删除或合并的句子有五处，已提供英文逐字替换：

1. 贡献段最后一句解释“这样划分使哪些是精确的、哪些是经验的更清楚”，与前句重复。保留具体证据层次即可。
2. PyMOSO/SimOpt 后再次说明软件本身不拥有算法收敛性，前句已经准确归属，可删。
3. `neither anisotropic kernels nor replication identities alone are new` 改为正面解释这些部件怎样共同支持同一评价预算。
4. 综述中关于 Massart 结果不自动适用于自适应残差的限制移至真正使用该结果处集中表达；如果方法节没有相应限定则不可删。
5. Tan 前身段增加共同概率约束双目标问题的准确说明，与投稿信一致。

正文中的 `fixed-sample`、`working precision`、`conditional` 等词并不是都该删除；它们限定数学对象。该删的是在相邻段重复解释“我们没证明完整算法”的句子。`terminal confirmation`、`replication allocation`、`pure error` 和 `out-of-sample validation` 是专业术语，也不能因类似内部阶段名而机械禁用。版本、分片、回执、任务、哈希、校验器通过等执行语言应留在复现档案。

章节开头已有研究对象/内容导引。建议保证每节导引先写该节回答的科学问题，再说明组成，不以“本节有三个小节”代替内容。段落中的黑体短标题无需用于常规论证；主贡献可以有正式小节标题，具体解释用连续段落。

## 6. 参考文献与引用支持

本轮静态读取现稿得到 **71条主文题录，其中59条列有DOI链接**；另外12条为匿名未发表稿、会议论文/正式论文集和书籍等。现稿正文已恢复 Tan 匿名前身，正确保留 Gelbart 二项成功概率建模先例，并把 stochastic localization、R&S 和空间元模型分开，均是合理纠偏。

沿用已提交的71项题录与126处引用挂接审阅，未重复批量查询所有已核实条目。两篇 OR 标的本轮又核对了原出版页。没有发现本轮新引入的正文错引证据。需要改的精确口径是：**“12条没有列DOI”不能自动升格为“12条正式不存在DOI”**。报告可写“其余12条保留核实的正式题录或未发表来源说明，不编造DOI”。这不是增加文献搜索范围的理由。

有三层范围应一直明确：题录正确不等于引用支持正确；读到原文相关论述不等于重新证明整个结果；使用标准技术不等于当前自适应算法继承其所有定理。现稿已经在大多数地方把这三层分清，无需反复增加免责声明。

## 7. 图表与论文模块的专业判断

优先采用两篇 OR 标的的清晰统计表达：轴名指明对象和单位，真值/预测/观测区分，线条代表的统计汇总明确，样本数或删失范围在图注中就近说明。图3的轨迹不是“所有比较器均拥有完整同运行前缀”的证据；按实际保存范围进行比较即可。图4–5的样本均值不能再标成真实均值。

图注回答“画的是什么、如何汇总、读者应怎样解释”，结果段回答“为什么重要”。不能在图注堆入运行编号、阶段验收或版本历史。表格精度应一致，单位和母体清楚；细粒度比较与成本明细放EC，主文留下能直接支撑三项研究问题的比较。将主表放参考文献后是本轮官方指南明确要求，不是单纯模仿某篇已经排版的期刊论文。

方法/理论与实验已经按章节分开；不建议追求脱离证据的“绝对隔离”。方法中的小型解析机制解释可保留，具体算例胜负放实验，实验解释可反指对应机制公式。主文应能读懂核心算法，EC承担伪代码细节、推导与完整表，不应让读者必须在多个版本报告间往返。

## 8. 有界实施与停止条件

先修正投稿信三类事实陈述及Tan谱系；再应用五处不改变含义的主文改写；最后只对这些被改段落检查引文和交叉引用是否仍有正确对象。原始实验、算法代码和评价标准均不变。图表数值、数学证明及现行投稿页数/版式由相应专项合并审查，不在此重新复制整个检查过程。

完成条件是：共同问题谱系准确，新方法差异具体；作者声明未被代填；必要条件就地说明一次；图表定义与展示母体清楚；正文不出现版本/执行记录。达到这些条件就进入投稿材料整理，不追加N=1000、不增加新比较器、不为了凑齐文献库而堆引文。

## 9. 逐篇文献结构索引

以下41篇按先前已提交的全文结构阅读记录逐篇列出。分类、题名和取用判断属于继承的稳定阅读资产；本轮不是新生成41份证明正确性报告。两篇主标的和Tan前身本轮有重新取原文的针对性复核。每一条说明何种结构/表达可以用于本稿，以及适用边界；不建议机械搬用文章原句。


| 编号与期刊 | 论文 | 结构、叙事与可取用判断 |
|---|---|---|
| 004 · IJOC | SimOpt: A Testbed for Simulation-Optimization Experiments<br>[10.1287/ijoc.2023.1273](https://doi.org/10.1287/ijoc.2023.1273) | 从问题与求解器规范进入性能度量，再讲使用场景、软件设计及随机数流。均值进度、终端分布、曲线面积和达标表现分别回答不同问题。取用：主文解释评测对象与独立重复，复现档案记录软件接口；它是软件论文，命令行和界面图不宜搬进本项目算法主文。 |
| 005 · IJOC | Diagnostic Tools for Evaluating and Comparing Simulation-Optimization Algorithms<br>[10.1287/ijoc.2022.1261](https://doi.org/10.1287/ijoc.2022.1261) | 以实验设计为基础，依次建立进度曲线、汇总表现、达标概况和不确定性估计，再讨论预算相关求解器。取用：每条曲线明确推荐集、真实评价次数、聚合方法与失败/空集处理；禁止把不同总预算独立运行拼为同一运行的迭代轨迹。 |
| 006 · IJOC | Finite Difference Gradient Approximation: To Randomize or Not?<br>[10.1287/ijoc.2022.1218](https://doi.org/10.1287/ijoc.2022.1218) | 这是短篇 Challenge 文章，以问题条件、有限差分、随机方向、比较讨论推进，重点是条件下的权衡，不提供单一普适赢家。取用：评价成本按真实调用计数，结论说明比较条件；不能把这种短评结构当成完整算法论文模板。 |
| 007 · IJOC | Gradient-Based Simulation Optimization Algorithms via Multi-Resolution System Approximations<br>[10.1287/ijoc.2023.1279](https://doi.org/10.1287/ijoc.2023.1279) | 从系统近似与梯度估计定义进入误差及收敛，再扩展多分辨率方法，最后比较仿真效率。取用：数学假设分别属于原系统和近似系统，不能跨层混用；多分辨率资源的概念不等于调度器并行分片。 |
| 008 · OR | Distributionally Constrained Black-Box Stochastic Gradient Estimation and Optimization<br>[10.1287/opre.2021.0307](https://doi.org/10.1287/opre.2021.0307) | 围绕概率单纯形中的黑箱决策定义估计器，以矩条件、偏差/方差、构造方法和随机逼近实验逐层推进。取用：先精确界定约束对象，再列方法。题名的 distributionally constrained 不是本项目的物理机会约束，不宜作为直接处理同一问题的证据。 |
| 010 · IJOC | Reference Vector Assisted Candidate Search with Aggregated Surrogate for Computationally Expensive Many Objective Optimization Problems<br>[10.1287/ijoc.2022.1260](https://doi.org/10.1287/ijoc.2022.1260) | 从多目标覆盖难点进入参考向量与候选生成机制，再给整体算法、性质、合成和应用实验。图中对最好/最差前沿的选择有说明。取用：用可解释图表示覆盖机制；选种子展示须披露规则。确定性昂贵多目标结果不能直接充当未知异方差优势的证据。 |
| 027 · IJOC | An Asymptotic Test of Optimality Conditions in Multiresponse Simulation Optimization<br>[10.1287/ijoc.1100.0438](https://doi.org/10.1287/ijoc.1100.0438) | 先列响应模型与统计技术，再给三阶段 KKT 检验，使用同方差、异方差与库存算例研究错误率。结论保留名义第一类错误率未完全达到的发现。取用：可行性检验与最优性检验应分开命名；不利结果集中解释，不让限制句打断每个机制段。 |
| 029 · OR | Search in the Dark: The Case with Recall and Gaussian Learning<br>[10.1287/opre.2023.0150](https://doi.org/10.1287/opre.2023.0150) | 由搜索与回忆的决策问题进入未知均值方差学习，再用结构性结果和小例子解释几种效应，逐步建立指数决策。取用：在复杂算法前给一段具体机制解释。其模型特定最优策略不是本项目 KG 式工作评分最优性的依据。 |
| 033 · IJOC | Multiobjective Linear Ensembles for Robust and Sparse Training of Few-Bit Neural Networks<br>[10.1287/ijoc.2023.0281](https://doi.org/10.1287/ijoc.2023.0281) | 相关工作按剪枝、训练与验证任务组织；随后定义低比特训练模型与多目标集成，实验按数据集、泛化、稀疏性等问题展开。取用：消融围绕要检验的作用组织，保留更复杂模型未必更好的现象。神经网络训练与随机仿真不是同一噪声模型。 |
| 050 · OR | Stochastic Kriging for Simulation Metamodeling<br>[10.1287/opre.1090.0754](https://doi.org/10.1287/opre.1090.0754) | 先区分内部噪声与曲面不确定性，再从已知参数预测走向参数估计和实验配置；数值例子检查预测精度及误差估计。取用：这是代理与异方差叙事的首要标的，不能仅借用若干公式而不解释各层随机性。 |
| 053 · OR | Faster Kriging: Facing High-Dimensional Simulators<br>[10.1287/opre.2019.1860](https://doi.org/10.1287/opre.2019.1860) | 从高维和样本规模造成的计算瓶颈进入方法与计算性质，再分别研究训练、预测和应用表现。取用：决策维数、特征字典维数、独立设计点数、复制总数分别报告；不能用“高维”一个词遮住它们的差别，也不能只给相对速度不解释精度。 |
| 063 · OR | A Model Reference Adaptive Search Method for Global Optimization<br>[10.1287/opre.1060.0367](https://doi.org/10.1287/opre.1060.0367) | 先给一般 MRAS 框架，再研究理想精确版本及其收敛，说明与交叉熵方法的关系，随后给 Monte Carlo 可实现版本与数值实验。取用：理想算法、可计算近似及其保证分层写；只对前者成立的定理不能自动写成生产算法的保证。 |
| 066 · IJOC | A Multilevel Simulation Optimization Approach for Quantile Functions<br>[10.1287/ijoc.2020.1049](https://doi.org/10.1287/ijoc.2020.1049) | 用尾部分位数成本引出多层学习，先介绍协同克里金，再定义分位数估计协方差、非交叉处理、搜索与分配，最后研究收敛和组合投资等例子。配套 EC 处理似然与近似推导。取用：先解释所估计的物理分位数，再讲统计模型；保留主体机制，推导移 EC，不能把响应尾部与均值不确定性混同。 |
| 080 · IJOC | Approximation Methods for Multiobjective Optimization Problems: A Survey<br>[10.1287/ijoc.2020.1028](https://doi.org/10.1287/ijoc.2020.1028) | 先区分近似质量与表示质量，再按通用方法及问题类别归纳。取用：有限点集对前沿的近似、有限八点表示及完整有效集识别是不同任务；HV 改善不等于完全恢复前沿。它是综述来源，不是现成仿真基线。 |
| 083 · IJOC | Biobjective Simulation Optimization on Integer Lattices Using the Epsilon-Constraint Method in a Retrospective Approximation Framework<br>[10.1287/ijoc.2019.0918](https://doi.org/10.1287/ijoc.2019.0918) | 先给挑战、贡献、术语和有效集图示，再由样本路径问题进入主算法与子算法，§8 讨论渐近行为，§9 数值比较，§10 总结。取用：在综述中明确其局部有效集目标与本项目有限预算可行前沿目标的关系；不是把它简化为一般确定性 ε-约束法。 |
| 087 · IJOC | Convex Optimization for Group Feature Selection in Networked Data<br>[10.1287/ijoc.2018.0868](https://doi.org/10.1287/ijoc.2018.0868) | 以网络分组特征的实际含义引出稀疏模型，再给凸近似与迭代方法，随后研究收敛、敏感性和预测表现。取用：先说特征组对应什么结构，再谈稀疏化；网络分类的分组条件不能替代本项目自适应仿真设计上的稀疏恢复条件。 |
| 090 · OR | Discrete Optimization via Simulation Using COMPASS<br>[10.1287/opre.1050.0237](https://doi.org/10.1287/opre.1050.0237) | 从局部与全局随机搜索定位进入整数有序问题、最有希望区域的构造与采样，再给收敛及实验。取用：局部目标和全局目标明示；几何区域机制用图解释。确定盒约束与随机响应的机会约束不是同一件事。 |
| 092 · IJOC | Domination Measure: A New Metric for Solving Multiobjective Optimization<br>[10.1287/ijoc.2019.0920](https://doi.org/10.1287/ijoc.2019.0920) | 从被支配程度的直观量进入数学定义及单目标转化，再讲理想/可实现搜索与比较实验。取用：新的质量量必须说明它度量什么；不能因为多了指标就声称增加证据。当前 HV/GD/IGD 已有明确分工，不因本篇另开实验。 |
| 097 · IJOC | Enumeration of the Nondominated Set of Multiobjective Discrete Optimization Problems<br>[10.1287/ijoc.2020.0953](https://doi.org/10.1287/ijoc.2020.0953) | 定义确定性多目标枚举目标，再讲搜索区、削减和计算加速，最后按实例族比较。取用：算法设计中的几何对象与返回目标应明确；完整枚举的定理和成本不适用于未知均值、有限预算的随机近似集合。 |
| 101 · OR | Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms<br>[10.1287/opre.2018.1778](https://doi.org/10.1287/opre.2018.1778) | 模型、采样准则、点层算法、多分辨率扩展及数值问题顺序清楚；终端质量、进度与空间分配分图呈现。取用：这是离散域学习与搜索叙事的首要标的，并提供裁图、重合曲线和重复数透明披露的直接范例。 |
| 109 · IJOC | Learning for Constrained Optimization: Identifying Optimal Active Constraint Sets<br>[10.1287/ijoc.2020.1037](https://doi.org/10.1287/ijoc.2020.1037) | 用重复求解参数化问题引出活跃集表示，再构造学习/发现方法和概率保证，最后在约束优化实例中验证。取用：表示学习必须服务于决策求解。学习已知确定约束的活跃集与学习未知随机物理可行性不是同一缺口。 |
| 110 · OR | Learning to Approximate Industrial Problems by Operations Research Classic Problems<br>[10.1287/opre.2020.2094](https://doi.org/10.1287/opre.2020.2094) | 先说明复杂工业问题与易解 OR 结构之间的联系，再讲结构化学习如何产生更有用的代理问题，以应用与实验检验最终决策。取用：特征学习的价值以优化结果证明，不止以预测误差证明；可借鉴“为何该表示改善决策”的段落逻辑，不移植问题专属保证。 |
| 118 · IJOC | Network Models for Multiobjective Discrete Optimization<br>[10.1287/ijoc.2021.1066](https://doi.org/10.1287/ijoc.2021.1066) | 依次定义离散多目标问题、网络表示、递归构造、保效变换及前沿枚举，再研究计算表现。取用：用一个结构图串起表示与算法，不把代码对象依次平铺。已知精确网络模型与本项目学习得到的统计代理应清楚区分。 |
| 119 · IJOC | Nonconvex Robust Optimization for Problems with Constraints<br>[10.1287/ijoc.1090.0319](https://doi.org/10.1287/ijoc.1090.0319) | 从既有无约束方法进入约束与实施误差模型，再构造鲁棒局部搜索、处理参数不确定性和应用。取用：约束数学形式先于算法保障；最坏情形邻域鲁棒性不等于物理概率可行性，不以标题 robust 为依据混用。 |
| 120 · IJOC | Online Mixed-Integer Optimization in Milliseconds<br>[10.1287/ijoc.2022.1181](https://doi.org/10.1287/ijoc.2022.1181) | 离线定义并学习解策略，在线使用策略与矩阵分解快速形成解，随后分析计算及三个应用。取用：离线准备、在线求解和训练成本分开，速度优势配合质量结果。稿件采用正式版准确题名与 2022 年元数据，不照搬本地旧稿的强措辞。 |
| 121 · IJOC | Online Risk Monitoring Using Offline Simulation<br>[10.1287/ijoc.2019.0892](https://doi.org/10.1287/ijoc.2019.0892) | 先把实时风险事件和可用信息定义清楚，再用离线仿真建立概率模型，讨论正则化、数据结构与样本增加，最后验证。取用：风险预测量先有物理事件含义，再有统计估计；它不是双目标优化方法，不宜强加为直接比较器。 |
| 123 · OR | Parallel Bayesian Global Optimization of Expensive Functions<br>[10.1287/opre.2019.1966](https://doi.org/10.1287/opre.2019.1966) | 问题与 GP/qEI 定义之后给可计算梯度、优化方法与理论，再分别检验内层计算和外层优化表现。取用：采集函数应给实际计算定义，内层数值误差与最终搜索质量分开。服务器同时运行独立实验不等于本文研究的批量并行采集。 |
| 126 · IJOC | PyMOSO: Software for Multiobjective Simulation Optimization with R-PERLE and R-MinRLE<br>[10.1287/ijoc.2019.0902](https://doi.org/10.1287/ijoc.2019.0902) | 分别面向实践者使用求解器与研究者实现/测试算法，先用图解释局部有效集，再展示 oracle 与随机流管理。取用：承认这是具体可运行算法软件及其局部收敛目标；软件教程式代码、调用输出属于它的贡献，不应模仿到本项目科技主文。 |
| 128 · IJOC | Rapid Discrete Optimization via Simulation with Gaussian Markov Random Fields<br>[10.1287/ijoc.2020.0971](https://doi.org/10.1287/ijoc.2020.0971) | 先简述 GP/GMRF 与原 GMIA，再由计算瓶颈引出快速/全局搜索分工，随后分析复杂度并做实证。结论明确留下复制配置与搜索进展问题。取用：用这一真实缺口强化本文动机；计算加速与评价效率两条成本口径分开。 |
| 130 · IJOC | Reducing Conservatism in Robust Optimization<br>[10.1287/ijoc.2019.0913](https://doi.org/10.1287/ijoc.2019.0913) | 从标准鲁棒模型进入违反量、期望违反量和违反概率等替代目标，分析左右端不确定性，再以 NETLIB 实例画出性能与鲁棒性权衡。取用：图表准确写明改善的是哪种风险/成本量；保守性不是单个词可覆盖的统一统计性质。 |
| 131 · IJOC | Reducing Simulation Input-Model Risk via Input Model Averaging<br>[10.1287/ijoc.2020.0994](https://doi.org/10.1287/ijoc.2020.0994) | 先用活动网络、排队、可靠性例子解释输入分布风险，再构造模型平均与交叉验证，最终研究输出保真度。取用：输入模型不确定性、响应内在方差与均值预测不确定性三者分开。本地 2017 年四作者稿不是正式五作者书目信息，亦不能用输入平均理论解释当前终端混合规则。 |
| 132 · IJOC | Relative Robust and Adaptive Optimization<br>[10.1287/ijoc.2018.0860](https://doi.org/10.1287/ijoc.2018.0860) | 由绝对最坏目标与相对 regret/competitive ratio 的区别进入重构和割平面方法，再在流、库存等例子比较。取用：先定义评价参照及量纲，再称相对优势。其绝对/相对鲁棒目标不是 HV 归一化或统计风险控制的同义词。 |
| 134 · IJOC | Robust Maximum Likelihood Estimation<br>[10.1287/ijoc.2018.0834](https://doi.org/10.1287/ijoc.2018.0834) | 先对比已有稳健估计范式，区分对抗与分布型输入误差，再构造局部/全局估计方法，以受控模拟和临床数据验证。取用：研究假设不同的“robust”方法要分开介绍；本项目对数正态轻先验不自动具有该文的鲁棒估计保证。 |
| 136 · OR | Robust Optimization for Unconstrained Simulation-Based Problems<br>[10.1287/opre.1090.0715](https://doi.org/10.1287/opre.1090.0715) | 先定义实施误差的最坏情形目标，配几何图解释鲁棒下降方向与局部极小，再给可实现搜索及电磁设计案例。取用：先图解机制再给公式，效果明确对应最坏局部成本。不能将该文作为 Tan VEPM 或机会约束概率模型的来源。 |
| 140 · IJOC | Simulation Allocation for Determining the Best Design in the Presence of Correlated Sampling<br>[10.1287/ijoc.1050.0141](https://doi.org/10.1287/ijoc.1050.0141) | 先定义预算和正确选择概率，两设计给精确解，多设计给近似问题与算法，最后检验收益。取用：精确结果、近似准则、动态实施分别陈述；相关采样与异方差对复制配置的影响不同，若本项目使用独立流，不把 CRN 的优势归给自己的模块。 |
| 145 · IJOC | Statistical Tests for Cross-Validation of Kriging Models<br>[10.1287/ijoc.2021.1072](https://doi.org/10.1287/ijoc.2021.1072) | 先定义 Kriging 交叉验证问题与同时误差控制，给基础和 bootstrap 两种检验，再用 Monte Carlo 研究错误率和实例。取用：预测—观测图要配误差定义与区间；有限样本数值通过不等于统计覆盖已被普遍证明。该文主要针对确定性仿真元模型，引用时保留范围。 |
| 148 · OR | Stochastic Localization Methods for Convex Discrete Optimization via Simulation<br>[10.1287/opre.2022.0030](https://doi.org/10.1287/opre.2022.0030) | 先定义精度、成功概率与仿真成本，按一维到多维建立 localization 算法和复杂度界，再以数值问题检验。取用：巨大离散域的优势来自明确凸性结构；应在综述说明它解决结构化问题，不能概括成所有高维仿真优化已有通用保证。 |
| 150 · IJOC | Surrogate Optimization of Computationally Expensive Black-Box Problems with Hidden Constraints<br>[10.1287/ijoc.2018.0864](https://doi.org/10.1287/ijoc.2018.0864) | 将“评价能否返回数值”作为可评价性问题，先介绍 RBF 与可评价性模型，再给全局/局部搜索及基准和燃烧仿真。取用：失败评价比例和目标质量同时呈现。隐藏约束是仿真代码不可评价，与有数值响应但不满足物理概率约束不同。 |
| 151 · IJOC | Surrogate-Based Promising Area Search for Lipschitz Continuous Simulation Optimization<br>[10.1287/ijoc.2017.0801](https://doi.org/10.1287/ijoc.2017.0801) | 先用示意图解释缩球估计、响应曲面和有希望区域的结合，再给算法、局部收敛、10 个加噪函数与库存例子。取用：机制图减少抽象公式负担；其连续 Lipschitz、局部收敛对象应准确说明，不能笼统归入所有整数格方法。 |
| 154 · IJOC | The Value of Randomized Solutions in Mixed-Integer Distributionally Robust Optimization Problems<br>[10.1287/ijoc.2020.1042](https://doi.org/10.1287/ijoc.2020.1042) | 相关工作后先给两节点设施选址例子，说明随机化决策为何有价值，再研究性质、精确列生成算法及数值结果。取用：一个简明机制例子可替代长串修饰词。随机化最终决策不同于优化算法的随机采样，也不同于本项目多点返回集合。 |
| 160 · IJOC | Virtual Statistics in Simulation via k Nearest Neighbors<br>[10.1287/ijoc.2018.0839](https://doi.org/10.1287/ijoc.2018.0839) | 先区分虚拟性能与常规稳态统计，定义条件估计问题，再研究最近邻一致性、误差估计、选择 k 与排队实验。取用：保留已有轨迹可支持新的统计问题，但前提是信息真实存在。它研究条件虚拟性能，不是跨设计异方差学习的直接近邻，不建议为扩充引用而硬加。 |
