# 统一执行管线：信息、置信外包与组合质量

2026-09-08，内部执行版本v3.3。科学方案为 `Research_Plan_v3.3.md`；本轮进展为 `Progress_20260908_InformationQuality.md`。v3.2及更早文件保留，以下规定当前可执行入口、成本、已完成工作和下一项未实施工作。内部编号和执行记录不进入主文或科学EC。

## 1. 当前执行决定

192条条件质量界与实际32设计问题的12条非空信息界、48条质量信息界已完成，新增仿真、外部评价及独立确认样本均为零。192条是三方法对32条运行、两个嵌套预算的再分析；972条KL容量是解析计算，不是972次实验。

最难世界在采完全部32个不同设计后，统一安全算法的非空率仍至多0.495862226，严格小于1/2；rho=0.8、0.9、1的质量成功率上界均为0.186904798。当前不运行新的混合节点/权重搜索、扩大盒预算面板或交通优化。下一项是原问题不变的**固定终点推断可达到性解析诊断**；其具体规则已写入方案第6节，尚未实现或运行。

## 2. 工作区、环境和关键接口

从本目录 `research_rebuild_20260908/` 执行。当前数值Python为 `D:/miniconda3/python.exe`，依赖见 `requirements.txt`；现环境已能运行全部144项测试，无需为重演升级或重装。新运行只能写新输出目录，不覆盖正式结果或源快照。

| 路径 | 可执行内容与范围 |
|---|---|
| `research_v3/location_scale_problem.py` | 32设计、公开m/s/目标与完整参数域；环境响应与真值评价分开 |
| `research_v3/location_scale_reference.py` | 两个连续未知参数的有理统计量、完整盒并集、可靠排除与概率下界 |
| `research_v3/mixture_predictive_reference.py` | 已声明2^48有理质量的15节点预测混合；不改变完整连续参数域 |
| `research_v3/fixed_order_gaussian_reference.py` | 原固定顺序N12/24、四事件各1/80的传统对照 |
| `research_v3/continuous_quality_bounds.py` | 原外包的H_U、实际建议安全性、regret及相对质量充分条件 |
| `research_v3/replay_continuous_quality_bounds.py` | 三方法192条已保存建议的质量再分析，不重放响应 |
| `research_v3/gaussian_information_capacity.py` | 原始Gaussian KL top-N容量、可靠二项KL反演与必要信息 |
| `research_v3/analyze_gaussian_information_capacity.py` | 固定四世界、9×9备择、三个N、四个rho的公开模型解析诊断 |
| `reviews/audit_information_quality_outputs.py` | 独立公开公式、5489组合有理穷举、原外包及质量结果核查 |
| `reviews/audit_gaussian_information_capacity_outputs.py` | 不导入生产数学的全量KL、概率、组合与逆根复核 |
| `reviews/information_quality_study_specification.md` | 本轮规格及追加事件解释的真实时序 |
| `outputs/continuous_quality_diagnostic/` | 192条质量记录、原来源、执行事件、评价及汇总 |
| `outputs/gaussian_information_capacity_diagnostic/` | 85点、972容量、12+48条信息界及精确端点 |
| `manuscript/`、`outputs/pdf_core/` | 科学核心和编译预览，不是完整待投稿稿 |

原模块仍可调用：有限族、单位置、稀疏位置—尺度、事件模型、局部采样及独立验证的入口和完整重演命令保留在 `Unified_Pipeline_v3.2.md` 第1—3节。它们是已有研究程序，不因本轮版本变化自动进入新随机实验或工程确认。

## 3. 可直接重演的零仿真命令

这些命令不会生成独立性能样本。输出名称均为新的示例目录；执行前确认该名称不存在。数值/审计脚本不会替代源模型的正确性假设。

