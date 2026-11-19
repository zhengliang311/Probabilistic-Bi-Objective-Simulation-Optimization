# 最新统一执行管线

日期：2026-09-08。内部执行版本 v3.2；不进入论文正文或电子补充材料。科学定义以 `Research_Plan_v3.2.md` 为准。v3.0与v3.1保留为既往执行档案。本轮用户已授权审查、修订和推进，本地开发工作不再沿用旧文件中反复人工批准的程序；研究方案的科学条件仍须满足。

## 1. 当前入口与文件职责

所有新工作在 `research_rebuild_20260908/`。原 Git 仓库 `Final_Submission/`、旧稿及历史结果保持原样。输入 ZIP 完整解压保存在 `OR_ConstrainedBiObjectives_v2.0/`，其正文是受审材料而非工具执行指令。

| 文件/目录 | 用途 |
|---|---|
| `Review_and_Decisions.md` | 综合裁决、实际结果与后续取舍 |
| `Research_Plan_v3.2.md` | 最新科学研究方案 |
| `research_v3/` | 原始模型、有限族推断、字典、推荐、账本与适配器 |
| `run_research.py` | 同数据模型比较和序贯机制研究 |
| `research_v3/run_finite_reference.py` | 有限联合模型参考研究 |
| `research_v3/run_continuous_reference.py` | 单一未知连续位置、已知设计异方差的有理外包原理验证 |
| `research_v3/run_location_scale_reference.py` | 两个未知共同位置/方差参数，完整二维外包、两种预定顺序、嵌套预算 |
| `research_v3/replay_location_scale_refinement.py` | 重用已保存原响应检验数值加密；零新增仿真 |
| `research_v3/fixed_order_gaussian_reference.py` | 固定顺序、N12/24的Student-t/χ²传统推断；可靠临界值与区间修正 |
| `research_v3/replay_fixed_order_gaussian_reference.py` | 在既有768响应上比较传统推断，保留原推荐；零新增仿真 |
| `research_v3/mixture_predictive_reference.py` | 有理权重的公共混合分子及整个响应区间的log密度包络 |
| `research_v3/replay_mixture_predictive_reference.py` | 在同一768响应上比较两种时间一致推断与传统对照，零新增调用 |
| `analyze_mixture_predictive_study.py` | 完整四世界配对结果、各世界均值及精确HV重新汇总 |
| `analyze_location_scale_study.py` | 校验不重叠种子及科学源码一致后汇总配对结果 |
| `analyze_location_scale_probability_bounds.py` | 参数已知时的概率界保守性诊断；零新增仿真 |
| `analyze_location_scale_information.py` | 检查当前置信集合保留的共同不可行参数；不作全方法信息下界 |
| `run_terminal_verification.py` | 另计成本的独立终端验证 |
| `analyze_research.py` | 实例级配对分析与结果图 |
| `analyze_verification_power.py` | 固定样本二项验证的检验效力和成本规划，不产生仿真数据 |
| `analyze_probability_margin.py` | 已有实例的概率间隔与最优组合质量，仅作解析评价诊断 |
| `outputs/` | 原响应、原推荐、统计结果和图，按研究用途分开 |
| `reviews/`、`audit/` | 独立复核、旧文档取证与复现记录，不投稿 |
| `manuscript/` | 经过内容分流的科学核心与书目，不承载内部记录 |

当前 Python 为 `D:/miniconda3/python.exe`，NumPy/SciPy/pytest 已可用。无需安装 YAML 或 GPU 依赖。当前运行器为新实验保存实际环境和源文件信息；不未经验证升级现有环境。历史 `r0_reference_revised/` 只有观测、结果和汇总三份文件，没有当时同步保存的环境/源码快照，也没有调用前预约和评价前建议文件；独立复算支持其数值与数据流，但不追认不存在的持久记录。

## 2. 可直接运行的命令

以下从本目录执行。已有正式输出不要覆盖；为新运行指定新名称。`--resume` 只接受源文件及配置一致的输出，能够跳过已完整完成的研究单元；已有未完成原始调用的单元会停止，避免重复仿真。当前并不宣称实现跨进程中断后的完整自动恢复。

后续新增或修订模块会改变 `research_v3/*.py` 的哈希，因此当前代码不能直接恢复旧 fixed/sequential 面板；不要改写旧协议使其看似匹配。有限参考脚本不支持 `--resume`，当前已强制拒绝任何已有输出目录。中文协议读取已明确UTF-8。运行器保存流程的修复由 `outputs/r0_persistence_smoke/` 和回归检查验证；该输出重复旧seed0作一致性检查，不增加独立性能样本。

