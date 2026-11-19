# 主文、电子补充材料与不可投稿审计档案映射

日期：2026-09-08。本文件是内部写作与证据管理说明，不进入主文或 Electronic Companion。它落实用户本轮要求：主文和电子补充材料采用仿真优化、多目标优化、机会约束、贝叶斯优化、离散优化与异方差建模的专业表述；项目版本号、资格阶段、锁、指纹、门槛、流水线、审批和证书记录只留复现审计档案。

## 1. 投稿类型影响证明的放置

主任务于本轮核查 [Operations Research 官方投稿指南](https://pubsonline.informs.org/page/opre/submission-guidelines)。以下按该次核查制定，实际提交前仍复核官网：

| 稿件类型 | 主文/补充长度与证明安排 |
|---|---|
| Regular Article | 主文不超过 30 页（参考文献不计）；EC 不超过主文长度。理解论文所必需的附录放主文；EC 是可选、非理解核心论证的必要前提。可放完整技术推导及额外实验，但不能把关键论证全部移走造成主文不可独立理解 |
| Focused Technical Article | 主文不超过 20 页；EC 仅用于代码和实验材料，不能承载 proofs。拟走该类型时，全部必要证明必须在主文页数内完成 |

官方格式核查还包括 11 pt、1.5 倍行距、1 inch 页边距、摘要不超过 200 词、Introduction 不放方程，以及 soft double-anonymous review。本文当前更适合按 Regular Article 组织研究；这不是提前判定可以投稿，科学增量与证据仍需完成。

## 2. ZIP 材料不是可整体上传的电子补充

| 输入文件 | 科学内容如何使用 | 必须留在内部档案的部分 |
|---|---|---|
| `OR_ConstrainedBiObjectives_深度复核与重构路线_20260908.md` | 问题诊断转为有证据的适用条件、失败机制或局限；只保留与最终方法直接相关者 | 审查时间、Git 对应、步骤顺序、运行授权及编辑式意见 |
| `Research_Plan_v2.0.md` | 选取最终实现的问题定义、概率空间、结构族、推荐目标、比较方案；改写为完成式 Methods | 预期但未完成研究、排期、路线候选与版本变化 |
| `Unified_Pipeline_v2.0.md` | 只提炼科学实验设计：共同预算、独立实例、配对、消融、计算误差评价 | 全部阶段名、推进条件、文件流程和审批机制；不改名后塞进 EC |
| `Theory_Notes_v2.0.md` | 经复证并与最终算法对应的命题、完整证明与条件；按下表选择 | T1–T8 的内部状态号、证明完成状态、N1–N3 研发目标以及数值核查流水记录 |
| `References_v2.0.md` | 从一手来源提取准确 BibTeX；相关工作段落讨论任务、观测模型、可重复性和保证差异 | 查阅范围、访问失败、Git 检查记录、创新检查清单和 Cxx/Rxx 内部编号 |
| `checks/` 与 `history/` | 有科学必要时把显式数学反例改写成 Example；算法误差实验重新生成规范表图 | 脚本退出、hash、原始审计 JSON、历史补丁、旧结论版本，不作为论文结果直接导入 |

## 3. Theory Notes 的逐项取舍

| 条目 | 适用情况与建议位置 | 不可写成的主张 |
|---|---|---|
| T1 可逆基变换 | Methods 中解释坐标变换；必要时附短推导；通常引用/一句说明足够 | 正交化创造新的统计信息；旋转后同样 L1 惩罚模型仍等价 |
| T2 coherence/Gershgorin | 结构字典诊断或 Regular EC 的基本辅助引理；注明仅充分条件 | 实测几个支持即可证明全局 RIP/RE；M>n 全列正交 |
| T3 稀疏均值界 | 仅当最终估计器实际是相应 Lasso、满足可预测次高斯噪声/偏差界/RE 时使用；核心条件正文，技术细节 Regular EC | 该界自动涵盖联合非凸位置—尺度估计、平方残差、选后区间或所有未观测点 |
| T4 Gaussian Fisher 分块 | Methods 的模型与信息设计推导；涉及局部 Fisher 策略时应正文解释；可放完整导数在 Regular EC | Fisher 正交令有限样本均值污染消失；高斯与 logit 两种不同参数化矩阵常数可直接比较优劣 |
| T5 预测似然比与同时覆盖 | 若最终方法确实实现完整有限候选族，核心定理、真模型覆盖、规范化可预测密度和概率下界方向放正文；短证明可正文完成 | 有限粒子集合近似为全连续族有效置信集合；可自适应预测即允许事后删掉未排除模型；任意失配下安全 |
| T6 机会裕度/CDF 误差传递 | 正文解释物理违约概率 alpha 与统计失效概率 delta；若是辅助界放 Regular EC。二值化的信息损失可解释连续/事件对照 | 经验 RMSE 等于同时误差带；连续模型有限样本必定优于事件模型 |
| T7 终端组合效用分解 | 若有限容量推荐为论文核心，正文保留可行集合限制、候选遗漏、目标预测与求解误差四类项；完整面积论证可在 Regular EC | 只降低预测误差就必然降低总体决策损失；所有弃权也算决策成功 |
| T8 单次容量的信息下界 | 若构造新的、与机会约束 Pareto 推荐有关的替代集合及算法分析，可正文展开；否则作为标准 change-of-measure 工具简引 | “no-repeat + KL”本身是首次发现；允许任意弃权也必须满足识别下界；松弛权重自动给可执行最优策略 |
| N1–N3 | 内部研究任务；论文 Discussion 可客观说明尚未解决的外延，不罗列未证 theorem | 已有高维连续认证算法、最优复杂度或普遍决策更容易 |

T1–T8 多数是标准结果的具体推导。论文应明确引用其来源，不以编号多、证明多作为理论贡献。若真正新颖性只来自有限模型参考实现而没有非平凡理论/方法改进，须调整研究定位，而非扩大贡献措辞。

## 4. 一手文献如何进入论证

1. **研究空缺与直接邻近工作（正文）**：HARMONICA、BOCS、COMBO、Sparse Linear Bandits with Blocking Constraints、multi-output linear Pareto identification、constrained Pareto identification 和 SPEED。比较维度是终端识别/累积收益、固定/未知机会约束、连续输出/事件反馈、同点可重复性、结构已知程度以及置信保证。不能只说它们“没有本项目全部特征”便断言存在足够新颖性。
2. **统计模型和理论工具（相关章节与参考文献）**：Lasso/RE、稀疏可加模型、稀疏点值恢复、HIPPO、GLD/SPCE、Universal Inference 与 confidence sequences。明确适用条件，不把参考定理直接搬到自适应异方差拟合。
3. **工程与外部实现（实验节）**：SUMO/RESCO、相应工程评价来源、BoTorch、SimOpt。论文描述实际实现的数学/统计选择；软件及数据精确版本放复现档案。SAN 的截止期机会约束是本项目改造，不能称原 SAN-2 本来就是该约束。
4. 本地 `Final_Submission/references.bib` 只作旧书目来源。新稿建立仅包含实际引用文献的书目，逐项核对题名、作者、年份、正式出处和 DOI；不能把 ZIP 中 C01–C22 列表整段复制为新稿 References。

## 5. 历史成果到新稿的证据分流

| 历史材料/事实 | 主文 | 科学 EC | 不可投稿的审计档案 |
|---|---|---|---|
| 正确问题定义、完整离散设计、一次轨迹 | 改写并清楚定义 | 必要详细设定 | 输入路径和实现身份 |
| 193 个旧稿数值可追溯 | 不代表新稿有效，不进入新主表 | 仅在确实研究历史对照且全部条件一致时重算 | `results/audit/manuscript_table_audit.*` 原记录 |
| 原 GPR–KG/VEPM、B2J、专家失败 | 只在直接解释最终方法局限时简述，保留所有相关正负指标 | 若科学问题确有必要，可规范报告完整负结果；不得称确认性优势 | 旧协议、冻结与修正记录、primary/reproduction 源树 |
| B3 极小 EVSI 代数 | 可作实现含义示例，不作优化优势 | 高精度误差与不连续决策积分研究 | 运行资格、hash、row seals |
| 最新 30 单元校准 | 不能支持新方法摘要/贡献/性能主表 | 仅与新研究结论直接相关时报告完整失效范围 | 正式 summary/postmortem、失败分类及取证 |
| 44 维旧交通结果 | 不挪作精确 RESCO 主结果 | 若未来科学上需要，明确本地相位变体并与新研究同协议重新评估 | 原场景 hash、来源比对、旧稿与旧结果 |
| 新增有限参考系统 | 满足科学问题时作机制结果，范围明确 | 具体模型表、额外模拟和敏感性 | 源码版本、资格测试、审计日志 |
| 高维/工程新算法 | 完整证据产生后才能写完成式结论 | 外部评估及稳健性细节 | 算力账、调度、部署和所有内部过程记录 |

`B2J_FRESH_CALIBRATION_SUBMISSION_DISPOSITION_20260824.md` 原建议把若干 audit/protocol 直接装入 reviewer bundle，并不意味着它们应进入 EC；按本轮用户要求它们留独立复现档案。公开代码/数据档案与论文 EC 是不同交付物，不能混为同一 PDF。

## 6. 科技论文术语替换表

| 内部表达 | 科学表述（仅在描述对应科学对象时） |
|---|---|
| pass gate / 通过资格阶段 | 直接陈述结论及证据，如“在独立实例上的概率误差降低”或“未达到预设最小效应” |
| approval / authorize / permission | 从论文删除；科学必要时写“实验设计预先指定……” |
| lock / seal / fingerprint | 从论文删除；改述实际共享的预算、初始化、随机数或数据划分，不介绍锁定动作 |
| pipeline / stage / runner | sequential sampling procedure / experimental design / computational implementation；不保留阶段编号 |
| certificate record / audit passed | 同时置信覆盖结论或数值误差结果本身；审计合格不成为科学论据 |
| one-call / exact-key | one stochastic simulation replication per distinct discrete design；完整输入身份细节仅需一次定义 |
| mature / sleeping / startup | 只有最终算法保留其科学机制时，定义 eligibility、activation、initial estimation；避免沿用历史内部名称 |
| truth oracle ceiling | diagnostic using known conditional means/variances/probabilities；除非证明最优性，不称 performance upper bound |
| sigma-RMSE / guarded-margin | root mean squared error of the conditional standard deviation / error in the estimated chance-constraint margin，并写清计算域 |
| final qualification / milestone | scientific conclusion / independent evaluation；不表述项目进度 |

特别注意 `gate` 可能出现在纯物理系统名称，`threshold` 是机会约束阈值的正规术语，`pipeline` 可能是研究对象本身。清理时判断语义，不能机械全字删除或破坏数学术语。本研究中的科学阈值以 `chance-constraint threshold`、`nominal violation probability`、`confidence level` 等准确表达；“门槛/版本门”等内部管理叙事全部删除。

## 7. 当前应交付什么

保留历史 TeX/PDF 原件；新建科学叙事和证据结构，不向旧稿拼接最近的统计数值。眼下可编写正式的问题设定、参考系统方法与已经复证的基础命题，并明确实验尚处机制研究范围。摘要中的优越性、主性能表、工程效果和最终结论等待独立证据，不放占位数据或未来时态的“已证明”。

提交前逐个科学主张追溯到理论条件或实验数据；论文和 EC 只包含必要的科学内容。版本、参数选择历史、失败补丁、执行审批、技术核查与复现来源留在独立审计档案。本映射文件本身也属于该档案。