```powershell
# 全部针对性正确性检查；本轮实际已通过144项
& 'D:/miniconda3/python.exe' -m pytest -q tests research_v3/tests -p no:cacheprovider

# 原q、混合、传统各64条建议；先保存全部H_U/质量界，再读旧真值
& 'D:/miniconda3/python.exe' -m research_v3.replay_continuous_quality_bounds --original-sources outputs/location_scale_smoke outputs/location_scale_development_additional_seeds --mixture-source outputs/location_scale_mixture_predictive_replay --baseline-source outputs/location_scale_fixed_order_baseline --output outputs/new_continuous_quality_diagnostic

# 独立精确组合穷举和来源/时序核查
& 'D:/miniconda3/python.exe' reviews/audit_information_quality_outputs.py outputs/new_continuous_quality_diagnostic/quality_records.json --output reviews/new_quality_independent_check.json

# 公开完整模型下固定9×9备择信息诊断；不读取旧响应
& 'D:/miniconda3/python.exe' -m research_v3.analyze_gaussian_information_capacity --output outputs/new_gaussian_information_capacity

# 全量独立信息界复核；该审计输出也使用新文件名
& 'D:/miniconda3/python.exe' reviews/audit_gaussian_information_capacity_outputs.py outputs/new_gaussian_information_capacity --output reviews/new_information_independent_check.json
```

现有信息报告已单独改为向上九位展示，记录见 `audit/information_report_presentation_correction.json`；分析JSON和初始源快照未改。原生成脚本保留其执行时的普通四舍五入展示，所以新重演报告的小数不能直接用作严格“≤”端点。正式比较读取JSON的精确有理上端；需要文字上界时向上舍入并另外记录展示变更，不能改写分析结果。

上述两个主诊断明确拒绝已存在的输出目录。独立审计输出也使用新名称，不以重跑覆盖已复核记录。旧源文件发生变更时不得修改旧协议强使摘要匹配；跨进程自动恢复尚非完整功能，不能靠新建模拟器绕开设计去重。

## 4. 本轮质量诊断的完整动作顺序

1. 核查两块原数据来源不重叠、三方法的公开参数和N12/24一致、每条完整标识及原建议摘要匹配；同一运行的两个预算是前缀关系，三方法使用相同响应前缀。
2. 仅读协议、推荐文件、实际终端外包及执行来源，不读取含真值的结果表。前置保存数值源码、环境及当时研究规格。
3. 从实际完整盒并集提取低theta/低v角，保存去重与支配删除；CDF未定点纳入H_U，以精确容量三组合求解。
4. 独立复核当前建议在整个外包的安全性，再给质量界；空外包、数值未定、零H_U及不安全未证不能输出伪保证。rho固定0.5、0.8、0.9、1；H_U只算一次，不按rho重选建议。
5. 逐条持久保存192个质量记录，再保存统一质量汇总及事件。只有这之后读取两块原真值，诊断H_U/相对界/加性界是否失效。
6. 完整保留覆盖失败、弃权和全部rho行；按方法、原顺序和预算各16行汇总，不能把结果行当独立试验。推荐不能被真值过滤后的集合覆盖。

已执行记录的195个事件符合“192个逐条保存→统一保存→两个旧真值读取”的顺序。规格第8节是在质量运行启动后补充的信息事件解释；原质量快照保持，当前规格明确说明此时序，不追认成质量执行前新增协议。信息诊断采用其自己的实际快照和摘要。

## 5. 信息诊断的完整动作顺序

1. 固定公开32设计、完整参数域、四原世界、N12/24/32和四个rho；不读任何原响应决定候选。
2. 在公共域9×9原坐标等距网格及四个原世界计算可靠概率区间、可行集和精确容量三超体积包络；固定共同全不可行角点。
3. 计算source到alternative方向的Gaussian KL：按公开s²递增取top-N，精确多项式加可靠对数。允许合法随机动作和停止；前提仍是原始调用总数至多N、每点最多一次。
4. 对每个rho，只有严格`H1_U<rho H0_L`才纳入候选；事件是同一个纯几何HV条件。所有合格候选的容量上端取最小，按候选索引破并列；不是按观察表现挑见证。
5. 二项KL反演只用容量上端；只有KL可靠下端超过容量上端才收缩概率上端。未定时保留当前上端，上界1或无见证不删行。
6. 保存85点、972条容量、12个共同事件、48条质量界、全部候选和最终有理端点；随后独立复算。N32仅为解析全设计容量，不生成缺失的N32响应。

信息必要条件与现有置信集合的松弛分别报告。前者通过不等于方法可达到，后者很宽不等于信息论下界很强；不能用CI直径、Fisher信息或预测评分代替任务所需的完整反馈信息。

## 6. 下一工作包：预先定义的可达到性差距诊断

