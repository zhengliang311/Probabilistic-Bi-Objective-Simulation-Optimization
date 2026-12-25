# OR-v12 文献谱系、引文与科学叙事专项评审

审阅对象：`30f27f0`（对照 `9be3b7c`）；日期：2026-12-01。此专项只读审阅生产稿，未改求解器、模拟器、原始结果和生产 LaTeX，未新增仿真。

## 1. 编辑判断

本轮对实际算法定义、统计术语和连续机制叙述的修订是实质改进。当前引言清楚交代了运营问题、预算冲突、均值与内在方差的区别，以及共享信息怎样服务于探索、复制和终端确认。综述按大离散域搜索、异方差元模型、受约束多目标优化组织，比按代码模块逐一介绍更适合 *Operations Research*。稿件也保留了无复制搜索、置换结构、常方差与微电网的不利结果，不能据此次删比较器认定作者挑选有利结论。

需要区分的关键不是“五个比较器是否足够”，而是**删去一个未发表比较器、说明来源关系、改变算例名称这三件事不同**。保留五个公开文献适配比较器可以成立。审阅过程中作者先称Tan原稿是“另一篇相关未发表稿，本稿使用其中部分工作”，随后明确要求主文和EC不出现其算法、相关内容、引用、比较器或结果，并将其界定为仅供写作参考。本轮按最新指示不恢复正文/EC自引或比较器。两种来源表述不同，应留在非投稿评审档案中，不能用字词清零代替对实际关系的判断。原始Word、现有代码与项目历史仍显示研究问题和部分算例的连续关系；最终来源关系需由作者据实澄清，而不是由自动检查宣布完全独立。

另有一处明确漏引：本轮重新强调“classic ZDT”来源，但主文70条、EC13条文献均没有 Zitzler、Deb、Thiele (2000)。P3也并非标准二进制ZDT5。补引与给出改造后的函数定义就能解决，不需要重新评价算例。

## 2. 阅读范围与证据来源

本轮重新阅读了 OR-v12 的引言、综述、实验定义和结果叙述、文献定位表、比较器规格表、主文与EC题录、投稿信，以及本轮逐项修改报告。逐条比较题录键、当前引用位置与上一提交，检测的具体问题是删除条目后出现悬空引用、漏改归属或新增题录错误；发现问题会直接改引用或声明，不触发实验。

本地 `E:/从Dell移动到X1/OR-JOC文献` 的稳定分类沿用上一轮已提交成果：167个PDF中，41篇不同的目标期刊主论文，11篇OR、30篇IJOC；重复副本和EC分别处理。下文完整保留41篇逐篇结构与取用记录，并明确这是**既有阅读成果的复用**。本轮重新从原PDF抽取、阅读 Ankenman等(2010)及 Salemi等(2019) 的引言、组织结构、关键解释段、实验目的和图注，并渲染查看两篇图文页面。本轮没有重新逐篇证明41篇论文的所有定理。

本轮还重新读取了 Tan 原Word的正文及数学XML，定位早期问题定义、方法定位、RZDT算例与IGD轨迹描述；与当前 `benchmarks/synthetic_suite.py` 的P1–P3函数直接对照。Google Scholar域名题名检索没有给出独立可用条目，未声称拥有其全文语料库访问权限。官方规定与ZDT原文通过出版机构/作者原始来源核验。

## 3. Tan早期稿件：事实、解释与应采取的行动

### 3.1 材料能够直接证明什么

原文件为 `Paper submission/A probabilistically constrained bi-objective simulation-based stochastic optimization.docx`。本次XML段落索引从0开始：

- 第53段已经提出参数化GP信念、未知方差、多目标与另一随机响应的概率约束，并把跨设计方差学习列为方法贡献。
- 第185段明确把ZDT1、ZDT2、ZDT5加噪声、加概率约束并离散化，命名为RZDT1、RZDT2、RZDT5。
- 第196–201段定义并绘制IGD随迭代变化，采用10次独立运行。
- 附录C第724–735段给出三题的函数及域。P1/P2采用五维`0..100`整数格；P3为`0..30 × {0..5}^4`。这是当前P1–P3的实际前史，不仅是章节结构参考。

当前 `benchmarks/synthetic_suite.py:77–103,409–443` 仍保留RZDT键名、均值/约束结构和相关说明。P1/P2沿用ZDT型目标及中部排除式机会约束，另设输入依赖噪声；P3已作归一化平滑与阈值变化，因此也不能反过来声称它与原Word逐式完全相同。举例，当前P3为 `mu1=u1`、`mu2=(1+sum(u2:ud))/(1+u1)`、`mu3=u1-0.55`；这与旧Word中以原整数坐标写出的比值式不同，但直接研究谱系仍然清楚。

