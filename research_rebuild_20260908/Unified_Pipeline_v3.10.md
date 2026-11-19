# 统一执行管线 v3.10：同数据回归信息消融

本文件仅为不可投稿的操作与复现档案。科技论文和电子补充材料使用Gaussian加权回归、置信椭球、机会约束、超体积与仿真预算等科学术语，不复制版本、审批、锁、指纹或流水线记录。

## 固定入口与当前目录

工作目录 `research_rebuild_20260908`，解释器 `D:/miniconda3/python.exe`。原始 `Final_Submission` 不变。原始响应只读目录为 `outputs/medium_budget_development`，本轮输出为 `outputs/regression_information_ablation`，当前整理输出为 `outputs/regression_information_summary_revised`；首版展示仅有一句覆盖水平措辞澄清，仍保留在 `outputs/regression_information_summary`。已有目录和历史交付包均不覆盖。

```text
D:/miniconda3/python.exe -X utf8 -m pytest tests research_v3/tests -q -p no:cacheprovider
D:/miniconda3/python.exe -X utf8 -m research_v3.run_regression_information prepare --output outputs/NEW_ANALYSIS_DIRECTORY
D:/miniconda3/python.exe -X utf8 reviews/audit_regression_information_output.py --mode prepared --source outputs/NEW_ANALYSIS_DIRECTORY --output reviews/NEW_PREPARATION_AUDIT.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_regression_information execute --output outputs/NEW_ANALYSIS_DIRECTORY
D:/miniconda3/python.exe -X utf8 reviews/audit_regression_information_output.py --mode full --source outputs/NEW_ANALYSIS_DIRECTORY --output reviews/NEW_OUTPUT_AUDIT.json
```

上方是显式重新分析的模板，不要求重跑已完成研究。入口不生成随机响应；更不能回到旧采样入口替换历史记录。改变统计方法或配置须保留现有输出，另建分析和相应范围说明。

## 准备和独立核查

1. 首先固定同数据开发分析协议、完整参数族、两匹配条件、N60/240/960、三个世界、64种子、四ρ及所有评价。明确移除五个已知斜率，保留截距/v范围；p6不得接收均值数组或旧43点安全集。
2. 审查WLS分布、p1的.975双侧均值覆盖（使用Student .9875右分位点）、p6 F和ν=N−p、方差上界以及椭球与截距区间支持函数。必要测试涵盖定向数值、空交集、切片/保守回退、精确HV、来源与配对。
3. 保存新代码/协议副本和摘要、旧文件摘要及必要输入副本。公开数据准备不解析响应；根任务此前60条格式预览另记。六套精确矩阵、全部预测方差因子、临界值和先验参照先保存。
4. 独立准备审查同时核对当前源文件、保存副本、旧原文件与旧输入副本，查p1/p6分离、六套秩和校准绑定。执行前重复校验所有这些绑定；变动时拒绝启动。原准备审计及其实际脚本副本保留，不用后来修订的审计脚本摘要追认原执行。

## 复用响应、推荐与评价

5. 一次顺序解析原7488条事件，核对192条路径的世界/seed身份、预留/完成对应、原始hex浮点、固定无重复顺序及旧方法/预算身份。每条完整路径960个响应，两新条件共享，不乘方法数计算调用成本。
6. 两个模型各自按原响应更新WLS区间统计。每到预定预算，为3125个设计保存完整向上取整风险网格、接受集、容量三最优推荐、系数/方差区间、分支及耗时。空参数交集保留空网格和弃权原因，不能删去该记录。
7. 一条路径的两模型×三预算六条推荐全部持久保存后才进入真值评价。评价只采用完全分类且严格正的精确H₀，完整保留错误推荐、空推荐及全部四ρ。推断接口不接收真实世界参数。
8. 192条路径完成后汇总1152行、18个模型/世界/预算条件、36个模型配对和48个相邻预算配对。单元二项区间命名并解释为同开发数据的普通未调整参考区间。零新增仿真、零独立确认单独列示。
9. 异常时保存failure、上下文及已完整交付的路径读取数，拒绝覆盖和自动重跑。若原日志在路径中途损坏，交付路径计数不含未完路径中已解析的部分，须另审计真实读取；不能把该失败字段称精确I/O调用数。正常完成时184320条完整读取精确核对。

## 完整复核、表达与交付

10. 独立重新读取原响应核全部WLS系数/SSE、推荐与评价；核全部可用风险网格、精确整数接受判定和组合HV。清楚区别精确有理核查、90/180位数值对照与生产定向算术证明。合法保守回退不应误报为错误；未定审计项须显式保留，不能把部分比较称全量通过。
11. 只读整理器 `audit/summarize_regression_information.py` 核完整结果与来源，输出18条件全表、四ρ、模型配对、全部72个预算配对（含24个60→960补充描述性配对）和标准PNG/PDF科学图。新增配对不增加样本数；不选择性展示最好条件。
12. 检查图的单位、分母、普通未调整区间说明、专业术语和布局；目检PNG，并检查PDF文字边界。将结果与限制写入进展和研究方案，保持旧材料。原主文/EC仅在有明确科学内容需要时更新，内部项目语言不进入投稿叙事。
13. `audit/validate_regression_information_delivery.py` 链式核对既往文件、新结果、604项测试、独审及图文来源。最后用 `build_delivery.py --output deliverables/NEW_ARCHIVE.zip` 创建新包，逐项校验全部档案摘要；不覆盖旧包。

本轮进展以 `Progress_20260909_RegressionInformation.md` 为准。完整结果后确定的下一项是当前六系数族中的联合均值—方差似然推断，同数据、同预算比较；先验证有限样本枢轴和完整域最不利分位数的可计算性，再另写协议和实现，不能将理论候选视为已执行。当前不启动独立确认、重新抽样、外部发布或投稿。