本节是下一项拟议规格，目前没有对应已实现脚本或新结果，不能从现有命令推断已经运行。详尽数学定义见 `Research_Plan_v3.3.md` 第6节。

| 依赖步骤 | 有界实施内容 | 交付及停止判断 |
|---|---|---|
| A1 固定参照算法 | 原32设计、原完整域；公开精度顺序；每个N独立固定终点，位置/方差各1/40，公开上端裁剪、空交集弃权 | 写独立规格及参数，不改旧两时点1/80对照；保证范围必须分开 |
| A2 可靠临界值和几何 | nu=11/23/31的t/chi-square及可靠固定有理z_plus；接受条件和b_h均用同一z_plus，非空另用b_NE；H0不确定时目标取其上端 | 验证分位点方向、容量三值、裁剪及空域；不能将精确分位点积分套到旧有限CDF接受器 |
| A3 成功下界 | 以独立Z和Q积分“覆盖且HV≥rho H0”事件；Q上限256，每行最多4096区间，总误差目标1e−6 | 尾质量对下端计0但计入上端误差；b_h跨theta_max时包住有限/+∞分支；未收敛不宣告达标 |
| A4 必要与充分比较 | 原四世界×三预算×四rho全48行，加12条非空事件；配对已保存KL上界 | 分开积分事件[I_L,I_U]与实际成功包络[L=I_L,U=KL上端]；输出U−L，L>U先查错，不筛选有利行 |
| A5 条件与新问题类 | 联合已有固定kappa质量代价、唯一设计容量和应用需求 | 先给概率余量/质量/辨识条件及无解范围，再拟新实例协议；无依据不缩域删世界 |

部分数值计算即使给出有效下端，也必须保留其剩余误差和未收敛状态，不将小的正数当成研究目标达到。新单终点参照和旧两预算对照的错误分配不同，比较不是纯粹的算法改进实验。全过程零新增仿真，不追加数据、变混合权重或改变信息见证网格。

这些是科学依赖，不是要求用户重新批准的内部审批流程。本轮暂不启动该新工作包；它将作为下一次独立有界实施的明确输入。

## 7. 新仿真、外部机制和工程扩展的合同

后续真正新仿真实验仍遵循：公开完整设计/事件/预算先确定；新响应前确定动作和规范化预测；持久记录调用预约后仿真；失败消耗键及预算；原始响应落盘；新建议先保存，真值后评价。新增验证若用于改变输出，其反馈必须计入对应信息和成本预算。仅冻结后供报告使用的独立评价不回流学习。

Strict无重复与独立外部重复验证分别报告。现有 `run_terminal_verification.py` 只适配原完整576行面板，不是任意新机制的通用验证器；每原建议120条额外调用，不能把这种扩展称为全过程N次调用。

未知稀疏尺度/支持、完整随机双目标策略、StageContam三响应接口与强外部基线、交通45维合法映射和随机需求仍有未完成工作。只有先明确新问题类的有用性范围，才运行相应新开发及独立确认；同一实例换种子不是机制隔离的确认。旧运行命令见v3.2，保留为重演，不列为本轮默认续跑任务。

## 8. 复核、科技文本与交付

本轮实际全套测试144 passed in 9.15s；质量192条完整核查和信息85点/972容量/60条界的独立复算均通过。科学核心八步编译成功，主文15页、EC13页，根代理已渲染并目检全部28页，无未解析引用、裁切或重叠；依据归入 `audit/`。当前PDF含完整质量及信息核心证明和全部解析比较表，仍不等于完整论文或独立确认完成。

主文、EC和书目采用仿真优化、多目标优化、离散机会约束、异方差建模及序贯推断的专业表述。标准工具明确一手来源；理解所需证明主文保留，额外推导/数值细节进EC，不把原ZIP整包当科学EC。原版本、执行记录、源身份和内部检查仅保留复现档案。投稿格式及当前文献适用性按 `reviews/manuscript_evidence_map.md` 与根代理最新一手核查执行。

完成本轮交付前，核对最新入口、源码与实际快照、每项调用成本、原始/派生文件关系及纸稿范围；更新实际验证记录后再生成新的交付ZIP。旧包、旧版本和旧分析JSON不覆盖。源码更新导致旧恢复校验失败时，使用新输出重演，不修改旧协议。不能把144项测试通过或PDF编译成功写成最终科研目标已经实现。