这些事实证明项目的研究问题和部分算例经历了连续发展。它们**不证明当前S-HetMOO照搬旧求解器**，也不支持把当前方法的显著统计改进抹去。纯误差结构学习、响应分开的ARD-UK均值代理、探索—复制—确认配置和扩展实验，仍有清楚的方法及证据增量。

### 3.2 作者最新指示与待澄清的事实边界

本轮先区分“同一论文内部早期草稿”与“另一篇相关稿件”，因为前者并不自动需要单列文献。作者先回复“另一篇相关未发表稿，本稿使用其中部分工作”，继而明确要求该原稿目前仅作写作参考，主文和EC不含其相关内容。最新指示决定本轮实际编辑范围：不恢复匿名条目、旧算法、比较器或结果。

这项编辑指示不能同时作为“历史材料没有实际关系”的证据。科学判断应区分：当前求解器是否采用了旧算法；算例或问题构造是否具有共同研究谱系；是否只是借鉴写作组织。现有材料支持后两者需要说明，不能据此直接认定当前S-HetMOO使用旧算法。作者应最终确认具体使用范围、原稿的公开/在审状态和作者关系。对编辑私密提供一段相关稿关系说明，是可采用的处理建议；本专项不把它直接写进投稿件，也不重新向外发送文件。

最小已授权修正是补经典ZDT来源、明确实际P1–P3函数、保持五比较器和原数值，并在内部报告避免“改名切断谱系”“零词条命中证明独立”的推论。是否需要额外科学归属须依据作者最终澄清的真实使用关系处理，不能未经同意强制加入正文自引；也不能因当前不加入就宣称这一事实问题已经核验结束。没有证据足以把此分歧定性为作弊意图。无需恢复已移出的720次比较器运行。

### 3.3 官方依据与适用边界

