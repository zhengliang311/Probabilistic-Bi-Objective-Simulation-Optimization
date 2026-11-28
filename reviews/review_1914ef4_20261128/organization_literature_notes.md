# OR-v8（1914ef4）组织、文献谱系与专业表达审阅

审阅日期：2026-11-28。范围：当前主文、电子补充材料、修订说明、Tan 原始 Word，以及两篇已发表的 Operations Research 近邻论文。此文件只提出编辑建议，不修改生产论文，不新增仿真。以下行号对应 `s_hetmoo_2026/paper/or_v8_20261128/` 下当前文件。

## 1. 总体判断及已经解决的问题

OR-v8 的组织与文献定位有实质改善。现在的主线是“有限预算下，借助跨设计结构与重复评价信息，同时改善可行前沿质量和推荐可靠性”，而不是介绍一组互相割裂的技术部件。引言已经按实际决策需要、两类不确定性、现有方法、本文方法与三项贡献展开；方法、理论和实验分章，实验开篇提出三个科学问题，结论集中说明收益与适用范围。这些修改是正确的，应当保留。

上一轮以下建议已经落实，本轮不再作为未修缺陷提出：

- `main_sec1_to_4.tex:7–21`：引言形成连续的问题与贡献论证；不再用内部修订记录替代研究动机。
- `main_sec1_to_4.tex:36,48`：正确区分大格网 GMRF DOvS 与枚举式排序选择，区分 qNEHVI 和 qLogNEHVI，删除不可支持的 “indispensable” 定位。
- `tables/lit_position.tex`：方法家族能力与本项目比较器适配配置已分开；表下注释指向 EC Table C.2。这比把整个 noisy MOBO 家族归为同方差方法准确。
- 主文 `:64`：九个合成比较策略是本文方法加八个比较器，其中六个来自文献；“literature-based comparator implementations” 正确反映适配关系。
- `main_sec1_to_4.tex:52` 及 `bibliography_or_v8.tex:17–18`：新增真实 Tan 未发表先导稿的谱系，而非把 VEPM 归给不对应的已发表文献。
- 主文 `:54`：三个实验问题明确；`:159–166`：结论不再逐项重复审计，适用范围集中。
- 主文表格已经移到 References 后；标题页使用三个 subject-classification 条目。不能继续按旧稿评价这些位置。

“算法与理论、实验是否绝对分开”的回答是：**章节职责已经分开；不应进一步把数学假设、算法依据与实现定义切断。** 理论应邻近它解释的机制，完整证明进入 EC；实验给出实现配置、比较与证据。把实验结果塞进方法定理是不合理的，把条件、计算公式、模型更新规则放在算法节则是必要的。当前最需要的是缩减重复与提升结果叙述层次，不是重新改造论文骨架。

## 2. 两篇最近邻 OR 全文对标及本轮检索边界

### 2.1 真实出版身份与全文