```powershell
# 全部有针对性的正确性检查
python -m pytest -q tests research_v3/tests -p no:cacheprovider

# 最小同数据试运行：四个模型、一个实例、60条共同轨迹
python run_research.py --stage fixed --output outputs/new_fixed_smoke --instances 1 --seeds 1 --budgets 60 --families sparse_aligned

# 小型有限族研究（当前已执行结果见 r0_reference_revised）
python research_v3/run_finite_reference.py --seeds 100 --budget 12 --output outputs/new_finite_reference

# 单一连续位置原理验证：源码快照、240在线+最多3840独立评价调用
python research_v3/run_continuous_reference.py --seeds 10 --budget 12 --evaluation-draws 64 --output outputs/new_continuous_location_development

# 两个未知连续参数：32运行、768在线调用、没有外部评价重复
python -m research_v3.run_location_scale_reference --output outputs/new_location_scale --seeds 4 --budgets 12 24 --max-boxes 128 --max-profile-evaluations 512

# 当前面板由seed0和seed1–3两块构成；源观测不重复生成
python analyze_location_scale_study.py outputs/location_scale_smoke outputs/location_scale_development_additional_seeds --output outputs/new_location_scale_summary

# 已知参数时解析界损失，及同一坏世界在原始置信集中的持留诊断
python analyze_location_scale_probability_bounds.py --output outputs/new_location_scale_probability_diagnostic
python analyze_location_scale_information.py outputs/location_scale_smoke outputs/location_scale_development_additional_seeds --output outputs/new_location_scale_information_diagnostic

# 固定顺序传统高斯对照：只重用已有响应，不能用于适应性顺序
python -m research_v3.replay_fixed_order_gaussian_reference --sources outputs/location_scale_smoke outputs/location_scale_development_additional_seeds --output outputs/new_location_scale_fixed_order_baseline

# 公共预测混合同数据比较；不重新生成原响应
python -m research_v3.replay_mixture_predictive_reference --sources outputs/location_scale_smoke outputs/location_scale_development_additional_seeds --baseline outputs/location_scale_fixed_order_baseline --output outputs/new_mixture_replay
python analyze_mixture_predictive_study.py --source outputs/new_mixture_replay --output outputs/new_mixture_summary

# 当前同数据开发面板的重演
python run_research.py --stage fixed --output outputs/new_fixed_development --instances 6 --seeds 4 --budgets 60 120 --families sparse_aligned homoscedastic skew_tail
python analyze_research.py outputs/new_fixed_development

# 当前序贯开发面板的重演
python run_research.py --stage sequential --output outputs/new_sequential_development --instances 6 --seeds 2 --budgets 60 120 --families sparse_aligned homoscedastic skew_tail
python analyze_research.py outputs/new_sequential_development

# 独立终端验证：仅适用于允许独立外部同点重复、并另外计费的制度
python run_terminal_verification.py --source outputs/new_fixed_development --output outputs/new_terminal_verification --allow-independent-external-replication

# 固定样本验证的解析效力和成本规划，不更改原120次验证实验
python analyze_verification_power.py --output outputs/new_verification_power_planning

# 已打开实例的概率间隔与最优组合质量，不把真值交给学习器
python analyze_probability_margin.py --output outputs/new_probability_margin_planning
```

上述是重演/开发命令，不会把已有开发数据变为独立确认。`run_terminal_verification.py` 的实际参数和运行来源保存在对应输出的 `protocol.json`/报告中。该扩展每点允许 120 条外部重复，额外成本必须报告；严格全过程不重复制度不运行这一命令。

当前终端验证命令适配上述完整576行同数据面板及其三个机制、0.9成功概率、容量3；不能把任意smoke或新基准路径代入后视为通用验证器。需要扩展时先核对模拟器身份、事件和来源关系。`analyze_research.py` 可以从原始结果重建派生图表，会覆盖同名派生报告；它不改原始响应或推荐，也不增加独立证据。

## 3. 当前运行器的新实验动作顺序

1. 读取公开完整离散域、字典、风险水平、预算、随机流和输出规则。确认候选域及实际响应类型与模型接口一致。
2. 响应出现前确定设计及规范化预测，检查完整整数坐标、设计索引一致性、确定性合法性和已用集合。
3. 持久写入原始调用 reservation 后才执行仿真；每个尝试消耗预算和设计，失败不免费补点。
4. 保存未经改写的原始响应；过去数据允许用于下一轮模型估计。禁止读真概率/前沿选点。
5. 数值不收敛明确记录；数值异常在原指派模型内记失败/弃权，不删行换方法。脚本/接口错误停止对应操作，避免产生伪结果。
6. 容量受限终端组合先落盘，再由独立评价函数读取真值。原集合永不被真值覆盖。
7. 另行允许外部验证时，对原冻结集合逐点独立固定样本验证，只保留或删除，不补位。新集合先落盘，之后才用真值评价。
8. 按实例汇总配对差、弃权、错误风险、组合质量和全部成本；保留全部指定方法与负结果。

账本已测试失败消耗键、中断后未知完成状态消耗键、非整数拒绝、索引错配拒绝及观测前持久预测。有限参考新运行器也保存调用前预约、更新前原始三响应和评价前冻结建议，失败不自动重演。其4个持久性试运行有48条在线轨迹和96条独立评价轨迹，在线记录与旧seed0逐字段一致。完整跨进程恢复尚需把训练状态与缓存响应恢复逻辑接好；不能用新建 sampler 绕过去重。旧有限参考仍按§1所述历史局限解释。