*OR* 的正式伦理说明要求披露作者、合作者或其他人的相关重叠稿件；对既往发表或在审工作作为基础的情况，要求说明新增贡献。它没有规定“参考文献必须全部已发表”，也没有规定一份从未独立传播的同稿早期草稿必须另列条目。[OR伦理说明](https://pubsonline.informs.org/page/opre/guidelines-for-ethical-behavior-in-publishing)

*OR* 采用soft double-anonymous：编辑能看到作者身份，审稿人看不到；自引需以不直接暴露身份的方式表述。匿名性是披露方式的问题，不是删除真实相关关系的理由。[OR投稿指南](https://pubsonline.informs.org/page/opre/submission-guidelines)

INFORMS作者指南要求读者在综述结尾理解本文新增贡献，并鼓励清楚引用相关既有工作；它同时明确综述应关注真正相关的文献，而非尽可能增加篇数。这支持保留当前集中叙事，而非再扩展实验或堆积参考文献。[INFORMS作者指南](https://pubsonline.informs.org/authorportal/submission-guidelines)

## 4. 算例名称、经典来源与比较器身份

### 4.1 补上ZDT来源并区分原型和改造

主文 `S_HetMOO_Operations_Research_Manuscript.tex:66` 的“adapt classic ZDT”应就近引用：

**Zitzler, E., Deb, K., and Thiele, L. (2000). Comparison of Multiobjective Evolutionary Algorithms: Empirical Results. Evolutionary Computation 8(2):173–195. DOI:10.1162/106365600568202.**

[作者公开全文](https://tik-old.ee.ethz.ch/file/28a0c04f18dc488951e02f3cb8fc49a3/ZDT2000.pdf) 的定义4、式(7)、(8)、(11)区分了ZDT1、ZDT2和二进制欺骗型ZDT5。现稿的P1/P2是加上离散域、异方差和物理概率约束的派生问题；P2的断开可行前沿来自所加约束，不是经典ZDT2自身的基本形状。P3是整数格上的平滑比值变体，不是标准bit-string ZDT5。

`Het-ZDT1 / Het-ZDT2 / Het-ZDT5-Smooth` 作为展示名可以继续使用，前提是EC明确给出实际均值、方差、域和阈值，并表述为ZDT-inspired。不能用名称替换当作新来源的证明。报告U3“彻底切断与未发表手稿关联”应改为“统一展示名称，保持实际函数与研究来源说明一致”。

这一更正改善可复现性与引用准确性，没有改变测试题或实验结论，也不要求重跑。

### 4.2 五个适配比较器合理，但不能升级为五个原版算法

当前主文第68行和EC比较器规格表使用了 `implementations adapted from published methods`，并具体说明MORBO-inspired、SK-EHVI替代MEI、MOCBA-inspired复制、hetGP点态准则与IMSPE的不同。这是科学、诚实的写法，应保留。它正面说明实际比较了什么，比“100%高保真原版复现”更有信息。

删除未发表适配比较器不等于篡改其它结果。本轮汇报中仍展示无复制策略更高的均值HV、置换及常方差控制的不利结果，也披露检验家族变化后的两处新增不利边界结果。因此，这一变更本身没有提供“只挑好的”的证据。外部数量由六变五和检验家族改变，应保留在复现档案；论文准确列五个比较器即可。

“五项已发表外部基线”宜在报告中也统一为“源于五类已发表方法的项目适配实现”。这些实现是作者针对离散物理机会约束问题的改造，出版的是来源论文，不是本项目每一条组合规则。无需因此另建基线或进行新仿真。

## 5. 当前参考文献差分核验

本轮静态核验结果是：主文**70个条目、70个唯一引用键，零未引条目、零缺失条目**；EC **13个条目、13个唯一引用键，同样完全对应**。相对前轮，主文只删 `Anonymous2023Working`；EC只删它和已不再用于被删比较器说明的 `Negoescu2011`、`Zheng2022`。后两篇仍在主文用于线性KG与双目标稳健仿真优化，保留合理。没有新增正式文献，也没有证据要求重做其余已核实题录的批量Crossref查询。

上述双射只说明引用连接完整，不会自动发现一篇从未登记的新漏引；ZDT2000正是实际例子。也不能把“70条都是已发表来源”视为科学质量的准入条件。当前59条DOI与其余已核实会议/书籍题录可以沿用，但书籍与会议来源不宜统称为70篇期刊式同行评议论文。

上一轮 `REFERENCE_REGISTER.md` 及逐引用支持审阅继续提供未变条目的依据。当前应针对ZDT源、独立相关稿件关系（若适用）作小范围修正，而不把已经核实的70篇再次全部查询。补引后相应文献计数和验证脚本应随真实内容更新，不能为了维持70/70而拒绝必要引用。

## 6. 两篇OR标的的深入对标与实际落地

### 6.1 Ankenman、Nelson、Staum (2010)

**Stochastic Kriging for Simulation Metamodeling. Operations Research 58(2):371–382. DOI:10.1287/opre.1090.0754.** [出版记录](https://pubsonline.informs.org/doi/10.1287/opre.1090.0754)

本地文件含下载页共13个物理页。正文先用运营仿真的昂贵响应引出元模型需求，再区分intrinsic与extrinsic uncertainty；§2在参数给定下解释预测，§3讨论未知参数估计与评价配置，§4数值例子，§5结论。这样的分层正是当前§3“已知参数代理”→§4“估计与配置”的合理依据。应借鉴依赖关系，不照抄句子或把标准公式包装成原创。

段落组织的有效之处是：给读者一个具体数学对象，再说明为何存在这层不确定性，接着才解释公式。当前§1两类不确定性、§3先定义物理响应及均值方差、§4纯误差锚点与均值代理分开，已经应用这一逻辑。公式后应解释量的角色，例如复制降低的是均值估计不确定性，不是物理响应本身的方差。独立含义的等式宜逐行排，紧密相连的定义可用aligned排列，不能机械把所有子定义拆成新符号。

图2（正式p.379，本地第10页）用实线表示拟合曲面、虚线表示真曲面、圆点表示模拟估计，并解释带宽的数学意义；图5比较实际与估计MSE。视觉上依靠线型和对象含义，而非复杂配色。当前主文的样本均值、真实参考前沿、可行性和误差带必须同样清楚区分。图4/运营散点若显示OOS均值，轴与图注就写样本均值；不能借助“理论均值”符号显得更精确。

### 6.2 Salemi、Song、Nelson、Staum (2019)

**Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms. Operations Research 67(1):250–266. DOI:10.1287/opre.2018.1778.** [出版记录](https://pubsonline.informs.org/doi/10.1287/opre.2018.1778)

本地18个物理页包括下载页，正文为Articles in Advance 1–17页。文章从可枚举R&S与无法穷尽大域的差别入题；§2先讲GMRF邻域、精度矩阵和采样量，§3给点层算法，§4由规模瓶颈引出多分辨率扩展，§5用终端质量、进度与空间配置回答不同问题。每个模块由上一个尚未解决的困难引出，没有以实现顺序取代论证逻辑。

本项目最恰当的对应是：跨设计统计学习回答“共享哪些信息”；探索/复制评分回答“下一次评价做在哪里”；终端规则回答“最终交付哪些方案”；实验分别检验可行前沿质量、配置作用与运营权衡。方法与实验按章节分开已经合理，不应追求切断机制与证据之间的联系。结果分析可回指方法公式，方法中的理论机制可帮助读者预期实验现象。

其图3将终端gap箱线图、均值、标准误和400次重复数放在同一可理解语境，明确说明被裁去的3个离群观测；图4说明省去重合曲线的理由，图5单独展示评价配置。当前图3应继续明确每个检查点的可用重复数、空集/无限GD处理以及横轴真实评价数。不能为了“防御语句少”删掉这些解释。图例、线型、轴标和单位解决读图问题；任务ID、提交链、校验器exit0则留在档案。

### 6.3 从41篇语料中应实际采用的组织，而非机械套版

问题层最邻近的IJOC参照是 Cooper、Hunter、Nagaraj 的整数格双目标回溯逼近；它帮助区分局部有效集的渐近目标和本文有限预算下的可行前沿近似。Semelhago等的快速GMRF研究为复制次数影响搜索进展提供真实动机。SimOpt及其诊断论文支持区分同一运行进度、独立预算点和终端结果。其余文献应按下文逐篇索引选择适用模块，不应因为都出自OR/IJOC就全部引用或成为新实验基线。

## 7. 当前行文的评价与有限修订建议

引言已经清楚覆盖重要问题、研究挑战、动机、知识缺口和三项贡献。创新定位集中在纯误差结构方差学习、解耦均值代理和统一预算配置的结合；不是把ARD、kriging、EHVI或方差恒等式分别宣称为首创。这个定位值得保留。主文与EC的分工也基本合理：主文足以理解统计对象和决策链，EC承接完整伪代码、证明、函数规格和全量表。

当前已消除前轮大部分重复防御句，不能笼统评价为“仍然杂乱、必须全面重写”。可精简的一处是摘要的 `rather than uniform frontier dominance`，可用正面而准确的“structure-dependent frontier gains and improved average recommendation reliability”替换。完整胜负、条件和微电网结果仍留在实验及范围段。`working precision`、`conditional`、`fixed-sample`是数学对象限定；删除会改变理论命题，不属于装饰性防御。

本轮读取的方法正文未见常规段落使用黑体小标题。EC的Algorithm A.1–A.4标题是正式算法标识，不应为了“无黑体短标题”把伪代码名称删除。方法中的Stage 1/2/3是算法阶段；它们不同于项目开发阶段编号。正文不应出现本地版本号、分片回执或“零未发表残留”的验收语言。后者在当前生产正文未见，但README和修订报告将其当成积极目标，建议改成“来源与内容一致性修订”。

## 8. 最小可执行修订与停止条件

第一步，按作者最新指示保持正文/EC不含未发表稿条目、算法或比较器，同时在本评审档案保留上述来源表述差异与实际材料依据。作者最终澄清具体关系后，再决定是否向编辑提供私密说明。验收目标是当前投稿件与真实发展关系不冲突；不以必须恢复或维持某个引用数量为目标。

第二步，补ZDT2000准确条目，在实验首次介绍处说明ZDT-inspired；EC写出P1–P3实际响应定义及变化，保留现有函数和结果。只核查新定义与当前函数的一致性及引文连接，不重审整个基准库。

第三步，保留五个公开方法适配比较器，在报告统一该准确称呼；删除“改名切断关联”“全已发表因而纯净”等论断。主文保留完整结果与必要范围解释，摘要改为正面陈述。

这些工作完成并完成受影响引用、排版与新函数说明的局部验收后，即结束本专项。没有必要加N=1000、重做五个基线、恢复第六比较器或再增加一轮算法改造。

## 9. 41篇目标期刊论文逐篇结构与取用索引

以下逐篇记录复用已提交 `reviews/review_9be3b7c_20261201/LITERATURE_REVIEW.md` 的稳定研究成果；本轮增加的直接原文核验范围见上文第2、6节。编号为既有文件语料索引，不表示本文参考文献编号。每篇说明应借鉴的组织，以及不能跨问题照搬的部分。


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
