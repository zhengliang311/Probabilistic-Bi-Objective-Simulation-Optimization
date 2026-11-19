# Tan 三题模型诊断与下一步

2026-09-24。完成每题64设计×16独立复制，共 **3072次开发仿真评价**。四折按设计留出；另开放一折测试设计的前8次复制，预测后8次。重算和ARD对照均复用原始数据，新增调用0。46项测试通过；最新主比较120组、ARD对照30组拟合均正常结束。

第二目标真实均值的未见设计RMSE：

| 问题 | 原特征 | 特征＋等向残差 | 特征＋ARD残差 |
|---|---:|---:|---:|
| RZDT1 | 0.10672 | 0.06314 | 0.04088 |
| RZDT2 | 0.01976 | 0.01035 | 0.01207 |
| RZDT5 | 0.67795 | 0.70748 | 0.41633 |

ARD对每维使用相同初值和范围，只由训练似然估计。RZDT5前沿处RMSE从0.80634降至0.32419；但其响应NLPD从1.09601升至1.41096，RZDT2均值误差也上升。原同方差题没有显示空间方差模型的预测优势。等向模型开放新复制后，三题第二目标RMSE分别由0.09032／0.01020／0.40670降至0.01840／0.00578／0.01520；风险预测没有一致改善。RZDT2的45个真实不可行留出设计中，有1个被风险模型预测为可行。

两次纯特征拟合的数值异常已用等价低秩标量求解修正，预测变化约2×10⁻⁹；风险幅度网格扩展及白化求解后不再选上界。最初结果保存在fit_01。

**下一步：执行统一管线第3项的固定复制搜索。**在三个问题上统一比较等向与ARD候选模型，不按各题真值选择最佳结构；保持独立随机流、每运行8192次总预算及8×512次独立验证，先完成每题2次的完整路径诊断。随后才比较KG分配。风险残差和空间方差保留为模型对照。

局限：这是同数据开发诊断，区间条件于拟合参数；前沿评分仅用第一折模型。尚未运行优化、独立末端验证或建立90%质量成功率，不能将预测改善当作算法达标。

[主比较](outputs/tan_model_diagnostic_20260924_01/fit_02/summary.json) · [ARD对照](outputs/tan_model_diagnostic_20260924_01/ard_01/summary.json) · [调用记录](outputs/tan_model_diagnostic_20260924_01/calls.json) · [入口代码](research_v4/tan_model_diagnostic.py) · [ARD入口](research_v4/tan_ard_diagnostic.py)

分析命令：`python -m research_v4.tan_model_diagnostic analyze outputs/tan_model_diagnostic_20260924_01 --label NEW_LABEL`；ARD命令：`python -m research_v4.tan_ard_diagnostic outputs/tan_model_diagnostic_20260924_01 --baseline fit_02 --label NEW_LABEL`。重分析不调用仿真器。风险Laplace及各向异性核的依据分别见[GPML第3章](https://gaussianprocess.org/gpml/chapters/RW3.pdf)、[第4章](https://gaussianprocess.org/gpml/chapters/RW4.pdf)。
