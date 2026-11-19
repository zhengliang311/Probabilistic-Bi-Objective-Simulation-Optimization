# 统一执行管线 v3.14：已有高质量组合的接受缺口诊断

仅供复现操作，不进入主文或电子补充材料。工作目录为 research_rebuild_20260908；解释器 D:/miniconda3/python.exe。全新输出目录为 outputs/acceptance_gap_diagnostic。

1. 核对上一轮交付记录和历史文件，保存本轮保护预检查。仅读取原始响应文件字节计算摘要，不解析响应数值；明确区别文件I/O与仿真样本数。
2. 阅读已采纳的3456项诊断约定，审查可靠风险下界、正态分位数上端修正、固定方差点的方向与尺度重建，以及完整目标超体积与安全质量的区别。新增核心和测试，不修改已完成实验的推断或推荐源码。
3. 在合成数据上检验分类边界、缺下界处理、精确方差坐标、分支未定、参数映射、身份及来源失败和不安全推荐的处理。正式诊断之前完成相关检查并固定本次源码快照。
4. 读取已完成、独立审核通过的1152条评价记录、对应推荐和充分统计、六份已存设计矩阵、公开模型及真实几何。逐文件核摘要，逐记录核世界/重复/方法/预算及统计区间一致性。学习端不运行，真实参数只用于本轮诊断。
5. 按固定世界组合生成3456条记录和1152条组合对照。恢复原保存的全部精确方差点，仅在这些点进行有界算术重建；完整保留不可分解项。输出18组摘要，所有新增响应、拟合、推荐及新方差搜索计数为零，固定点评价另报。
6. 独立审计核全部来源、格点端点、接受分类、原有点集合、真实分位数和组合超体积，重算18组摘要。在100位精度检验统计区间中点成员对应的支持函数，不把此项写成另一套覆盖全部统计区间的可靠界证明。
7. 据完整结果写科学解释和下一项候选；不修改上一轮评价，不用事后诊断追加主要检验。更新计划与入口，核历史保存，建立新的研究归档并验证每个文件摘要。

主要命令如下，均在上述工作目录运行。输出文件存在时拒绝覆盖；若发生失败，保留实际失败记录，先定位问题再选择新的明确输出名称。

```text
D:/miniconda3/python.exe -X utf8 -m pytest tests research_v3/tests -q -p no:cacheprovider
D:/miniconda3/python.exe -X utf8 -m research_v3.run_acceptance_gap_diagnostic --output outputs/acceptance_gap_diagnostic
D:/miniconda3/python.exe -X utf8 reviews/audit_acceptance_gap_diagnostic.py --source outputs/acceptance_gap_diagnostic --output reviews/acceptance_gap_output_independent_audit.json
```

实施前状态：尚未执行正式诊断，实际测试数量、固定点评价次数、耗时和审计状态待完成后记录。

## 实际完成记录与后续入口

上述完整测试实际871项通过，耗时84.21秒。正式诊断一次执行完成，1152份原推荐、3456行和18摘要齐全，用时11.036887秒；新固定点算术3456次，新增响应/拟合/搜索/推荐为0。独立全量审计12.568574秒通过，包含全部原v点与带符号分量；360万个旧风险整数只核接受符号，不冒称又做了一次360万个LR优化。

报告由以下命令生成，54组与九面板图源的独立精确复算也已完成：

```text
D:/miniconda3/python.exe -X utf8 audit/summarize_acceptance_gap_diagnostic.py
D:/miniconda3/python.exe -X utf8 reviews/check_acceptance_gap_report.py
```

完整结果见 [本轮进展](Progress_20260910_AcceptanceGap.md) 与 [报告](outputs/acceptance_gap_summary/REPORT.md)。18accepted/3438正下界、无跨零和缺下界；全部原正负性能结果保持原样。校验和下一候选记录均属于复现档案。

下一项已确定为 [N3125不重复采样的全域预算检验](reviews/acceptance_gap_next_study_candidate.md)。当前只有方案：先为新N构建可靠半整数Gamma/奇自由度卡方和联合LR临界值，核全域M及与两个N960前缀的嵌套信息关系；完成执行和统计约定后才生成600000个新响应。每重复仅产生两个N960前缀推荐及一份共有N3125推荐，总计576，不给同一满域结果伪造双份独立身份。本轮没有执行该新研究。
