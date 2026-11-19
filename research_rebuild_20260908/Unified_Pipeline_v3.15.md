# 统一执行管线 v3.15：N3125全域预算比较

内部复现操作文件，不进入主文或电子补充材料。工作目录research_rebuild_20260908，解释器D:/miniconda3/python.exe，新输出目录outputs/full_domain_budget_performance。

1. 核上一轮3552文件、用户原附件、前轮归档和原投稿git状态。保留hash读取与响应数值解析的区别，保存保护预检查。
2. 固定[研究方案](Research_Plan_v3.15.md)及[详细方案](reviews/full_domain_budget_protocol.md)，完成新N3125数学分支、精确配对统计及数据隔离/失败留档测试。旧源码与结果保持不变。
3. 执行prepare：重建三视图精确矩阵，沿用N960校准，生成N3125可靠临界区间，保存全部输入、源快照及成本。校准失败保留成本和可用trace，零新观测，不自动重试。
4. 独立prepared审查核原来源、矩阵及9375个公共方向量、全校准轨迹与高精度直接卷积。通过后分别启动三个world进程，各顺序执行64次新重复。
5. 每次先预留3125键再逐键生成新响应并保存；独立计算三个统计和推荐后才评价。各world计算体上限14400秒，失败留档而不替换身份。并行独立审查可在完整重复保存后读取新raw并逐项验证。
6. 所有world完成后collect，严格核576个固定身份及全部成本。独立full审查核全部600000响应、576个WLS/SSE、1800000风险项、推荐、解析评价及9条件/24配对/6主要检验。不得将部分面板当完整结果。
7. 根据全部结果写报告、图形与下一项科学判断，更新计划和入口；再次核旧文件及投稿材料未变，生成新归档并逐文件检验。

```text
D:/miniconda3/python.exe -X utf8 -m pytest tests research_v3/tests -q -p no:cacheprovider
D:/miniconda3/python.exe -X utf8 -m research_v3.run_full_domain_budget_performance --mode prepare --output outputs/full_domain_budget_performance
D:/miniconda3/python.exe -X utf8 reviews/audit_full_domain_budget.py --mode prepared --source outputs/full_domain_budget_performance --output reviews/full_domain_budget_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_full_domain_budget_performance --mode execute-world --output outputs/full_domain_budget_performance --world-index 0 --pre-audit reviews/full_domain_budget_pre_execution_audit.json
```

world-index 1、2分别使用同命令，其余输入不变。所有输出均拒绝覆盖。上述为新观测前固定步骤。

## 实际校准与运行入口

完整回归测试971项通过，用时139.08秒。正式prepare一次成功，用时8.7638333秒，其中新校准3.4784455秒。N3125临界区间为[922931/65536,1845863/131072]，宽度1/131072；上端约14.0828170776，其可靠CDF下端大于.95。搜索24次CDF请求、端点记录2次请求；24次实际核计算、2次缓存命中。

独立prepared审查22.3896136秒通过：3份精确矩阵、9375个方向量、两个嵌套Gram恒等式及24个90位直接卷积CDF。此时新增响应仍为0。随后已分别启动三个world和三个独立流审查进程；完整实验结果待完成后追加。

流式审查命令（world及目录按0、1、2对应替换）和最终汇总命令：

```text
D:/miniconda3/python.exe -X utf8 reviews/audit_full_domain_budget.py --mode stream --source outputs/full_domain_budget_performance --pre-audit reviews/full_domain_budget_pre_execution_audit.json --world 0 --cache-directory reviews/full_domain_budget_stream/world0_cache --output reviews/full_domain_budget_stream/world0.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_full_domain_budget_performance --mode collect --output outputs/full_domain_budget_performance
D:/miniconda3/python.exe -X utf8 reviews/audit_full_domain_budget.py --mode full --source outputs/full_domain_budget_performance --pre-audit reviews/full_domain_budget_pre_execution_audit.json --world-audits reviews/full_domain_budget_stream/world0.json reviews/full_domain_budget_stream/world1.json reviews/full_domain_budget_stream/world2.json --output reviews/full_domain_budget_output_independent_audit.json
```

## 完整执行记录

三个world均64次完成、各200000响应和192推荐，collect一次成功。总600000响应、576推荐、968640统计更新、1800000风险项。全量独审未定0；保留一次不安全推荐与另一记录中的一个未达精度候选。完整生产跨度1406.822270秒，独审最终绑定1.532310秒仅是末阶段成本，全部流式数值审查耗时另见[实际进展](Progress_20260910_FullDomainBudget.md)。

报告及独立数值检查分别一次执行成功，用时13.987491和10.465569秒；3面板图形已目检。

```text
D:/miniconda3/python.exe -X utf8 audit/summarize_full_domain_budget.py
D:/miniconda3/python.exe -B -X utf8 reviews/check_full_domain_budget_report.py
D:/miniconda3/python.exe -X utf8 audit/validate_full_domain_budget_delivery.py
```

本轮完成后唯一后续入口为[方向性共同分位数上界候选](reviews/full_domain_budget_next_study_candidate.md)：先做数学与小型公开合成几何可靠计算原理验证，明确p=1/2的范数与残差自由度、固定z上端、概率尾部和子盒预算。保留未收敛；未证明可靠校准之前不运行真实3125域性能比较。该下一研究尚未执行，不得再次运行本轮execute-world补抽或替换身份。
