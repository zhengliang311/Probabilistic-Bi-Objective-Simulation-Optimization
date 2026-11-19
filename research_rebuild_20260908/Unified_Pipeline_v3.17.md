# 统一执行管线 v3.17：活动分支二阶积分验证

内部复现文件。工作目录research_rebuild_20260908，解释器D:/miniconda3/python.exe，新输出outputs/second_order_quantile_feasibility。

1. 完整性核对5662个已有文件、最近交付和原ZIP、原投稿Git，保存保护预检查；旧响应仅字节摘要，不进入新数值计算。
2. 固定[研究方案](Research_Plan_v3.17.md)和[数值方案](reviews/second_order_quantile_protocol.md)，新增二阶核与独立输出审计；旧代码原样保留。完成导数、分支、折叠、尾与失败边界的数学源审查和合成测试。
3. 源及前置证据绑定后，按p1、p2顺序各正式运行一次。每几何五个c共享120秒/65536叶，c0重新可靠构造但必须等于原固定值；不重跑旧积分。失败和时间退出完整留档。
4. 两例都结束后进行完整独立审查，避免审计CPU成本改变生产计时。仅对照旧七项完整高精度参考，旧三项参考未完成状态保留，不补算。
5. 生成全部十项新旧概率、精度/成本/活动分支及回退诊断，独立核报告及图形。依据完整结果确定下一具体研究任务，不用单项覆盖可证替代精度判断。
6. 更新进展及入口，核历史与主文/EC未变，生成新交付并逐文件验证。所有版本与执行记录只留复现档案。

新增接口稳定后追加命令。此时正式新积分尚未执行，主文/EC和原3125设计性能结果保持原样。


## 实际完成记录与可复现入口

上述“尚未执行”是执行前记录。本轮已完成两例各一次正式积分及完整核验；结果见 [实际进展](Progress_20260910_SecondOrderQuantile.md)。以下命令记录用途，各输出拒绝覆盖既有结果，不应直接重跑正式计算：

```powershell
D:/miniconda3/python.exe -X utf8 audit/run_second_order_quantile_tests.py
D:/miniconda3/python.exe -X utf8 -m research_v3.run_second_order_quantile
D:/miniconda3/python.exe -X utf8 reviews/audit_second_order_quantile.py --mode full --source outputs/second_order_quantile_feasibility --output reviews/second_order_quantile_output_independent_audit.json
D:/miniconda3/python.exe -X utf8 audit/summarize_second_order_quantile.py
D:/miniconda3/python.exe -X utf8 reviews/check_second_order_quantile_report.py
D:/miniconda3/python.exe -X utf8 audit/finalize_second_order_quantile_documents.py
D:/miniconda3/python.exe -X utf8 audit/validate_second_order_quantile_delivery.py
D:/miniconda3/python.exe -X utf8 build_delivery.py --output deliverables/OR_Research_Continuation_SecondOrderQuantile_20260910.zip
```

完整测试1009通过；独审全部3214节点/16070条件记录、展示22行/18247曲线点通过。p1达标、p2未达标，七项旧完整参考与三项未完成参考原样保留。最终验收重新核对5660个旧文件（仅两入口文件更新）、原ZIP、旧交付和原投稿Git；交付器逐条读回并核对ZIP内内容摘要。

下一任务采用 [矩积分及切换修正候选](reviews/second_order_quantile_next_candidate.md)，先实现局部接口、完成独立数学与必要测试，再同几何同资源各执行一次。下一项尚未运行；不追加旧参考积分、不直接扩为六维、不生成新仿真响应。
