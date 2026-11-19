# 统一执行管线 v3.36

2026-09-23，内部执行记录。[联合安全质量概率选择](Progress_20260923_JointSafeQualitySelection.md)已完成；[风险估计误差诊断](Research_Plan_v3.36.md)尚未执行。

1. 从`outputs/joint_safe_quality_selection/inputs.json`的完整候选族保存九个点并集，共124个模型—设计对，不读取真值挑选点。后续所有比较只在这些固定点上进行。
2. 读取九份`outputs/split_validation_development/models/*/rep00/selection.json`中的S统计，以及同路径身份的`outputs/model_structure_development/models/*/rep00/statistics.json`全样本统计。验证样本数782/3125、回归秩6及自由度776/3119；使用`outputs/split_validation_geometry/*_geometry.json.gz`的C_S和`outputs/model_structure_panel/prepared/*.json.gz`的`inverse_precision_exact`。不重拟合或读取响应文件。
3. 评价器读取`outputs/model_structure_panel/model_definitions.json`及真实可行集。固定z_+，用有理数与平方根区间算术计算真值及S/full风险、均值误差、尺度误差和总误差；核对分解恒等式与已知可行标签。估计区间跨零时标记数值未定，不当作安全或失败。精确计算h_S、h_full和比值。
4. 汇总每模型及全体的两类误判、S误判被全样本纠正的数量、反向恶化数量，以及逐点绝对误差的改善/恶化/不变；报告均值项和尺度项的作用与可能抵消。只给描述性诊断，不把相关点当作独立样本作显著性检验。独立重算124点的分解与判号。
5. 正式读取18份已存统计，计算124个真值风险、248个估计风险及248个均值方差因子；新增随机抽样、系统仿真、raw读取、拟合、超体积优化、组合选择、校准及最终推荐均0。根据误差来源确定下一方法任务，完整保留本批负结果，主文与电子补充材料不改。
