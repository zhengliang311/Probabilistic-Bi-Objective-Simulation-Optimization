# 统一执行管线：概率余量条件与可靠三态验证

2026-09-09，内部执行版本v3.5。科学方案为 `Research_Plan_v3.5.md`，进展为 `Progress_20260909_MarginCondition.md`。本文件为不可投稿的研究与复现档案；v3.4及更早方案、规格、源码快照和输出保留。

## 1. 当前完成状态与执行决定

本轮完成余量组合成功充分命题、对应可靠验证器，以及固定N12/24/32的三个矩形事件族上确界。独立复核原四世界、六个预定kappa的24行精确超体积与全部并列组合，未读取旧响应或生成新样本。根代理实际全套228 passed in 36.41s，其中本轮35项测试6.07s；测试对象是输入边界、条件推断和实现正确性，不是性能确认。

三个事件上确界向上九位分别为0.880002388、0.906607669、0.914056324，均严格小于0.95。这只限制当前矩形充分事件族，不能解释为实际算法成功上界，也不能替换既有信息上界。没有外部eta时继续理论，不自行定义易通过的成功需求。

当前不开展q_star、z_star、kappa或原世界的参数扫描，不缩域、不改调用制度、不启动新的稀疏或交通优化。下一项仅证明一个保留曲线覆盖下边界的条件事件及其包含关系；证明及可靠接口规格完成前没有该新事件的积分研究。

## 2. 环境和文件接口

在 `research_rebuild_20260908/` 下执行。当前解释器 `D:/miniconda3/python.exe`，Python 3.13.12，依赖见 `requirements.txt`，本机无需升级。新解析运行只写工作区内不存在的输出目录，不能覆盖已保存结果。

| 文件/目录 | 内容和使用边界 |
|---|---|
| `research_v3/location_scale_problem.py` | 原32个离散设计、确定目标、公开m/s、完整theta/v域；本轮未改 |
| `research_v3/attainment_distributions.py` | 已有可靠Student/chi-square分布和单终点临界值，支持nu=11/23/31；本轮未改 |
| `research_v3/fixed_look_attainment_decision.py` | 已有固定终点规则、公开裁剪、空交集弃权、保守解析接受与精确容量三推荐 |
| `reviews/margin_sufficient_success_theorem.md` | 余量组合的条件证明、假设、矩形事件限制和信息相容范围 |
| `research_v3/margin_sufficient_condition.py` | 离线参数点的可靠joint组合验证器；不消费响应、学习器或文件 |
| `reviews/margin_condition_verification_specification.md` | 本轮执行前规格；原文件和已运行快照保持不变 |
| `research_v3/tests/test_margin_sufficient_condition.py` | 35项边界、非法输入、组合交集和结果语义测试 |
| `research_v3/analyze_margin_condition_limits.py` | 固定三个事件上确界的解析计算，先保存来源与协议，不扫描辅助阈值 |
| `outputs/margin_condition_limits_diagnostic/` | 三条结果、常数包络、q_star上限256的附加包络、源快照和报告 |
| `reviews/margin_success_rectangular_cap_exact_check.json` | 不依赖CDF扫描的纯有理小于0.95证据 |
| `reviews/margin_existing_sources_check_20260909.json` | 24行原余量几何、全部最优并列、旧构造/信息H0与来源链的独立复核 |
| `reviews/margin_sufficient_condition_implementation_review.md`、`reviews/margin_condition_core_read_review.md` | 接口与独立源码审查 |
| `reviews/margin_condition_limits_independent_review.md`、`reviews/margin_condition_limits_independent_audit.json` | 三条上限、临界值、端点运算、六个来源及保存范围的独立核查 |
| `reviews/margin_condition_manuscript_numeric_check.json` | 科学核心公式、三态、数字、局部引用与末次纯措辞改动核查 |
| `reviews/curved_margin_event_next_task.md` | 下一项待证明的单一曲线事件；无新积分结果 |

原四世界×N12/24/32×四rho和非空的60条完整构造、54个唯一积分及两个独立审计继续见 `Unified_Pipeline_v3.4.md`。192条旧数据质量界与Gaussian信息容量见v3.3，公共混合与更早模块见v3.2。历史记录和当时有限范围不追认成新成果。

## 3. 可执行的本轮复现

检查本轮验证器或完整已有实现：

```powershell
python -m pytest -q research_v3/tests/test_margin_sufficient_condition.py -p no:cacheprovider
python -m pytest -q tests research_v3/tests -p no:cacheprovider
```

两条测试命令可分别按需要运行，前者不是全部228项。根代理已实际完成本轮两类测试；没有新变化或失败时无需重复运行。

将三个固定解析事件上确界重演到新目录：

```powershell
python -m research_v3.analyze_margin_condition_limits --output outputs/new_margin_condition_limits
```

该命令要求新目录位于当前研究工作区且不存在。它保存参与源码/证明/规格的快照及协议后计算三条固定结果；不读取响应，不运行候选验证器面板，不新增原始调用。当前正式结果为 `outputs/margin_condition_limits_diagnostic/`，不能省略参数后再次写入同一目录。

固定余量表的独立审计已保存。其脚本 `reviews/audit_margin_existing_sources.py` 使用固定新审计文件名并拒绝覆盖，不应当作带任意输出参数的通用CLI；本轮直接引用已保存的24行精确记录和对应来源摘要。它没有新增CDF包络，旧可靠分类证据仍单独在 `audit/location_scale_margin_quality_check.json`。

## 4. 验证器的调用合同和输出判读

调用接口：

