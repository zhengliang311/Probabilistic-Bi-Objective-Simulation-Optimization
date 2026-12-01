# OR-v10 修订稿逐引文支持性审阅

审阅对象：`s_hetmoo_2026/paper/review_revision_b72d1f1_20261130/` 中主文与电子补充材料；原始 `b72d1f1` 保持不动。日期：2026-11-30。本文与 `REFERENCE_AUDIT.md` 分工：后者处理题录，本文件处理“原文究竟支持本稿哪句话”。

## 1. 范围与结论

修订稿共引用 **71 个不同的文献 key**。下面逐项记录实际支持的论述、已读证据及判断。相同文献在综述、方法、实验和 EC 重复出现时，分别说明用途；逐处源文件与行号见本目录 `references/citation_contexts.json`。该文件只是定位工具，不是支持性结论。

**目前主要的概念归类与方法来源能够得到支持；发现的归因问题已在修订副本中改正。** 最重要的是：恢复 Tan 未发表原稿的直接谱系；区分连续 SPAS 与离散搜索、凸离散定位与一般离散黑箱；准确叙述 SK-MOCBA 的 MEI；承认 Gelbart 等已经处理二项成功概率约束；把医疗排班背景引文移回它实际支持的语句。没有依据把这些文献说成已证明本稿整个自适应算法的正确性或全局收敛性。

实际阅读范围分为三类：本地完整文献的结构与相关正文阅读；公开原始论文中的特定相关段落；出版商或作者提供的摘要、书籍章节摘要/目录。**这不是“71 篇全文逐页精读完成”的声明。** 两篇核心 OR 标的的全文与图表分析、41 篇本地 OR/IJOC 文献的逐篇结构阅读见 `LITERATURE_REVIEW.md`。只有题录或目录的条目明确列出缺口。检索使用公开网页、出版社、作者机构与本地原文；未把普通搜索或 Crossref 查询称作 Google Scholar 全文语料访问。

## 2. 逐项支持性记录

“支持”只针对本行列出的论述，不表示对该文献所有定理或本项目全部实现的背书。下表中的 `本地 ID` 对应 `literature/inventory.json` 及同号提取文本。