1. Ankenman, B., B. L. Nelson, and J. Staum (2010). **Stochastic Kriging for Simulation Metamodeling.** *Operations Research* 58(2):371–382. DOI: [10.1287/opre.1090.0754](https://pubsonline.informs.org/doi/10.1287/opre.1090.0754)。本轮重读作者提供的 [12 页发表全文](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf)，包括模型、参数估计、设计、实验和结论。网页上线时间不应取代正式卷期的 2010 年。
2. Salemi, P., E. Song, B. L. Nelson, and J. Staum (2019). **Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms.** *Operations Research* 67(1):250–266. DOI: [10.1287/opre.2018.1778](https://pubsonline.informs.org/doi/10.1287/opre.2018.1778)。重读 [Lancaster 作者接受稿全文](https://eprints.lancs.ac.uk/id/eprint/141688/1/GMRF4DOvS_final.pdf)，本地存档为 `reviews/review_cc2dd95_20261127/literature/Salemi_2019.pdf`，29 页；不能把接受稿页数误写成正式期刊页数。

这两篇分别覆盖本文的异方差仿真元模型与巨大离散域序贯优化两条主轴。它们不是本文整个概率约束双目标任务的同题基线，也不能直接证明本文的复合算法有效。

本轮实际访问了 Google Scholar 的两个精确题名检索地址：[Ankenman 题名检索](https://scholar.google.com/scholar?q=%22Stochastic+Kriging+for+Simulation+Metamodeling%22) 与 [Salemi 题名检索](https://scholar.google.com/scholar?q=%22Gaussian+Markov+Random+Fields+for+Discrete+Optimization+via+Simulation%22)。工具均返回访问不可用错误，未取得 Scholar 结果页。这里的出版信息、论证结构和术语判断来自出版社及作者全文，**不宣称完成 Scholar 大样本文献统计，不使用虚构词频来证明“OR 风格”。**

### 2.2 全文的论证路径及可借鉴部分

Ankenman 等先解释仿真元模型的决策用途，再区分仿真噪声与响应面不确定性；先建立参数给定时的预测与误差分析，随后讨论估计和仿真分配，最后用明确问题驱动的数值例子检查估计代价与误差评价。结论承认单一算例的证据边界。对本文最有价值的是“模型对象—条件分析—可执行估计—证据”的递进，而不是复制其章节标题。其均值、方差与误差比较图各回答一个问题。上述认识依据 [Ankenman 等全文](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf)。

Salemi 等先说明离散大域中的计算障碍，再给出 GMRF、采样和停止依据，继而展开算法及多分辨率处理；实验分别评价固定计算阶段的解质量、停止行为和规模表现。模型条件与算法近似的边界就地交代，结果段解释机制与证据。图表报告重复试验和离散程度；其删去图中极端点时明确披露，本文宜直接展示完整范围，不能借鉴为隐去坏结果的理由。上述认识依据 [Salemi 等全文](https://eprints.lancs.ac.uk/id/eprint/141688/1/GMRF4DOvS_final.pdf)。

应用于本稿的原创组织方案是：

| 部分 | 单一职责 | 当前可保留内容 | 编辑动作 |
|---|---|---|---|
| 引言 | 解释为何需要同时学习结构与分配重复评价 | 当前问题、三项贡献与路线图 | 删除更新同步的操作细节和回应旧评审的反衬句 |
| 文献 | 说明已有能力、本文继承和新增部分 | GMRF、随机克里金、MOBO、Tan 谱系 | 用正面继承关系替换“不是声称优先权” |
| 问题及模型 | 定义物理可行性、两目标、观测与预测对象 | 参数条件化 UK、方差结构 | 解释数学条件的作用，不加入工程验收语言 |
| 算法及分析 | 说明结构方差、探索/重复评价、终端确认如何协作 | 已修正的三个阶段和条件恒等式 | 先给机制，再给必要公式；数值常数和完整分支放 EC |
| 数值研究 | 回答质量、可靠性、结构与预算依赖三个问题 | 全部正反结果与 Holm 结论 | 每段一个证据结论，详细数字放表，执行过程放复现档案 |
| 结论 | 回答研究问题并给出边界 | 目前三段式结论 | 避免再用“不能保证全部……”叠加否定句 |
| EC | 完整算法、证明、配置、统计结果 | A/B/C 三部分 | 保留科学可复算细节，移走重算历史和工具验收流水账 |

标准术语应直接服务对象：design point、simulation replication、response-surface model、macroreplication、conditional prediction、replication allocation；上述术语可由两篇正文核对。不能机械禁用 “working posterior”“fixed support”“Stage 1–3”：前者区分工作模型，后两者是算法定义。真正需要移除的是项目修订阶段、执行回执、历史重跑层次和无科学作用的“审计通过”叙述。

## 3. Tan 原稿与 Anonymous2023Working：不是虚构引用

本轮直接读取 `Paper submission/A probabilistically constrained bi-objective simulation-based stochastic optimization.docx` 的 `word/document.xml` 与 `docProps/core.xml`。

- Word 首段题名与 `Anonymous2023Working` 的题名完全一致。
- 元数据创建及修改日期均为 2023-02-08，支持将这份本地未发表稿按 2023 年标识；该日期不能单独证明正式定稿或发表日期。当前参考文献没有捏造期刊、卷期或 DOI，因此此处没有发现虚构发表记录。
- `dc:creator` 为 `bao ji`，`cp:lastModifiedBy` 为 `Zhen Tan`。修订报告 `Revision_Report_cc2dd95_to_ORv8_20261128.md:66` 把后者直接写成“作者 Zhen Tan”，超出了元数据本身能证明的范围。档案中可改为“Tan 项目存档原稿；最后修改者 Zhen Tan；日期 2023-02-08”，作者身份以原始署名或项目作者记录为准。此项是溯源说明精度问题，不是算法来源造假的证据。

Tan 原稿已有概率约束双目标、特征分区方差共享、GPR 信念和 KG 搜索，其从问题、文献、模型/采样到合成与交通实验的展开值得继承。新稿的结构方差估计、纯误差信息、同步模型更新与序贯确认应被解释为这些思想的推进，不应声称首次把异方差或重复评价引入该问题。

当前 OR 采用 soft double-anonymous review：正文省去作者身份，以不泄露身份的方式引用自己的工作；对于会议扩展，另有明确匿名引用要求。未发表先导稿匿名引用与此目的相容，但官网不要求把所有普通自引一律改成 Anonymous。保留真实题名、未发表状态和可供编辑核对的原稿，比删去谱系更透明。不要把匿名本身写成“已证明完全双盲合规”；最终投稿包中的署名、补充附件和元数据需按同一规则处理。[OR 投稿指南](https://pubsonline.informs.org/page/opre/submission-guidelines)

## 4. 剩余编辑问题：有明确位置、有界修订

### 4.1 结果段应由结论组织，不能成为数字串联

实际检查主文第 18、21、22、24、29、30 页及 EC 代表页后，当前主要问题并不是全篇“短句碎片化”，而是若干段过长，比较器、均值、差值和 p 值并排堆积。

- 主文 `:64` 同段塞入九个方法、指标定义、5400 次运行、100% HV 审计、349540 次采集调用和检验方法。拆成“比较设计”“指标与统计”两个自然段，执行审计移至复现档案。
- 主文 `:91–92` 的跨方法比较应分成总体质量/风险、问题依赖、预算与时间三个段落。保留关键反例，完整每题每比较器数字留在 EC 表中。不能因为缩写而删去 R1-ZeroRep 的前沿优势或本文不显著的比较。
- 主文 `:120–124,136–140`、PDF 第 21–23 页：工程案例采用“系统与决策—评价协议—主要结果—机制解释”四个自然段。第 21 页大段逐一列方法与 raw/Holm p 值可压缩为显著和不显著结论，数值由表承载。
- 主文 `:85,88,91,120,122,136,138` 的 `\\paragraph` 以及 `:99–102` 的段首黑体，是本次用户要求简化的重点。改为含明确主语和发现的主题句；无需再增加一层小标题。定理标题、表头、算法编号不属于应一律删除的“段内黑体”。

### 4.2 将执行审计移到复现档案，保留科学信息

| 位置 | 应移走的内容 | 论文应保留什么 |
|---|---|---|
| 主文 `:54,69,97`；`main_sec1_to_4.tex:52` | “Following journal formatting...”及“after References”排版说明 | 正常表号引用 |
| 主文 `:64` | 单跑 HV 上界验收、349540 次调用零回退及两类调用分解 | 比较器定义、实际预算、指标、随机重复数、检验方法 |
| `ec_appendix_c_tables.tex:4` | 1920 新跑/5080 保留、1012000/3323000 等重算层次、零未决和零冲突 | 7000 个实际运行与160个等价派生条目的非独立性；最终计算成本及其评价定义 |
| `ec_appendix_b_proofs.tex:7,162`；`main_sec1_to_4.tex:284` | Lean/SymPy 脚本验收、零 sorry、核心公理等工程记录 | 精确恒等式、固定样本参考结果和自适应规则各自的数学范围 |
| `main_sec1_to_4.tex:267,282` | 主文中的 GLS/Cholesky 刷新顺序、所有 Layer/backfill/fallback 分支及补丁式说明 | 同步使用观测与重复计数、预测目标等价点去重、确认后再转移预算；完整实现放 EC 算法 |

版本复用情况应在复现档案完整保留，移走不是掩盖。EC 的 160 个别名条目不代表新增独立重复，这属于读者解释统计证据所需的信息，必须留在科学材料中。

### 4.3 专业表达的具体改法

- `main_sec1_to_4.tex:52`：“Finally, we note our methodological lineage explicitly”及“Rather than claiming priority...”改为直接叙述继承与增量，见下方可用英文。
- `:61`：“Following the two-level modeling organization of Ankenman...”把编排决定写进了数学叙事。改为“先在条件参数模型下建立预测关系，再讨论估计”，引用放到对应模型依据。
- `:195`：“quiet-scale empirical-Bayes moderation”不是这里需要创造的术语，可改为“empirical Bayes moderation using a lower-quantile prior scale”。
- `:196–197`：“anchor validation gate”“trust factor”“F-gate”可分别改为“validation using replicated designs”“calibration weight”“multiplicity-adjusted F test”；保留明确定义与实际阈值，不重命名代码接口。
- `:247`：“lucky calm-day draws”口语且案例化，改为“unusually small observations”或“downward estimation error”。
- `:237` 的自适应非交换性说明与其他位置重复：在经验尾部分位数定义处保留一次明确条件，在 EC 给完整讨论即可，不能暗示具有不存在的无分布覆盖保证。
- 不删除 `:269–278` 的 fixed-parameter 条件；它决定秩一公式何时精确，是数学内容而非防御语句。

## 5. 可直接采用的原创段落与章节引领段

以下为编辑底稿，不增加新数据、不改变算法。引用键与编号应由最终编译定位。

### 文献末段：正面交代 Tan 谱系

> The present method builds on an earlier probabilistically constrained bi-objective simulation-optimization framework that combined feature-partition variance sharing with linear-belief knowledge-gradient search (Anonymous 2023). We extend this line of work by learning structured variance functions from replicated pure-error information and coordinating exploration, replication, and terminal confirmation within a common simulation budget. These components address the interaction between cross-design learning and the reliability of the returned Pareto approximation.

### 问题及模型节引领

> This section defines the optimization problem and the statistical quantities needed to solve it. We distinguish uncertainty about the response means from the physical variation that determines chance feasibility. We first develop the predictor conditional on a specified model and then describe how its mean and variance components are estimated from simulation observations.

### 算法节引领

> The algorithm uses shared design features to learn response variation and allocates the simulation budget according to how additional observations can improve the recommended trade-offs. Initialization supplies replicated designs for variance estimation. Subsequent sampling alternates between new designs and additional replications, and the final stage concentrates observations on promising candidates whose feasibility remains uncertain.

### 探索与重复评价段：替换主文的实现流水账

> At each sampling step, unvisited designs are assessed for their potential contribution to the feasible Pareto frontier, while observed designs are assessed for the value of reducing predictive uncertainty. Replication scores use the conditional universal-kriging variance reduction derived below. The fitted model is updated with the current observations and replication counts before these scores are compared; feature and kernel parameters are re-estimated at the specified rescreening steps. Appendix A gives the update schedule and numerical settings.

### 终端确认段：保留修复带来的正确性，但不叙述补丁

> Terminal confirmation focuses on a compact set of candidates with distinct predicted objective values. Additional replications resolve uncertainty near the physical feasibility boundary, and a one-sided binomial exceedance test screens candidates with unfavorable observations. If the active candidates satisfy the confirmation criteria, the model is updated and the criteria are reassessed before the remaining budget is assigned to further exploration. The algorithm returns the non-dominated, prediction-distinct candidates that satisfy the terminal admission rule.

### 实验节及结果层次

> The experiments examine whether structured variance learning improves feasible frontier quality, how replication changes the balance between coverage and reliability, and how these effects depend on the problem structure and simulation budget. Synthetic problems allow these mechanisms to be examined separately. Two operational simulators then assess their combined effect using independent post-optimization scenarios.

> The synthetic results reveal a quality–reliability trade-off. Structured variance learning improves frontier quality relative to pooled variance in the reported comparisons, whereas allocating the entire budget to distinct designs can produce broader frontier coverage. The reliability and validation-cost results therefore complement hypervolume: they show what is gained or lost when simulation effort is shifted between discovering designs and refining their assessment.

这一段不取代逐题表，也不扩大“显著”范围。涉及具体优势次数、显著性或工程案例数值时，直接沿用经核实的表格；不能把这段概括改为“所有问题均优于全部方法”。

### EC 结果表前的简洁科学说明

> Each configuration uses 20 paired macroreplications. The evaluation contains 7,000 executed optimization runs; 160 additional ablation records correspond to configurations that are identical by construction and do not provide additional independent replications. Optimization calls and independent post-optimization validation calls are reported separately. The tables give means and standard deviations across macroreplications, with paired comparisons adjusted for multiplicity within each problem–budget block.

## 6. 图表：现有改进可保留，两个展示问题须处理

实看当前 PDF 与图 4 独立图后，图例、方法颜色和多面板安排总体清楚。主文第 18 页的 Fig.1/2 分别承载预算响应与质量/风险、估计/时间关系，职责合理；Fig.3 的两部分分别承载模块作用和敏感性，已比把所有结果混画更清晰。表 1 的定位与脚注、表 3 的解释性变体名、表 4 的 OOS 条件都值得保留。

1. **Fig.4(b) 的横轴从75%起，未在图注说明。** 图中 POSLS-KG 的 CDF 在左边界已约为0.27，说明可见范围之外存在实质低可靠性尾部。图注仅称经验 CDF，读者无法看见整个分布。建议恢复完整0–100%横轴，必要时加75–100%的局部放大；或明确标注截断并报告每种方法低于75%的比例。前一种最直接且零新增仿真。Fig.5(b) 也从75%起，应同样说明显示范围，具体低尾数量由既有记录核实。图4的低尾问题不是审美偏好，也不能据此推断作者故意选择性汇报。
2. 主文第29页 Table2 的方法列被压缩，`SK-EHVI` 与 `POSLS-KG` 相邻处难以辨读；主文第18页Fig1的九方法图例较小。保持数据不变，可通过较短且在脚注完整映射的列名、调整列宽和字号解决，不建议再删掉一个表现不利的比较器。MORBO-c 目前省略于主表并在脚注明示，完整结果在 EC，这不等于隐瞒；若版面允许，纳入可提升主表对称性。

对标两篇 OR 论文应学“图回答一个问题、统计单位与不确定性说清楚、裁剪范围透明”，不应仿制旧版图形字体或把缺失尾部当作正常做法。Salemi 接受稿第17页实看可见箱线图、均值/标准误和明确删点说明；本稿可以用原有曲线与表达成同样的信息透明，无需新造实验。

## 7. 公式一行一个：具体编辑位置和规则

这是本次用户的编辑偏好，不是已核实的 OR 独立硬性规范。应遵守，但不要把所有正文内数学符号展开成独立行，造成篇幅膨胀。

独立定义或独立结论分别占一行；同一式的等价链可以保持同一行，过长右端用 `split` 或 `multline` 换行。用 `align`/`aligned` 对齐，只有需要引用的式子编号，不以缩小字号、`resizebox` 或负间距挤入。

具体位置：`main_sec1_to_4.tex:75–78` 的位置尺度模型与矩条件，`:108–114` 的模型与多个分布，`:127–129` 的预测均值与系数估计，`:174` 的多个累积量，`:200–202` 的尺度位移与更新后预测，`:215–217` 的恒等式与期望，`:228–230` 的两个 Lasso 界。EC 对应算法定义和证明中的并列公式同步处理，尤其 `ec_appendix_b_proofs.tex:27,55,104`。

例如目前 `:200–202` 可改为：

```latex
\begin{align}
\delta_{\mathrm{post},k}
  &= \log\!\left(
       \frac{\sum_{i\in\mathcal R}\mathrm{SSE}_{k,i}}
            {\sum_{i\in\mathcal R}\nu_i\exp\{\tilde\eta_k(x_i)\}}
     \right), \\
\hat\eta_k(x)
  &= \tilde\eta_k(x)+\delta_{\mathrm{post},k}.
\end{align}
```

这只改变阅读与编号，不改变数学含义。段内加粗不是 OR 的一般禁令，按用户风格要求集中减少结果段与算法介绍段的黑体即可；定理名、算法编号、表列标题有正常导航作用。

## 8. 页数规则：不作超出官网文本的裁决

当前主文30页，References从第25页末开始，表格在29–30页；EC30页，References在27–30页。主文 regular-paper 上限为排除参考文献后的30页；官网也写 EC 不应长于 manuscript，但在这条 EC 比较中没有明确重新规定双方是否排除参考文献、以及混合页面如何折算。表格没有被明确排除于正文篇幅。[OR 投稿指南](https://pubsonline.informs.org/page/opre/submission-guidelines)

因此，不能用“EC30 > 主文25”直接判违规，因为25还遗漏了后置表格；也不能把 README 的“30≤30”当作所有口径的充分合规证明。可靠表述是当前文件的页数事实与比较口径。通过删除本报告所列执行史、压缩超长结果段和去除重复范围说明，可自然缩短 EC 和主文，不必为了一个未明确的口径增加审批或重新组织研究。

## 9. 有界编辑顺序与验收目标

第一步，保留现有科学骨架与全部结果，修正图4低尾展示，统一图5范围说明；图形输出应涵盖既有观测而不丢弃样本。第二步，将执行审计和重跑层次移至复现报告，留下独立重复数、别名非独立性、预算与统计定义。第三步，替换段内黑体和超长数字段，采用上面的主题句、引领段与方法说明；不改显著性结论。第四步，将并列公式拆行并重新编译，检查受影响页面的公式、表头和图注是否清楚。最后逐项核对原始表中正负结果均仍有承载位置，确认引用与编号正常即可。

本轮组织与术语审阅不提供任何新增仿真的理由。最近邻对标的目标应是让读者更快理解已成立的贡献、条件和结果，而不是再添加一个证明层、又一轮审计数字或新的实验分支。
