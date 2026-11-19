# StageContam 单条原始轨迹修正基准

2026-09-08。新增 `research_v3/stage_contam_raw.py` 与 `research_v3/tests/test_stage_contam_raw.py`。旧代码仅用于机制对照，未被修改；本次没有执行任何优化比较或大规模仿真。

## 新旧问题必须分开

旧 `stage_contam_mocc.py` 用12阶段二状态Markov递推产生理论均值和方差，再以相互独立的Gaussian随机数生成三个响应。burden与terminal方差除以64，且成本额外加噪声。该实现的事件是批均值Gaussian估计低于旧TAU，并非一条原始状态轨迹终端无污染。

新基准保留相同的12阶段转移概率及干预成本参数，每次实际生成初始状态和12次状态转移，仅一条路径。响应为：

1. 按各阶段干预成本加权的确定性归一化干预成本；
2. 12个转移后污染状态的平均值，即污染阶段数除以12；
3. 终端污染指示 \(T\in\{0,1\}\)。

初始状态不计入burden，与旧机制的累计计数定义一致。两个随机响应来自同一路径，其相关性被保留。第一个目标是确定性成本，第二个目标是期望污染负担。新机会事件定义为 \(T=0\)，要求 \(\Pr(T=0)\ge0.95\)。旧TAU、batch64与其Gaussian分位数裕度均不移植。

这是由原机制修正的低成本随机过程基准，不是已校准现场污染系统，也不是交通工程案例；新数据和旧batchGaussian结果不能直接混表。

## 真实轨迹与评价递推

初始污染概率为0.08。第t阶段无污染状态转移到污染的概率为

\[
e_t(a_t)=e_t(1-0.75a_t),
\]

污染状态恢复的概率为

\[
r_t(a_t)=\min\{0.95,r_t^{\rm passive}+r_t^{\rm intervention}a_t\}.
\]

全部阶段函数采用旧源码中的物理时间公式。每条轨迹使用13个独立Uniform创新，按实际前一状态选择相应转移概率。

评价器用 \(D_t(s,k)=\Pr(C_t=s,K_t=k)\) 传播“当前状态、累计污染阶段数”的完整联合分布，初始质量为 \(D_0(0,0)=0.92,D_0(1,0)=0.08\)。递推为

\[
D_{t+1}(0,k)=D_t(0,k)(1-e_t)+D_t(1,k)r_t,
\]
\[
D_{t+1}(1,k+1)=D_t(0,k)e_t+D_t(1,k)(1-r_t).
\]

由联合分布直接求终端干净概率、期望burden、burden方差、terminal方差及其交叉协方差。归纳可知每步保留完整概率质量，因此这是完整有限状态求和，而非Monte Carlo估计。实现为float64，报告明确保留浮点舍入误差限定；没有把它作为连续模型的置信外包。

## 接口和精确键预算

学习端仅接收 `StageContamPublicProblem` 与 `StageContamSampler`。公共对象提供完整二元政策域、物理阶段顺序、确定性成本与响应合同；sampler提供 `simulate(policy)`，返回 `RawStageContamTrajectory`，包括完整key、全部状态、三响应、成功事件与seed身份。学习端没有 `evaluate`、`full_domain_truth`、`evaluator_truth` 等真值方法。完整4096政策的递推只在单独的 `StageContamEvaluator` 中提供，不应把该对象传给学习器。这是清晰的接口边界，不宣称Python同进程内提供安全沙箱隔离。

完整12维二元整数向量是设计身份。禁止浮点舍入、布尔值伪装整数、缺坐标或键合并。一次尝试先消耗该键，再生成随机流和状态轨迹；失败保留已用键并计一次成本，不重试。无状态随机流使用 `SeedSequence([940813,run_seed,n_stages,*full_key])`，相同run/key可在独立复现进程重建相同路径，不同key或run具有不同声明种子身份。同一sampler内调用同一政策第二次会直接拒绝。

当前保护为内存中的单次调用保护；正式持久runner仍应在调用前将reservation写盘。重新创建sampler不能被当成恢复后继续免费重用旧键。当前 `journal.py` 只保存标量G，需要在未来接入时扩展为保留三响应及完整路径文件身份，不能只丢弃burden后称为完整多目标日志。

## 已完成测试与只读对照

实际执行：

```text
python -B -m pytest -q -p no:cacheprovider research_v3/tests/test_stage_contam_raw.py
```

6项测试通过，0.41秒。测试包括：n=1..4的全部30个政策，独立枚举所有完整状态路径并直接相乘转移概率，与DP的完整联合分布、成功概率和交叉协方差一致；单路径响应重构；完整键唯一性；seed复现与分离；失败预算；学习端无真值接口；12阶段全域矩与非零相关性。另用4000条三阶段独立轨迹作采样均值/相关性sanity check，该Monte Carlo检查不替代递推正确性证明。

只读比较4种12阶段政策（全0、全1、两种交替），新raw均值与旧Markov递推均值最大误差2.22e-16。burden和terminal原始方差分别等于旧batch方差乘64，确认移除了批平均缩放。成本固定为政策成本，不保留旧Gaussian人工成本噪声。

完整4096政策中，新事件下987个政策满足成功概率至少0.95；旧1228个属于不同batchGaussian事件。新成功概率范围约[0.465119,0.967794]。同路径burden与terminal协方差范围约[0.003240,0.117426]，全部为正，不能用任意独立边际幻想替代。

## 下一个可接入点

```python
from research_v3.stage_contam_raw import StageContamPublicProblem, StageContamSampler

public = StageContamPublicProblem()
sampler = StageContamSampler(run_seed=20260908, public_problem=public)
trajectory = sampler.simulate((1, 0) * 6)
cost, burden, terminal_contamination = trajectory.response
```

独立评价进程可创建 `StageContamEvaluator(public).full_domain_truth()`，在建议冻结后计算指标。模块本身已可调用，尚未接入现有优化runner。现有 `run_research.py` 是两个目标都公开确定的R1诊断；本基准burden目标未知，不能原样接入并继续把全部目标当公开真值。未来至少需要：保留同一轨迹的三响应日志；确定性成本直接计算、随机burden单独建模；终端事件采用Bernoulli概率模型；明确burden/terminal相关性如何进入联合幻想或采用不依赖联合幻想的采集；先固定同数据模型诊断再考虑优化。

terminal为离散二元变量，Gaussian密度不是正确原始观测模型；原始terminal与其派生干净事件也不能算两份独立数据。burden取有限网格值，Gaussian可以作为明确失配的工作模型对照，但不能自动继承Gaussian正确设定下的认证。当前安全—效用闭环尚未通过，因此本次停留在正确适配与验证，不扩大优化实验。