```python
check_margin_condition(
    means, standard_deviations, objectives,
    source_parameter=source_parameter,
    domain=domain,
    sampling_keys=sampling_keys,
    rho=rho, kappa=kappa, eta=None,
    q_star=q_star, z_star=z_star, capacity=3,
)
```

这是接口示意，未填入任何新候选阈值或源参数面板。输入使用Fraction、整数或可精确解析的有理字符串；不能把浮点数当作精确声明。固定采样键唯一且N为12/24/32，源参数须在公开完整域，0<rho≤1、0<kappa<0.1、c<q_star≤256、z_star>−t√(c/nu)。源参数只用于验证充分条件，不向实际采样与终端决策泄露。

调用者须声明理想Gaussian条件分布、独立创新、完整采样顺序与响应无关以及预定固定N。验证器不读取响应，也不验证这些统计假设。每N采用位置、方差各1/40的单侧误差，只有该固定终点的总错误至多0.05；三个N不是联合95%事件，规则不支持任意停止。

逐点同时检验真概率余量和 `Phi(A/s_x+B)≤0.9+kappa`。可靠下集合包含两个条件均已证实的设计；可靠上集合包含两个条件均未被否定的设计。两者各精确计算容量约束超体积，以所有组合形成包络，不能仅检验显示用的某个最优代表。

| 输出 | 含义和后续动作 |
|---|---|
| `proven_satisfied` | joint下端质量为正且达到rho倍原最优质量上端，可发布该点的矩形事件概率下端为安全成功下界 |
| `proven_not_satisfied` | joint上端低于rho倍正的原最优质量下端，否定当前候选充分条件；不否定其他组合阈值、真实算法或一般可达到性 |
| `undetermined` | 可靠包络不能决定，保留未定；不把数值未知当作统计失败或通过 |
| `relative_reference_undefined` | 原H0上端为0，相对正质量命题不适用；不以空组合发布正相对保证 |
| eta为None | `not_specified`，可以报告条件概率或已证几何后的成功下界，不宣称应用要求达到 |

事件概率和几何状态分开。无几何证明时无条件安全成功下界为0，条件概率字段只能连同其明确的几何假设解释。给定eta后还须另看概率下端是否达标；某候选上端低于eta只排除这个候选充分事件。输入不合法则明确拒绝，不能补成有利数值。

## 5. 必须保留的边界和负结果

概率要求beta=0.9、失败概率delta=0.05、质量rho、余量kappa、成功要求eta与数值精度各自独立。完整原域的安全保证不等于在全域高成功，当前充分命题仅覆盖确实满足条件的点。候选余量与接受的joint集合可以比单纯余量集合小；24行H*(kappa)记录本身不能证明成功条件。

原四世界、六kappa均保留，包括kappa=0基准、困难世界空余量集合、零超体积和全部并列。矩形事件上确界即使忽略接受条件也小于0.95；不得为此搜索阈值追求无法达到的证明结果。其数值上端属于事件族，已有完整曲线积分的成功下界可以超过它，二者没有矛盾。

32原运行的768实际调用、64嵌套行、三方法同数据结果仍为历史开发证据；本轮没有读取这些响应，更没有新增N32响应。解析计算、来源审计、测试与绘图都不增加独立样本量。

## 6. 下一项已界定，尚待证明和执行

按 `reviews/curved_margin_event_next_task.md` 只证明同一余量组合S的曲线充分事件。令s_S为S内最小公开尺度、z_kappa为精确余量分位，拟研究

`u_S(q)=√T s_S z_kappa−(t/√nu+√T s_S z_plus/√c)√q`，

`ell(q)=−t√(q/nu)`，`q_max=c(z_kappa/z_plus)²`，

及从c到q_max的 `[Phi(u_S(q))−Phi(ell(q))]_+` 对chi-square_nu密度积分。

交付必须证明覆盖、公开裁剪不破坏包含和接受、正质量几何与完整域安全，且只使用未裁剪上端的保守条件；不计入裁剪收益。精确z_kappa下需证明所有对同一S有效的矩形均被包含；包含不自动证明严格改善。若实现用可靠分位下端z_minus，u与q_max同步替换，直接包含范围只限于同一z_minus已证的矩形，不能冒称覆盖所有仅用精确分位成立的矩形。

z_minus≤z_plus、空余量组合、H0未定义、几何未证或可靠积分未收敛均不能凭单独正积分发布正成功保证。若继续采用256分布接口，超出部分的尾质量与上下误差必须另行可靠处理。理论及接口审查通过后再定义有限数值规格；当前不运行新积分，不扩域、不选有利阈值、不生成新实例。

同模型、预算、容量、rho和调用制度的既有信息上界仍是相容性检查。外部eta缺失不阻断这项理论，亦不允许虚构一个工程成功标准。

## 7. 稿件与交付核查

本轮全套实际228项通过；科学核心的新理论和限制已完成八步编译，主文20页、EC19页，全部退出码0，无Overfull、未解析引用或LaTeX/natbib警告。39页均已重新渲染并由根代理逐页目检，新命题、可靠条件、上限表与证明及其相邻完整表另经原尺寸检查，无裁切、重叠或缺字符。视觉及交付记录由 `audit/update_margin_condition_validation.py` 汇集到本轮审计档案。没有新仿真确认，仍是科学核心稿而非完整OR投稿稿。

主文保留理解所需核心证明，额外推导和数值细节放科学EC。内部版本、锁、指纹、门槛、流水线与审批不进入二者。理论非原创工具按一手来源归属；旧稀疏非凸性、一般随机双目标、独立对照和工程适配未完成问题继续保留，不由本轮条件验证器代替。
