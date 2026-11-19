# 统一执行管线 v3.18：矩积分与分支切换验证

内部复现文件。工作目录 research_rebuild_20260908；解释器 D:/miniconda3/python.exe；新输出 outputs/moment_switch_quantile_feasibility。

1. 逐文件核对上一轮验收记录、原始 ZIP、最近交付包和投稿仓库，旧响应仅作字节摘要。
2. 固定 [研究方案](Research_Plan_v3.18.md) 与 [数值方案](reviews/moment_switch_quantile_protocol.md)，新增实现和审查文件，旧代码与结果保留。
3. 独立复核带符号 M/J、可靠二阶余项、锚定分支切换、正部矩、导数极值、尾与原子失败处理；进行必要局部测试和完整现有回归测试。源证据齐备后才正式执行。
4. 按 p1、p2 顺序各执行一次；每例五个 c 共享准备时间在内的 120 秒和 65536 当前计算叶。不在两个正式计时任务期间运行全量审计，保留所有超时及失败记录。
5. 两例结束后独立核对全部节点、矩和惩罚、树及来源。旧七项完整高精度参考仅复用，三项未完成不补算。
6. 报告全部十项概率、精度、成本与分支诊断，区分同一盒的旧界/矩界/惩罚和不同自适应分割的最终精度比较，独立核展示及图形。
7. 根据实际结果确定下一项研究任务，更新进展与入口，核对历史和主文/EC未变；创建新交付包并逐文件读回核验。

执行入口稳定后追加真实命令和结果。当前新正式积分尚未运行。


## 实际完成结果与下一任务

前述尚未执行为当时记录。p1 用 1.248285 秒和 65 个计算叶，最大内部宽 9.81309423e-05，五项均达标；p2 用 120.036869 秒和 1423 个计算叶，最大内部宽 0.000294594723，其中3/5项达到精度，但未达到五项共同精度目标。 完整回归1031项、2974节点独审与32行展示检查通过。详见 [实际进展](Progress_20260910_MomentSwitchQuantile.md)。

下一项采用已审 [研究候选](reviews/moment_switch_quantile_next_candidate.md)，尚未正式执行；不预设性能或精度成功，主文/EC及原域结果保持原样。


## 实际入口命令

以下记录实际用途；各正式输出拒绝覆盖，不应直接重跑既有积分。

```powershell
D:/miniconda3/python.exe -X utf8 audit/run_moment_switch_quantile_tests.py
D:/miniconda3/python.exe -X utf8 -m research_v3.run_moment_switch_quantile
D:/miniconda3/python.exe -X utf8 reviews/audit_moment_switch_quantile.py --mode full --source outputs/moment_switch_quantile_feasibility --output reviews/moment_switch_quantile_output_independent_audit.json
D:/miniconda3/python.exe -X utf8 audit/summarize_moment_switch_quantile.py
D:/miniconda3/python.exe -X utf8 reviews/check_moment_switch_quantile_report.py
D:/miniconda3/python.exe -X utf8 audit/finalize_moment_switch_quantile_documents.py
D:/miniconda3/python.exe -X utf8 audit/validate_moment_switch_quantile_delivery.py
D:/miniconda3/python.exe -X utf8 build_delivery.py --output deliverables/OR_Research_Continuation_MomentSwitchQuantile_20260910.zip
```
