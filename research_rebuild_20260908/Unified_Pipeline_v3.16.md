# 统一执行管线 v3.16：方向性共同分位数可靠计算

仅供内部复现。根目录research_rebuild_20260908，解释器D:/miniconda3/python.exe，新增输出outputs/directional_quantile_feasibility。

1. 核历史5589个文件、原ZIP、最近归档和原稿Git状态，保护预检查已保存；不解析旧响应或性能数据。
2. 固定研究方案和[数值方案](reviews/directional_quantile_protocol.md)，独立核数学推导与数值实现，完成有意义的纯合成测试。源文件和协议在正式执行前绑定。
3. 按p=1、p=2顺序各执行一次公共几何计算。每例从几何准备开始共120秒，五个c共享分区；保留每次完整原子分裂与实际成本、全部节点和盒外尾，不覆盖或替换结果。
4. 独立复核全部精确几何、树覆盖、叶质量、局部概率和最终包络；独立高精度参考作为诊断，单列其成本与局限。
5. 报告全部预定点的概率、精度与覆盖判断，辨别预算停止和数学失败，依据结果固定下一具体任务。
6. 更新入口、研究方案和进展记录；核主文/EC及历史材料未改，生成新归档并逐文件检验。不得将内部执行用语移入科技论文。

事前操作入口将在新增runner和审计接口确定后补充。完整正式计算尚未执行；不启动旧600000响应面板。

## 已确定的命令入口

新增15项数值测试与10项资源测试已一次通过；完整回归测试、独立数学源审查都通过后才能正式执行。以下计算各只运行一次，已有正式目录或文件拒绝覆盖。

```text
D:/miniconda3/python.exe -X utf8 audit/run_directional_quantile_tests.py
D:/miniconda3/python.exe -X utf8 -m research_v3.run_directional_quantile_numeric
D:/miniconda3/python.exe -X utf8 reviews/audit_directional_quantile_numeric.py --mode full --source outputs/directional_quantile_feasibility --output reviews/directional_quantile_output_independent_audit.json
D:/miniconda3/python.exe -X utf8 audit/summarize_directional_quantile.py
D:/miniconda3/python.exe -X utf8 reviews/check_directional_quantile_report.py
D:/miniconda3/python.exe -X utf8 audit/validate_directional_quantile_delivery.py
```

独立参考全部十个条件另共用180秒、50位Gauss–Legendre 32/48阶和[-8,8]^p参考盒，规则在独立审查定义中事前固定。序列化与独立审查的时间不冒充生产积分的120秒。源审查不生成正式积分；生产两个几何全部结束后才启动重数值独审，以避免其CPU竞争进入前述计算成本。

## 实际执行与后续入口

完整996项测试通过，130.412977秒。两个几何各一次正式计算完成：p1达到全部内部宽目标，111.118490秒和11162叶；p2时间用尽，120.049048秒和5477叶，五项精度目标均未达到。完整树、原子超时、全部十概率和18.607925秒的两例主要序列化成本保留，零新响应/拟合/推荐/真实域校准。

全量独审通过：33276节点、166380套区间、200校准CDF记录，记录审查327.832652秒；一次固定参考180.000581秒，十条件全保留、七项两阶完成、三项未完成，七项无冲突。之后报告只读生成，图形已目检；报告文字与数值的独立检查另留记录。

后续只采纳[活动分支二阶叶包络候选](reviews/directional_quantile_refinement_candidate.md)：该候选理论独审已通过，未实现/执行。不得再次运行本轮producer覆盖或补算两例；下一积分器保持相同公开几何、固定c与资源，以新模块和独立结果目录进行可比的验证。原3125域性能试验暂不重跑，主文/EC不改。
