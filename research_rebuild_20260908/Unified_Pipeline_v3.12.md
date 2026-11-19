# 统一执行管线 v3.12：公开采样设计信息诊断

仅供复现与操作，不进入投稿主文或补充材料。当前目录 `research_rebuild_20260908`，解释器 `D:/miniconda3/python.exe`。已完成结果由 `outputs/sampling_design_information` 的原顺序/六行和 `outputs/sampling_design_information_recovered` 的三组比较组成，当前汇总在 `outputs/sampling_design_information_summary`。不能覆盖既有输出或改动旧试验源码。

## 执行顺序

1. 读取 v3.11 已采纳的候选规则及本轮执行约定。独立核整数缩放、行列式增量、完整候选评分、h/ell区别、帽子恒等式、全部主子式判据及卡方残差适用条件。
2. 实现纯公开信息模块及单进程入口。运行必要的独立小型精确枚举、并列处理、奇异矩阵、非首要主子式反例、来源破坏、资源到限和失败保留测试，再完成全套回归检查。
3. `prepare` 在全新目录保存源码、规则、公共特征/尺度及已认证旧顺序；只提取本任务允许的公共字段。
4. 独立 `prepared` 审查验证来源、公共公式、三个旧前缀、完整3125候选键和准备文件，无正式贪心选点或响应。
5. `execute` 重新核对源码、输入和前审。正式新增选择前保存初始化；954步每步完整精确评分并落盘。1800秒资源上限到达或异常即保留状态，不自动重试。
6. 从两序列采样键独立重建三个预算的六套精确矩阵与完整h/ell数组，保存同预算逐点比和63个主子式；零新增响应、拟合和推荐。
7. 原执行在全部选择及六行完成后，因额外逐点比均值的分数转文本限制失败。原目录保留失败状态；按照 `reviews/sampling_design_recovery_protocol.md`，在新目录只完成三个预定比较，省去不属于计划的额外统计，全部预定数值、选择与六行保持不变。两次执行累计51.457538秒，资源上限不重置。
8. 独立 `recovery-full` 审查从原公开输入重新枚举全部2,520,945候选评分，核胜者、并列、次高分、六行及新目录的三组比较、索引和计数。不把仅核获胜点当成完整最大化复核。
9. 只读整理全部六行和三组比较，区分物理方差因子、白化因子及方差倍率残差自由度。报告全部改善/恶化和限制，再更新进展、当前入口与交付验证，创建新归档并逐文件复核。

```text
D:/miniconda3/python.exe -X utf8 -m pytest tests research_v3/tests -q -p no:cacheprovider
D:/miniconda3/python.exe -X utf8 -m research_v3.run_sampling_design_information prepare --output outputs/sampling_design_information
D:/miniconda3/python.exe -X utf8 reviews/audit_sampling_design_information.py --mode prepared --source outputs/sampling_design_information --output reviews/sampling_design_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 -m research_v3.run_sampling_design_information execute --output outputs/sampling_design_information --pre-audit reviews/sampling_design_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 -m pytest research_v3/tests/test_sampling_design_finalizer.py -q -p no:cacheprovider
D:/miniconda3/python.exe -X utf8 -m research_v3.finalize_sampling_design_information prepare --source outputs/sampling_design_information --output outputs/sampling_design_information_recovered
D:/miniconda3/python.exe -X utf8 reviews/audit_sampling_design_information.py --mode recovery-prepared --source outputs/sampling_design_information --recovery outputs/sampling_design_information_recovered --output reviews/sampling_design_recovery_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 -m research_v3.finalize_sampling_design_information execute --source outputs/sampling_design_information --output outputs/sampling_design_information_recovered --pre-audit reviews/sampling_design_recovery_pre_execution_audit.json
D:/miniconda3/python.exe -X utf8 reviews/audit_sampling_design_information.py --mode recovery-full --source outputs/sampling_design_information --recovery outputs/sampling_design_information_recovered --output reviews/sampling_design_output_independent_audit.json
D:/miniconda3/python.exe -X utf8 audit/summarize_sampling_design_information.py
```

以上记录实际执行与修复过程，不要求重跑。其中首次执行以保存的汇总失败结束；该失败不改写为成功。第一次前审的实际审计源另存 `reviews/sampling_design_pre_execution_audit_source_snapshot.py`，恢复前审及全审使用后续独立审计源，不能用当前摘要冒充第一次审查源码。

要在当前档案上独立复算已完成的全部选择及矩阵，可执行最后的 `recovery-full` 命令并仅将其 `--output` 改为未存在的新审查文件。恢复程序限定于此次已保存失败的身份，只完成三个比较，不是供任意新实验自动重试的通用入口。若以后构造全新设计实验，须在新约定和源码中排除已知的非预定比值均值计算，重新审查后开始；不能直接重跑旧失败入口再冒称这是新算法试验。

## 数据边界和后续决策

直接输入来自上一轮单模型公共文件，不解析历史原始响应，不读取估计值或推荐，选择器无目标值、真值或随机数接口。原采样顺序的960键足够形成三个旧前缀；全3125完整性指公共候选域，不把未用过的旧排列尾部伪造为已认证输入。

本轮只是两条固定顺序的信息几何比较，不能报告新的成功率、超体积或独立确认。实际三个预算分别有54/19/12个候选h上升，且跨方法均无半正定支配。新观测性能比较已采纳为唯一后续任务，详见 `reviews/sampling_design_performance_candidate.md`，尚未执行；不能以旧统计或未经观察的预测值填补新设计响应。新观测前还须将新随机流、主要配对比较、多重性处理、执行资源和失败保留写入专门约定并核验代码。

当前执行规则以 v3.12 为准；实际结果、耗时及后续科学判断以 `Progress_20260909_SamplingDesign.md` 和完整输出为准。投稿材料使用专业研究表述，所有版本、来源摘要、执行状态和内部审查记录仅留在复现档案。