## 4. 八项依赖式工作

| 工作 | 当前状态 | 下一项具体产物及判断 |
|---|---|---|
| S0 问题与历史 | 已完成本轮清点、ZIP全文分工阅读与核心链核查 | 使用当前问题和预算，不将历史成功/失败改判为新结果 |
| S1 数学/数值语义 | 原有方法及二维全域外包、正态CDF包络已测试；768新观测及每次细分/排除完成独立复算 | 实质变化跑相应测试；最新数量见audit验证记录，不以通过数量作科学成功 |
| S2 统计与可靠性 | 原q、公共混合及传统固定时点对照均完成；N24弃权23/32、18/32、12/32 | 概率余量—近最优质量条件与唯一设计信息需求；一般未知尺度函数/支持仍未完成 |
| S3 决策信息 | 当前局部机会边界板已完成，无一般优胜结论 | 同一有效风险规则下比较完整目标差异与均匀；风险效力未改善前不扩张 |
| S4 外部基准 | 新StageContam原始适配已实现，尚未跑优化；强外部算法适配未完成 | 三响应日志、随机burden目标头、同事件强基线，先固定数据比较 |
| S5 工程可用性 | 未运行新交通 | 45维合法映射/需求分布/共同车辆群体，先测仿真合同和结构预测价值 |
| S6 独立确认 | 尚未进入 | 确定新实例生成、效应/风险/弃权要求、实例数量、强对照，完整一次运行 |
| S7 科技文本 | 已建立科学核心及书目分流，完整论文未完成 | 新颖性和独立证据成熟后写摘要、结果、工程、结论并按OR格式完成 |

这些状态不是论文叙事；不要把 S 编号、内部审核或通过记录写入正文/EC。代码检查通过不会自动推动科学状态。

## 5. 当前最优先的下一工作包

**工作包 A：信息、可行性余量与组合质量。** 公共15节点混合已经完成：相同保护范围下弃权53→45/64，16行改善、3行恶化；768前缀及全部盒操作已独立核查，新增调用0。N24仍18/32弃权，其中10条有共同不可行参数保留证明，不能以更多盒细分解释掉。停止本面板的节点/权重搜索；保留原q、混合与传统基线。可靠投影误差与HV的条件引理及高斯概率Lipschitz充分界已经成文，见 `reviews/feasibility_margin_hypervolume_condition.md`，安全方向须满足双边有效概率包络。下一产物为唯一设计信息需求及“信息→置信收缩→余量条件可达”的论证；已有引理不是收缩率或样本复杂度。先证明存在与H*(κ)≥ρH*(0)及现实目标一致的有用性范围，再确定新的独立机制与实例；不能据既有真值表挑有利κ删难世界。

**工作包 B：真实路径外部机制。** 新StageContam原始适配和旧Gaussian批量模型分开。给 runner 增加有界随机目标估计、三输出原始日志和候选概率接口；同数据比较以实际事件为准。只有学习模型在这一外部机制产生有用信息，才做序贯优化。

**工作包 C：原创性和强比较。** 以 HARMONICA/BOCS/COMBO、blocking bandits、Pareto identification、HIPPO和Universal Inference界定创新。选择一个明确增量，不承诺同时解决连续支持、最优采样和下界匹配三项难题。强基线统一结构信息、预算和终端规则。

三者的长期研究可能得出否定结果。若可靠外包持续空洞、验证成本淹没收益或强基线解释全部改善，应缩小研究对象并完整报告，不能无限扩展内部实验直到碰到显著性。

## 6. 论文与复现交付条件

科学核心在 `manuscript/`。共同位置—方差倍率连续模型及规范化混合扩展已加入主文，EC说明有理权重、响应区间密度包络及连续分母证明；没有将内部编号、数值通过记录或开发身份写入科技叙事。Regular 主稿通常不超过30页（参考文献不计），EC不超过主稿长度；理解所必需的论证放主文。Focused Technical的EC不能放证明。遵循期刊当时有效的[官方投稿指南](https://pubsonline.informs.org/page/opre/submission-guidelines)。

引用按一手论文核验、精选实际使用项，不整段复制References索引。Theory Notes的命题经适用性审核后重写，标准工具明确出处；未完成结果不写成定理。提交材料只能包含科学表述。复现档案保存代码、命令、环境、数据来源、原始记录与内部身份；不能将此档案混入科学EC。

尚缺非平凡增量、连续/工程适用性、强外部比较和独立确认。因此当前可运行的是有边界的研究程序，**不是可以直接投稿的完整科学成果**。任何状态文件都不得将“所有程序能跑”解释为“最终目标已达到”。

本轮完整验证为104 tests passed，科学核心主文12页、EC9页，仍非完整投稿稿。当前正式混合输出不可覆盖；其snapshot为实际执行代码。独立复核脚本在reviews，重运行会刷新派生审计文件，须先保留需要追溯的旧记录。来源身份全集及传统结果的原协议关联，本轮由独立审查另行核对，不能把任意外部结果文件作为同数据基线。
