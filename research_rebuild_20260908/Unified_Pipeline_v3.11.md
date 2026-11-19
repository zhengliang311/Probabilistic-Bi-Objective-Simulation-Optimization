# 统一执行管线 v3.11：同数据联合似然推断

本文件仅为不可投稿的操作与复现档案。承接 v3.10 的单一下一项，保留全部既往输出，原始项目及科学主文/EC不变。

## 执行入口

工作目录 `research_rebuild_20260908`，解释器 `D:/miniconda3/python.exe`。当前输出 `outputs/regression_joint_likelihood_serial`，当前图表与全表整理 `outputs/regression_joint_likelihood_summary_revised`。首版整理保留于 `outputs/regression_joint_likelihood_summary`，仅因第二张图纵轴标签长度而作排版修订，数据与报告不变。最初三进程尝试在创建Windows通信管道时被拒绝，零任务、零推荐的失败及准备文件保留于 `outputs/regression_joint_likelihood`；不覆盖该目录。旧充分统计来源 `outputs/regression_information_ablation`，原始响应来源 `outputs/medium_budget_development`。已存在的输出不得覆盖。

```text
D:/miniconda3/python.exe -X utf8 -m pytest tests research_v3/tests -q -p no:cacheprovider
D:/miniconda3/python.exe -X utf8 -m research_v3.run_regression_lr prepare --output outputs/NEW_LR_ANALYSIS
D:/miniconda3/python.exe -X utf8 reviews/audit_regression_lr_output.py --mode prepared --expected-workers 1 --source outputs/NEW_LR_ANALYSIS --output reviews/NEW_LR_PREPARATION.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_regression_lr execute --output outputs/NEW_LR_ANALYSIS
D:/miniconda3/python.exe -X utf8 reviews/audit_regression_lr_output.py --mode full --expected-workers 1 --source outputs/NEW_LR_ANALYSIS --output reviews/NEW_LR_OUTPUT_AUDIT.json
```

命令是另行明确重新分析时的模板，不要求重跑已完成结果。入口不调用随机数发生器，不解析原始响应数值、不重新拟合，也不产生替代路径。

## 准备与数值依据

1. 固定唯一 p6 新方法、旧 p6 基线、三个世界、64条路径、N60/240/960、四ρ、.95有限样本校准、最大12次评价、1e−8优化误差和1e−12风险格。当前单进程部署是零推断启动失败后的环境适配，不依赖方法性能，其他数值资源不变。
2. 审查精确有限样本枢轴、闭式CDF、两根及端点包络、截距切片凹性、导数包络、全域切线与有效可行点下界。必要测试包括非binary64方差端点、负风险、空参数集合、数值弃权、缺失下界、未达精度和来源破坏。
3. 先保存协议及新源码，再计算三个与观察值无关的校准，之后才提取旧576组已审计统计。绑定旧结果、逐推荐、保存事件、独立全量WLS核查及原始事件字节摘要。不得以中点替代已保存区间。
4. 保存公共模型、三个精确矩阵/全域预测因子、统计输入、旧基线与独立评价资料。准备审查只复核来源链及区间保真，不重新解析原始响应。执行前再核全部输入及当前/保存源码；任何变化拒绝启动。

## 推断、评价与完整保留

5. 每条路径三个预算分别顺序进入纯计算函数，仅接公共模型、矩阵、校准与统计区间。按预算顺序保存风险整数、有效下界、误差、支持点精确恢复信息、接受集合、推荐与耗时，三个推荐全保存后才读取该路径真值评价。下一路径不预取。
6. 全3125设计求最不利分位数的可靠上端；不把优化器成功、局部解或网格最大值当成保证。未达目标误差保留有效上界，不能删除或追加资源；若该有效上界非正仍可接受。W含零与已证参数集合空分别弃权记录。
7. 全部576条新推荐与576条旧推荐比较。保存192路径、18条件、四ρ、36方法配对与48相邻预算配对，明确普通未调整二项区间的开发数据角色。统计输入计数不冒充新仿真；原始字节摘要读取不冒充零I/O。
8. 发生异常保留失败上下文及已安排/已返回任务计数，不自动重投、不覆盖、不采样。单进程以每路径三个预算先计入安排数，未实际调用的剩余预算不冒充已完成推断。环境适配须保留旧失败、具体修改和重新独审，在新输出目录执行；不得替换原失败为成功记录。

## 审查、结果表达与交付

9. 独立脚本核准备来源、576统计绑定、三套校准和公开矩阵，后审核全部新风险上/下界依据、精确接受/HV、评价与完整配对。独立高精度复算核对所有保存点、导数及交点切线的全域包络构造；合成正确性测试另含独立优化参照，正式后审不额外运行180万个优化器，也不称第二套定向算术证明。审计脚本如在前审后修订，保留前审时实际执行源码。
10. 新只读整理器核全部结果，输出全表、四ρ、全部配对、错荐/空集/数值状态、上界差异和科学PNG/PDF。禁止按最好世界挑图；不预设LR域包含旧域，不将联合几何和联合校准的效果拆成未经识别的单因素结论。
11. 目检PNG，核PDF文本边界与科学词语，独立核关键结果解读和下一项决策。原ZIP理论及文献按新模型假设重新对应；科学推导进入论文时单独转写，内部记录不进入主文/EC。
12. 更新研究方案、进展、当前入口及交付验证，链式保留上轮文件和交付包。全部核对完成后用 `build_delivery.py --output deliverables/NEW_ARCHIVE.zip` 建新档案，逐文件摘要复核，不覆盖旧包。

本轮已完成576个新推荐及全量后审，具体运行成本、18个未达精度但不影响推荐的条目和解释限制以 `Progress_20260909_JointLikelihood.md` 为准。下一次执行按 `reviews/regression_sampling_design_candidate.md` 先实施六行公共采样设计信息诊断：只读取公开特征、尺度和认证过的旧顺序；预先保存唯一新贪心规则，再精确构造960个不重复键、核六套矩阵和全域预测因子，独立重新枚举核查。当前只规定这一任务，尚未生成新序列，不能跳到新响应模拟或把信息改善写为质量改善。开发分析通过不等于完整OR投稿通过。
