# 一般黑箱研究主线：本轮实际进展

2026-09-24。依用户明确目标，启用[研究方案v4.0](Research_Plan_v4.0.md)和[执行管线v4.0](Unified_Pipeline_v4.0.md)：随机双目标、未知均值和异方差、物理机会约束、可重复采样及完整仿真预算。旧特例与全部负结果保留；旧v3.36不再优先执行。

已实现[问题接口](research_v4/problem.py)与[6项测试](research_v4/tests/test_problem.py)，全部通过（pytest，0.05秒）。测试使用确定性假仿真器，仅验证科学语义和计费；本轮科研仿真评价为0，完整优化器未实现。Python可定位BoTorch/GPyTorch等模块，但未完成其导入、拟合或性能验证，未安装依赖。

理论调整及独立末端验证见[说明](reviews/general_blackbox_theory_20260924.md)，具体实验见[设计](reviews/general_blackbox_benchmark_20260924.md)。下一项落实一般黑箱生成器与首个完整模型对照，再实现同一预算下比较新设计和重复设计的信息价值采样。主文与电子补充材料未改。
