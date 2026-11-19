# 统一执行管线 v3.13：固定采样设计的新观测配对比较

仅供复现操作，不进入主文或电子补充材料。工作目录为 research_rebuild_20260908，解释器 D:/miniconda3/python.exe。新输出为 outputs/sampling_design_performance；所有既往输出和源码保持原样。

1. 固定两采样序列、三个预算、三个情形、192个新流身份、主要九项精确配对检验和多重性处理。审核统计适用性、真实响应算术、费用口径及失败策略。
2. 测试使用fake随机源与合成数据，禁止消耗正式流。核采样键隔离、重复调用拒绝、异常保留、增量统计、六推荐先于评价、汇总身份完整性及显著恶化。
3. prepare核既有来源，重新计算六份公开设计矩阵及全域方向几何；保存新源码、规则、模型、两序列、已有校准和隔离评价输入。此步不创建随机发生器或读取历史响应。
4. 独立prepared核来源、完整3125网格、采样信息记录与回归模型记录之间的特征/尺度对应、六套精确M和逆矩阵、18750组方向几何及三个校准。
5. 三个execute-world进程分别运行world0、1、2。每个重复先持久保存1627个键的预约，再按固定流逐键生成一次响应，保存完整原始记录。预约与实际尝试/成功调用分开计数。每方法独立增量统计，生成N60/240/960推荐；六份推荐保存后才读取解析真值评价。异常或14400秒计算限额到达即保存并停止，不自动重投。
6. 独立审计可以按情形流式进行，仅处理六份推荐全部保存的重复，核原始hex记录、精确WLS/SSE、实际风险格点和点评价、推荐/评价及费用。对数值外包与高精度中点复核的证明范围分别说明，不夸大独立数值核验。
7. 三片全部完成后collect核192身份、1152推荐、312384新响应以及368640增量统计和483840前缀读取，生成完整18单方法条件、36方法配对、48预算配对、九项主要检验。任一未完成不以完整案例冒称全实验结果。
8. full独立审计完成全部片段与最终统计的来源闭合。整理全部正负结果、数值状态、计算耗时和限制，更新研究计划、进展和入口，创建新归档并逐文件核验。保留旧失败档案和所有历史交付。

主要执行命令如下。prepare使用全新输出目录，后续命令使用同一已准备目录；每个情形分片、审计报告及最终完成记录不得覆盖或重跑：

```text
D:/miniconda3/python.exe -X utf8 -m pytest tests research_v3/tests -q -p no:cacheprovider
D:/miniconda3/python.exe -X utf8 -m research_v3.run_sampling_design_performance --mode prepare --output outputs/sampling_design_performance
D:/miniconda3/python.exe -X utf8 reviews/audit_sampling_design_performance.py --mode prepared --source outputs/sampling_design_performance --output reviews/sampling_design_performance_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_sampling_design_performance --mode execute-world --world-index 0 --output outputs/sampling_design_performance --pre-audit reviews/sampling_design_performance_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_sampling_design_performance --mode execute-world --world-index 1 --output outputs/sampling_design_performance --pre-audit reviews/sampling_design_performance_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_sampling_design_performance --mode execute-world --world-index 2 --output outputs/sampling_design_performance --pre-audit reviews/sampling_design_performance_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 reviews/audit_sampling_design_performance.py --mode stream --source outputs/sampling_design_performance --pre-audit reviews/sampling_design_performance_pre_execution_audit.json --world-index 0 --cache-directory reviews/sampling_design_performance_stream/world0 --output reviews/sampling_design_performance_stream/world0.json
D:/miniconda3/python.exe -X utf8 reviews/audit_sampling_design_performance.py --mode stream --source outputs/sampling_design_performance --pre-audit reviews/sampling_design_performance_pre_execution_audit.json --world-index 1 --cache-directory reviews/sampling_design_performance_stream/world1 --output reviews/sampling_design_performance_stream/world1.json
D:/miniconda3/python.exe -X utf8 reviews/audit_sampling_design_performance.py --mode stream --source outputs/sampling_design_performance --pre-audit reviews/sampling_design_performance_pre_execution_audit.json --world-index 2 --cache-directory reviews/sampling_design_performance_stream/world2 --output reviews/sampling_design_performance_stream/world2.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_sampling_design_performance --mode collect --output outputs/sampling_design_performance
D:/miniconda3/python.exe -X utf8 reviews/audit_sampling_design_performance.py --mode full --source outputs/sampling_design_performance --pre-audit reviews/sampling_design_performance_pre_execution_audit.json --world-audits reviews/sampling_design_performance_stream/world0.json reviews/sampling_design_performance_stream/world1.json reviews/sampling_design_performance_stream/world2.json --output reviews/sampling_design_performance_output_independent_audit.json
D:/miniconda3/python.exe -X utf8 audit/summarize_sampling_design_performance.py
```

三条情形执行命令通过独立工具进程并发启动，不使用Windows环境此前失败的Python进程池。三条stream命令可在对应生产分片启动后并发执行；full和报告生成须等待相应完成状态，不将尚未完成的审计写成通过。三个执行主体与推断累计耗时可能重叠，另报最早开始到最后结束的实际跨度。


## 实际完成记录（2026-09-10）

全部命令已按上述顺序完成。prepare 4.280397秒，独立prepared 26.318352秒；三个生产进程及三个流式审计均正常结束。collect确认312384个新响应、1152份推荐和全部预定费用计数；full独立核验通过，最终绑定阶段2.040501秒。三片实际并发跨度2156.9623秒。818项测试通过；期间未替换重复、重抽或扩大预算。

完整报告位于 outputs/sampling_design_performance_summary/REPORT.md；实际科学解释见 Progress_20260910_SamplingPerformance.md。九项主要比较均未拒绝相等，不能改用次要质量水平冒充主要成功。22个数值未达精度候选与两份不安全推荐分别保留，专项诊断见 reviews/sampling_design_performance_numerical_status_review.md。

已采纳的下一项为零新响应的高质量组合接受缺口诊断。它只在完整已存结果上定位需要减少的不确定性，不重跑本轮，不修改当前正式统计或推断源码。诊断须先绑定当前p6模型、可靠真实裕度、固定高质量组合、统计状态及风险网格；区分确定性数学关系、事后描述性归因和尚未建立的频率保证。预算或新分配的改变属于诊断后的新研究问题，需另建可检验比较。本轮的已完成状态不等于完整OR投稿目标达到。


下一项的具体输入、三个固定组合及3456个记录—设计检查见 [高质量组合接受缺口诊断候选](reviews/high_quality_acceptance_gap_diagnostic_candidate.md)。方向与尺度在联合似然区域中耦合，允许带符号的描述性对照，不能强行拆成可加的非负因果贡献。新诊断仍为零新响应、零新推荐，尚未执行。