| Key | 修订稿中的用途与实际论述 | 已读原始证据范围 | 审阅判断与必要边界 |
|---|---|---|---|
| Adcock2022 | §2.3：高维稀疏多项式近似可利用可压缩结构。 | [SIAM 第7章摘要](https://epubs.siam.org/doi/10.1137/1.9781611976885.ch7)；[作者书籍网站](https://sites.google.com/view/sparse-hd-book/home)的内容介绍。未逐章通读全书。 | 支持概念定位。书中是近似与采样条件下的理论；本稿结构字典的具体效果仍来自本稿实验。 |
| Amaran2016 | 引言：仿真优化适用于昂贵随机系统；§2.1：SO 方法分类。 | 本地 ID 011，综述摘要、引言与方法分类正文。 | 支持。已移除把该综述笼统挂在“本稿两目标+物理机会约束”整句后的歧义。 |
| Ament2023 | 引言/§2.3/基线表：对 EI 类准则进行对数域计算，改善数值退化；qLogNEHVI 来源。 | [NeurIPS 官方论文](https://proceedings.neurips.cc/paper_files/paper/2023/file/419f72cbd568ad62183f8132a3605a2a-Paper-Conference.pdf)，摘要与方法起始部分；原文明确处理 EI/EHVI 近零数值问题。 | 支持。应与 Daulton2021 的 NEHVI 来源分开；本稿已分开。 |
| Ankenman2010 | 引言/§2.2：内禀噪声与响应面不确定性；§3：固定参数建模→未知参数估计的写作组织；EC：SK 比较器来源。 | 本地 ID 050 全文、方程、实验与图表；[OR 原文入口](https://doi.org/10.1287/opre.1090.0754)。 | 支持且是最紧密的建模标的之一。SK 本身不是本稿的新贡献；响应特异均值结构与方差共享/分配耦合是本稿增量。 |
| Applegate2020 | §2.1：MO-SCORE 为多目标有限候选 R&S 分配样本以控制误分类。 | [期刊原始摘要](https://www.tandfonline.com/doi/full/10.1080/17477778.2019.1633891)；[作者预印本](https://web.ics.purdue.edu/~pasupath/PAPERS/2018moo.pdf)摘要与引言。 | 支持。原文重点为三及以上目标、有限系统集、渐近分配；不应借此声称本稿巨大域发现或机会可行性有相同保证。 |
| Balandat2020 | §2.3/实验/EC：BoTorch 的 MC acquisition 与实现平台来源。 | [NeurIPS 官方摘要](https://proceedings.neurips.cc/paper/2020/hash/f5b1b89d98b7286673128a5fb112cb9a-Abstract.html)。 | 支持平台描述；不是 qNEHVI/qLogNEHVI 原始算法的替代引文。相关算法已另外引用。 |
| Bickel2009 | §2.3：稀疏估计与 oracle 型误差分析的理论背景；辅助 Lasso 条件的来源。 | 出版商存入 Crossref 的原始摘要（本地 `references/Bickel2009.json`）。本次未逐行重读整篇证明。 | 支持高维稀疏估计的概念背景；不能自动覆盖重筛、自适应样本、估计权重和异方差残差的整套程序。具体辅助引理条件由本稿理论审阅单独核对。 |
| Binois2018 | 引言/§2.2/EC：通过重复评价和潜在方差过程联合估计异方差 GP；比较器的建模来源。 | [作者原始预印本摘要](https://arxiv.org/abs/1611.05902)，明确 Woodbury、复制设计、潜变量方差、单一联合似然及梯度。 | 支持。联合似然与方差模型来源清楚；“高保真重建”是否达到实现逐项一致不能仅靠此引文证明，须由源码审阅决定。 |
| Binois2019 | 引言/§2.2/EC：以 IMSPE 比较新位置与重复评价，并用 lookahead 设计。 | [作者全文](https://arxiv.org/html/1710.03206)，§3 的 IMSPE 与 add-one 设计段落、摘要。 | 支持。它解决的是设计/预测误差准则，不等同于本稿机会约束帕累托效用；当前定位准确。 |
| Buhlmann2011 | §2.3：Lasso、变量选择及高维概率工具背景。 | [Springer 原始书籍页面](https://link.springer.com/book/10.1007/978-3-642-20192-9)，内容说明与第2、6、7、14章目录；未通读全书。 | 支持一般背景。若把本稿某条精确不等式归于此书，须增加具体章/定理定位；当前概述没有这样声称。 |
| Chen2000 | §2.1：OCBA 将有限复制预算分配给候选系统。 | [Springer 原始摘要](https://link.springer.com/article/10.1023/A:1008349927281)，其目标是通过复制数分配提高 ordinal optimization 效率。 | 支持分配方法谱系；未核其渐近公式的逐字重用，本稿此处也未重用。 |
| ChenChen2008 | §2.3与方差学习：eBIC 的模型复杂度惩罚思路。 | [出版社摘要](https://academic.oup.com/biomet/article-abstract/95/3/759/217626)；[作者原文](https://www.stat.ubc.ca/~jhchen/paper/Bio08.pdf)起始部分。 | 支持 eBIC 背景。本稿以加权有效样本量及筛选字典代入，是本稿工作选择，不应继承原文模型选择一致性；修订稿对此已限定。 |
| Chen2019 | §2.2：贝叶斯 SK 估计。 | 本地 ID 052，摘要与引言中的参数不确定性、贝叶斯 SK 说明。 | 支持。不是对本稿 UK 的全部参数后验积分实现的声明。 |
| ChenKim2016 | §2.2：SK 用于风险敏感输出（VaR/CVaR）而不仅是均值。 | 出版商原始摘要（`references/ChenKim2016.json`）。 | 支持风险函数 metamodeling；VaR/CVaR 目标不同于本稿对每次响应越界概率的约束。 |
| ChenZhou2017 | §2.2：固定预算下以积分均方预测误差协调均值表面探索与利用。 | [出版社摘要和引言](https://www.sciencedirect.com/science/article/abs/pii/S0377221717302643)；[作者接受稿](https://repository.arizona.edu/bitstream/10150/626021/1/3_12_2017_DesignSK_EJOR_R2%20_nohighlight.pdf)摘要。 | 支持。修订副本已把它从“distributional constraints”笼统并列中移到 mean-surface experimental design，避免误归类。 |
| ChowdhuryGopalan2017 | §2.3：核函数学习中的自归一化集中界背景。 | [PMLR 原始论文](https://proceedings.mlr.press/v70/chowdhury17a.html)，摘要和模型起始部分。 | 支持条件化 RKHS 理论背景；原文不能直接保证自适应重筛、核超参估计后的置信区间。稿件不应跨越这一条件，本轮理论分层已保留。 |
| CohenMigliorati2017 | §2.3及初始化：加权最小二乘与采样分布匹配的启发。 | [作者摘要](https://arxiv.org/abs/1608.00512)；[原文 §4](https://archive.numdam.org/item/10.5802/smai-jcm.24.pdf)中采样/权重设计。 | 支持 leverage/Christoffel 型设计思想。具体 ridge leverage、候选子集和复制配额是本稿设计，不能表述为原文稳定性定理已经直接覆盖。 |
| CooperHunter2020 | §2.1：PyMOSO 提供多目标仿真优化算法、问题与实验软件。 | 本地 ID 126，摘要、架构与示例章节。 | 支持。软件论文的存在不构成本稿当前算法收敛证明。 |
| Cooper2020 | §2.1：retrospective approximation、局部有效集的双目标随机优化。 | 本地 ID 083，算法叙事、理论条件、实验、Fig.11–12；[IJOC 原文](https://doi.org/10.1287/ijoc.2019.0918)。 | 支持，且是比一般 BO 更直接的 MOSO 理论邻居。修订稿正确写 locally efficient sets，没有偷换全局前沿。 |
| Daulton2021 | 引言/§2.3/基线：噪声下对不确定帕累托前沿积分的 NEHVI/qNEHVI。 | [NeurIPS 原文](https://proceedings.neurips.cc/paper_files/paper/2021/file/11704817e347269b7254e744b5e22dac-Paper.pdf)，摘要、首节。 | 支持 noisy EHVI；qLog 归 Ament2023，不能互换。 |
| Daulton2022 | 引言/§2.3/EC：MORBO 的多个协调局部信赖域。 | [PMLR 官方页](https://proceedings.mlr.press/v180/daulton22a.html)，摘要及论文首节。 | 支持机制定位。加入机会约束、离散取整和外部推荐规则属于本项目比较器适配。 |
| Eckman2023SimOpt | §2.1：共同测试床和可复现实验软件。 | 本地 ID 004，整篇组织、软件组成、示例。 | 支持。不是某一独立优化策略的性能结论。 |
| Eckman2023Diag | §2.1：固定预算、进展曲线与算法比较诊断。 | 本地 ID 005，指标/数据剖面/实验设计相关正文与图；[IJOC 原文](https://doi.org/10.1287/ijoc.2022.1261)。 | 支持轨迹和可比实验的写法。对本稿需固定推荐对象、统一评价次数并报告缺失覆盖，不能用终点插值替代真实轨迹。 |
| Emmerich2011 | §2.3/新点评分：EHVI 定义及可精确计算的双目标形式。 | [IEEE CEC 官方会议摘要](https://ewh.ieee.org/conf/cec/2011/program.pdf)；作者上传原论文的摘要/公式相关段落；作者 [Leiden 出版清单](https://liacs.leidenuniv.nl/~emmerichmtm/moda/proceedings.html)。 | 支持 EHVI 来源与精确积分思想。本稿具体条带公式、目标独立性和实现对应已交理论/源码审阅，不以题名替代公式核查。 |
| Eriksson2019 | §2.3：TuRBO 局部 GP 与全局资源分配。 | [作者预印本摘要](https://arxiv.org/abs/1910.01739)。 | 支持该概念。当前一般性描述不声称本项目逐字实现 TuRBO 全部机制。 |
| Eriksson2021 | §2.3/EC：SAAS 高维稀疏轴向子空间、HMC/NUTS 推断。 | [PMLR 原文](https://proceedings.mlr.press/v161/eriksson21a.html)，摘要和首节。 | 支持原生 SAAS。多目标标量化、约束处理和离散候选策略均须标适配；当前 EC 已作区分。 |
| ErikssonPoloczek2021 | §2.3/EC：SCBO 信赖域约束优化。 | [PMLR 原文与补充材料](https://proceedings.mlr.press/v130/eriksson21a.html)，摘要、初始方法与补充材料中的参数/条件。 | 支持约束局部搜索背景；其特定噪声/模型条件下的结论不外推为本稿物理机会约束保证。 |
| FanHu2018 | §2.1：连续 Lipschitz 目标的 promising-area search。 | 本地 ID 151，问题定义、方法、实验结构。 | 支持。已明确 continuous；不能因为名称有 stochastic promising area 就归入一般巨大离散域 GMRF 方法。 |
| Feliot2017 | §2.3：单/多目标约束 Bayesian optimization 的统一 domination/EHVI 视角。 | 本地 ID 167，摘要、问题设置、统一框架与 acquisition 相关部分。 | 支持。当前一并用于 EHVI 谱系合理；不能取代本稿自己的二项验证分析。 |
| Frazier2008 | §2.2：KG 的一步信息价值定义。 | 出版商原始摘要（`references/Frazier2008.json`），明确独立正态先验、已知采样方差及特定最优性情境。 | 支持信息价值背景。不能把本稿启发式复制分数称作此文证明的精确 KG。 |
| Frazier2009 | §2.2：相关正态信念的 KG。 | 出版商原始摘要（`references/Frazier2009.json`）。 | 支持 correlated belief 背景；与当前自适应 UK 重估不同。 |
| Gelbart2014 | §2.3：未知约束、可行性加权 improvement，以及二项成功概率约束。 | [作者原文](https://scholar.harvard.edu/files/hips/files/gelbart-constrained-uai-2014.pdf)，摘要、§1 示例、§2.4 binomial likelihood。 | 支持。原文已经处理物理成功概率，不能反向说该类方法“只有均值约束”。已在修订副本明确承认，核心定位改为连续异方差/结构共享与预算分配。 |
| Gramacy2016 | §2.3：GP/EI 与 augmented Lagrangian 结合处理黑箱约束。 | [出版商原始摘要](https://www.tandfonline.com/doi/full/10.1080/00401706.2015.1014065)。 | 支持；文中水文例及约束昂贵的动机清楚。不是对本稿概率约束校准的独立证据。 |
| GreenKolesarWhitt2007 | 引言与 ED 例：随时间变化的到达率和服务能力配置。 | 出版商原始摘要（`references/GreenKolesarWhitt2007.json`），非平稳排队与 modified offered load 的介绍。 | 支持动机与时间结构。已把引用移到 staffing/time-varying demand 语句，不声称该文提出本稿的 24 维双目标机会约束模拟器。 |
| GreenSoares2006 | 引言与 ED 例：急诊需求变化、人员配置和患者流。 | 出版商原始摘要（`references/GreenSoares2006.json`），医院排班实证与 Lag SIPP。 | 支持应用背景。该文实际医院结果不是本项目仿真器的校准数据，也不能据此声称本稿有真实医院外部验证。 |
| Gu2024 | §2.2：异方差交通仿真中的 adaptive replication。 | 本地 ID 054，摘要、引言和算法安排；NoisyDIRECT 分配与正确选择相关说明。 | 支持。已明确交通/连续优化背景，未归成离散 R&S 或已解决本稿全部模型。 |
| HongNelson2006 | §2.1：COMPASS 自适应邻域离散搜索。 | 本地 ID 090，问题模型、邻域定义及算法结构。 | 支持局部离散搜索定位；不声称它自动输出全局帕累托集。 |
| Huang2006 | §2.2：随机黑箱中的 sequential kriging/augmented EI。 | [Springer 原始摘要](https://link.springer.com/article/10.1007/s10898-005-2454-3)。页面列有 2012 erratum，本次未将其旧公式复制入本稿。 | 支持概念背景；若以后重用具体 AEI 公式须一并查勘误，当前综述不因此失效。 |
| Hunter2019 | 引言/综述：MOSO 的基本问题与研究范围。 | 本地 ID 078，摘要、引言及 Problem S：期望目标与期望约束。 | 支持一般 MOSO。它不直接支持把本稿物理越界概率写成一般 MOSO 标准约束。引文挂接已修正。 |
| Jalali2017 | §2.2：异方差强度/结构影响算法表现，需要认真分配重复评价。 | [出版社摘要、highlights 与引言](https://www.sciencedirect.com/science/article/pii/S037722171730070X)。 | 支持。原文还有不利结论：需要方差信息的方法未必显著更强；本稿不能只引用它来断言显式方差模型必然优越。当前句子没有此夸大。 |
| Kish1965 | §2.3/方差估计：不等权的有效样本量。 | Wiley 原始书籍目录/说明与原始书目；**未获得 1965 原书中目标公式的具体页**。 | 经典 attribution 可保留，但“逐页核实 Kish 原式”尚未完成。稿件可明确定义权重集中度 `(sum w)^2/sum w^2`，说明其是工作有效样本量，而不声称对当前异方差残差有精确自由度结论。无需重跑实验。 |
| Knowles2006 | §2.3/EC：ParEGO 的每次随机 scalarization。 | [作者主页与原稿链接](https://staff.cs.manchester.ac.uk/~jknowles/parego/)；[作者技术报告 §4](https://staff.cs.manchester.ac.uk/~jknowles/parego/ParEGO-TR3.pdf)，明确每次从离散权重集合均匀选取。技术报告为前身，题录仍引用正式 2006 论文。 | 支持随机标量化；本稿与 hetGP 组合并非原版 ParEGO，也已在 EC 定位为适配。 |
| LamZhang2025 | §2.2：分布约束下梯度估计和仿真优化。 | 本地 ID 008，概率单纯形/分布约束问题定义与方法结构。 | 支持。不能把 probability simplex constraint 翻译成物理机会约束；修订稿已分清。 |
| Lee2010 | §2.1/EC：MOCBA 分配以控制 Pareto/non-Pareto 误分类。 | [出版商原始摘要](https://www.tandfonline.com/doi/abs/10.1080/07408171003705367)。 | 支持有限设计集、渐近复制分配。当前 SK-EHVI-Rep 的空间选点与额外约束是项目适配，不是该文原样算法。 |
| Letham2019 | §2.3：带噪声观测和带噪约束的 EI/qMC。 | [作者原始预印本摘要](https://arxiv.org/abs/1706.07094)。 | 支持。现实 A/B 实验说明了方法目标；不是本稿工程模拟器的实证结果。 |
| Li2015 | §2.1：MO-COMPASS 扩展离散仿真局部搜索到多目标。 | 本地 ID 115，摘要、引言与算法。 | 支持；不应用“global metamodel indispensable”抹去这条无需全局 GP 的路线。 |
| Lu2020 | §2.2：SK 大规模预测的可扩展近似。 | 本地 ID 053，摘要、结构与实验。 | 支持可扩展 SK 背景。不能据此把本稿有限特征字典当作同一种近似。 |
| Massart1990 | §2.3/EC 量位数参考引理：独立同分布样本经验 CDF 的 DKW 界与 sharp constant。 | 出版商原始摘要（`references/Massart1990.json`）明确给出 `2 exp(-2 n epsilon^2)`；本稿引理的变换另由理论审阅。 | 支持独立样本参考。当前残差经过拟合、共享和自适应选择，不能因此获得无分布有限样本覆盖；本稿已集中说明。 |
| Negoescu2011 | §2.2/EC：大规模备选项、相关/线性信念的 KG 背景。 | [出版社摘要](https://pubsonline.informs.org/doi/10.1287/ijoc.1100.0417)；[作者原 EC](https://optimallearning.princeton.edu/Papers/Negoescu%20Frazier%20Powell_drug_discovery_JOC_August10_2010_online_supplement.pdf)的参数化例子；作者出版说明。 | 支持线性信念/相关学习背景；**不支持把 Tan 的 VEPM 直接归于 Negoescu**。本轮恢复单独 Anonymous2023Working 解决了这个谱系问题。 |
| Nelson2010 | §2.1：离散仿真优化综述、搜索与 R&S 的一般背景。 | [INFORMS 原始摘要](https://pubsonline.informs.org/doi/10.1287/educ.1100.0069)。 | 支持离散 O(v)S 背景；直接搜索、随机逼近与元模型的分类主要由并列的 Amaran2016 综述支撑。 |
| OsorioBierlaire2013 | §2.1：利用交通系统解析知识的 metamodel。 | 出版商原始摘要（`references/OsorioBierlaire2013.json`），解析排队与局部灵活模型相结合。 | 支持 analytical metamodel 定位；不能归为一般离散枚举 R&S。 |
| Pedrielli2020 | §2.2：eTSSO 改进两阶段搜索/分配，关注每轮复制数。 | [作者机构原始摘要](https://asu.elsevierpure.com/en/publications/an-extended-two-stage-sequential-optimization-approach-properties/)。 | 支持；原文专门指出预先固定每轮复制数影响性能，作为本稿新点/重复权衡动机合适。 |
| Picheny2013 | §2.2：有可调精度的随机模拟器，量位数 infill 和计算时间分配。 | [作者上传原稿摘要](https://www.researchgate.net/profile/David-Ginsbourger/publication/254331259_Quantile-Based_Optimization_of_Noisy_Computer_Experiments_With_Tunable_Precision/links/00b4951ad79fb39de5000000/Quantile-Based-Optimization-of-Noisy-Computer-Experiments-With-Tunable-Precision.pdf)。 | 支持噪声/精度调节背景。“quantile”是其 noisy acquisition 的设计，不能自动等同本稿物理机会尾量位数。 |
| Qu2015 | §2.2：未知相关性下 Bayesian value of information。 | 出版商原始摘要（`references/Qu2015.json`）及 [OR 页面](https://pubsonline.informs.org/doi/10.1287/opre.2015.1395)。 | 支持 Bayesian learning/VOI 背景。其政策和机会成本准则不同于本稿启发式复制分数；当前概括未宣称等同。 |
| Quan2013 | §2.2：异方差条件下 kriging + EI + OCBA 的两阶段预算分配。 | [出版商原始摘要](https://www.tandfonline.com/doi/abs/10.1080/0740817X.2012.706377)。 | 支持。是新点搜索与复制的近邻，综述保留合理。 |
| RojasGonzalezJalali2020 | §2.2/EC：SK、MEI 与 MOCBA 的多目标结合。 | [出版社原始引言与摘要](https://www.sciencedirect.com/science/article/abs/pii/S037722171931015X)。 | 支持。原方法用 MEI；本项目用 EHVI 的适配应叫 SK-EHVI-Rep 并解释差异，修订稿已保留该区分。 |
| RojasGonzalez2020 | §2.2：kriging-based noisy MOSO infill 的综述。 | [出版社摘要和分类/组织段落](https://www.sciencedirect.com/science/article/abs/pii/S0305054819303119)；[作者机构稿摘要](https://backoffice.biblio.ugent.be/download/01JVYCRGJBNA0JGQ76D1G2DFHN/01JVYE51GRHY69Y3Y7PB7VC1TS)。 | 支持。2019/2020 综述描述的是当时缺口，不能据此断言 2026 年仍无人解决任何异方差问题。当前仅引用综述范围。 |
| RojasGonzalez2025 | §2.1：SK 用于有限候选双目标 R&S。 | [作者接受稿](https://documentserver.uhasselt.be/bitstream/1942/45150/1/ejor_MORS_final%20accepted%20version.pdf)，摘要、问题定义及结论相关段落。 | 支持相关性与误纳/漏纳定位；不属于巨大域中的新点发现。 |
| Salemi2019 | 引言/§2.1：GMRF、complete EI、巨大离散域。 | 本地 ID 101 全文与实验图表；[OR 原文](https://doi.org/10.1287/opre.2018.1778)。 | 支持，第二篇最接近 OR 标的。它解决的搜索难点与本稿共享，但不直接给本稿异方差双目标物理约束完整解答。 |
| Scott2011 | §2.2：连续全局优化的 GP/KG 扩展。 | 出版商原始摘要（`references/Scott2011.json`）。 | 支持 KG 谱系；不能把本稿 approximate frontier relevance score 标成其全局最优策略。 |
| Semelhago2021 | 引言/§2.1：加速 GMRF 推断及每点复制数量仍需研究。 | 本地 ID 128，相关算法章节和结论 §8 原文。 | 支持；结论准确缺口是每次选中位置的复制数及其对后续搜索的影响，不应扩大成作者已定义/证明本稿具体跨模型新点—重复评分。 |
| Smyth2004 | §2.2/方差估计：经验贝叶斯方差 moderation 的启发。 | 出版商原始摘要（`references/Smyth2004.json`），残差方差后验缩减、增广自由度和 moderated t。 | 支持 moderation 思路。其线性模型方差后验不自动证明本稿跨点预测锚定、选择后权重和共轭近似有同样分布；稿件宜说 working adaptation。 |
| TayOsorio2024 | §2.1：面向高维连续交通仿真优化的专门采样机制。 | 本地 ID 057，摘要与基于系统结构的采样设计正文。 | 支持。修订后没有将其表述为一般巨大离散黑箱保证。 |
| Wan2021 | §2.3：针对高维 categorical/mixed variables 的局部优化与定制 kernel。 | [作者 Oxford 项目原始摘要](https://www.cs.ox.ac.uk/oatml/publications.html)中的对应论文条目；PMLR 题录、补充材料起始模型部分。 | 支持局部/全局与混合变量背景；不将其原始收敛保证移植给本稿。 |
| Wang2020 | §2.3：parallel Bayesian global optimization。 | 本地 ID 123，摘要与 acquisition/实验结构。 | 支持批量 global BO 方向。它是 single-objective parallel 方法，不应误写成原始 noisy multi-objective EHVI；修订句与 Daulton2021 分工清楚。 |
| WangNgHaskell2022 | §2.2：量位数优化与 sequential co-kriging。 | 本地 ID 066 及 EC 067，量位数问题与多层预测设计。 | 支持 risk-sensitive response 研究线；不是本稿 Gaussian 工作机会约束的证明。 |
| WuFrazier2016 | §2.2：并行 KG 的一步批量信息价值。 | [NeurIPS 原文](https://proceedings.neurips.cc/paper_files/paper/2016/file/18d10dc6e666eab6de9215ae5b3d54df-Paper.pdf)，摘要与引言。 | 支持 one-step batch KG 背景。当前程序的复制启发式仍需靠自己的实验，不能由该引用获得“KG 最优”标签。 |
| ZhangZhengLavaei2025 | §2.1：凸离散问题的随机定位、概率近优与样本复杂度。 | 本地 ID 148，问题假设、理论主线与数值结构。 | 支持。修订副本已加 convex discrete，避免把其保证描述成一般非凸巨大域的结果。 |
| Zheng2019 | §2.2：随机交通仿真的双目标效率/公平性优化。 | [出版社引言/摘要与组织段落](https://www.sciencedirect.com/science/article/pii/S019126151830403X)。 | 支持 stochastic biobjective 背景；没有 VEPM 归属依据，不能用它替代 Tan 未发表直接来源。 |
| Zheng2022 | §2.2：输入实施误差与参数扰动下 robust efficient biobjective 方法。 | [出版社摘要、引言、模型节摘录](https://www.sciencedirect.com/science/article/abs/pii/S0377221721007323)。 | 支持 robust simulation optimization 谱系；worst-case robustness 不等于异方差物理机会约束，也不直接来源于 VEPM。 |
| Anonymous2023Working | §2.3/EC：Tan 未发表线性信念与 VEPM 的直接来源。 | 原始 Word 解出全文段落 `literature/tan_original_paragraphs.txt`，尤其段落4/27/31及算法/方差模型相关段落，并与本地前身代码沿革对照。 | 支持直接谱系。POSLS-KG 是本项目对比较器的描述性标签，非 Tan 的已发表算法名称；已在主文首次出现处明确。匿名书目用于审稿，不能声称已发表。 |

## 3. 已据证据落实的最小文字修订

本轮仅在修订副本 Intro/Related 已授权范围内直接修改，原始稿件与计算结果未变：

1. 医疗文献仅支撑 staffing、patient delay 与 time-varying demand；本稿的双目标物理机会约束作为本稿问题陈述，去掉引文错误挂接。
2. Chen–Zhou 的 IMSE 均值响应面设计、Lam–Zhang 的分布约束、Gu 的异方差交通分配各自独立说明，避免把三者当作一种方法。
3. Gelbart 的二项概率建模被明确承认。本文的位置强调连续响应中的均值/方差分工、结构信息共享及有限预算的可行帕累托近似质量。
4. 连续 promising-area search 与凸离散定位分别说明；Semelhago 结论被收窄至原文实际指出的复制数决策问题。
5. Tan 原始稿重新单列为直接未发表前身；VEPM 全称遵循原稿，POSLS-KG 明示为本项目描述性标签。

这些修订改善的是归因和科学定位，不构成改变数据、修改评价标准或追求新的有利结果。

## 4. 阅读范围中尚不能冒充完成的部分

Kish1965 的目标公式具体页仍未取得；Adcock2022 与 Buhlmann2011 本次读了官方章节摘要/目录，没有逐章通读全书；部分算法只读了原始摘要与所引用概念相关段落。若论文保留的是当前概念性定位，这些证据范围与论述力度相称。若最终稿新增精确 theorem、优先权、公式逐字引用或“完全复现原方法”的断言，必须返回对应原文具体页，而不能用本表的“支持”替代。

当前真正需要按正文保持的条件主要是：固定模型下的 UK 恒等式；独立样本的 DKW 参考；稀疏估计辅助条件；比较器的明确适配。可以将这些条件集中在相应数学命题或实验说明处。它们不是每段重复自我否定的理由，也不要求增加新测试问题、N=1000 或新分支实验。

本表解决的是文献支持性和归因。核心公式与代码逐项一致性、轨迹数据完整性及统计结论另见本轮理论与证据审阅报告；不能将文献正确引用当成实验合并正确的替代证明。


## Kish 权重公式的补充核实

进一步读取 Park 与 Lee (2004), *Survey Methodology* 30(2), 183–193 的原始论文第187页公式(4.5)–(4.6)。该文明确指向 Kish (1965) §11.7，并给出不等权设计效应 n∑w²/(∑w)²；本稿 n_eff=(∑w)²/∑w² 对应 n 除以该量。该公式来源和代数关系因此有公开原始研究正文支持；Kish 原书具体页面本轮仍未直接取得，不伪称读到了。其在本稿中用作加权样本量的工作调整，不从调查抽样的等方差/权重条件自动推出自适应异方差回归的精确有效自由度。来源：[Park and Lee 原文，第187页](https://www150.statcan.gc.ca/n1/en/pub/12-001-x/2004002/article/7751-eng.pdf)。
