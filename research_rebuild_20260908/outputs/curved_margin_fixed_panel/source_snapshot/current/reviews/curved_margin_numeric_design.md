# 曲线余量充分事件的可靠数值设计

2026-09-09。设计依据为 `curved_margin_event_next_task.md`、随后独立证明的 `curved_margin_success_theorem.md`，以及当前未改动的 `certified_numeric.py`、`attainment_distributions.py`、`constructive_attainment.py`、`margin_sufficient_condition.py`。本设计没有执行新面板、仿真或积分；后续实现只新增模块，旧源码和保存结果保持原样。

## 1. 给定有理 r 可以完全避免分位反演

对调用者给定的精确有理 `r`，计算可靠正态 CDF 区间 `[L_r,U_r]`。当 `U_r<=beta+kappa` 时，严格单调性证明 `r<=Phi^{-1}(beta+kappa)`；当 `L_r>beta+kappa` 时该资格不成立；重叠时保留未定。此判据不需要任何 inverse 函数，也不将普通浮点分位数当作可靠端点。

另用 `Fraction` 精确判断 `r>z_plus`。只有该条件成立时，才计算 `q_r=c*(r/z_plus)^2>c`。`r<=z_plus` 定义为空充分事件，包括负 r：禁止先平方负数制造一个假非空区间。`q_max_exact` 可为 `None`，有限积分上端为 c，概率为 `[0,0]`。

给定 r 的合法性和 r 是否足够接近真实分位点是不同问题。合法 r 定义的是一个真实且明确的保守子事件。其概率上端仅包住该子事件，不包住使用精确分位点的更大事件，也不包住实际算法的成功率。分位替代造成的事件变化不能算入积分舍入误差，更不能因使用较小 r 仍声称包含所有只在精确分位点下合格的旧矩形。

## 2. 单个光滑积分分支

设 `T>0`、同一已证明见证组合的 `s=min s_x>0`、`nu=N-1`，以及已验证固定有理 t、c、z_plus。对于 r>z_plus，定义

`D=t/sqrt(nu)`，

`A=sqrt(T)*s*r`，

`B=D+sqrt(T/c)*s*z_plus`。

被积函数为

`g(q)=[Phi(A-B*sqrt(q))-Phi(-D*sqrt(q))] f_chi_nu(q)`，

积分区间为 `[c,q_r]`。两条正态边界之差等于 `sqrt(T)*s*(r-z_plus*sqrt(q/c))`，在此完整区间非负，且仅在右端为零。因此有限积分域只需一个光滑分支；不需要再计算旧公开参数裁剪、活动几何线、真实 theta/v 或分段交点。

`A,B,D` 用现有 `Interval` 外向算术计算。可以直接调用旧 `constructive_attainment.leaf_enclosure`，提供字段 `left,right,branch='finite_location',A,B,D`，其中整个区间是已经数学确认的单个光滑区间。该函数只使用上述字段计算局部概率范围、卡方质量、二阶导数界和中点误差；不需要伪造 `active_line` 或源参数。

不能调用旧 `integration_segments` 或整个 `integrate_success` 来包装这一事件：它们的公开参数几何、截断分支、默认尾部以及输出成功解释针对不同对象。这里只复用已经成立的局部数值不等式。

局部余项仍为 `M2*h^3/24`，其中 `M2=fmax*(G2+2*K1*G1+K2*G0)`。现有支持自由度 11、23、31，且 c>0，故根式导数和卡方密度导数界不会跨过零奇点。区间 CDF 运算可能包含负下端；在已独立证明真实条件概率非负后与 `[0,1]` 相交合法。不能借此掩盖错误的 q 域、系数或算术矛盾。

## 3. 256 截断、尾项及有限计算

计算 `[c,min(q_r,256)]`。

- `q_r<=256` 时遗漏事件严格为空，尾贡献必须为 `[0,0]`，不能照抄旧整条半轴积分的非零尾上端。
- `q_r>256` 时，遗漏部分是 `[256,q_r]` 上的事件。下端取零，上端可保守使用现有可靠 `Pr(Q>256)` 上端，不在未经支持的范围调用 chi-square CDF。

尾部上端计入总体区间宽度和容差。对局部区间按包络宽度由大到小二分；同值按左端和稳定编号排序。最大保留区间数为 4096，正有理容差默认 `1/10^6`。用尽工作预算后保留所有有效区间，返回 `converged=false`；不增加预算直到获得有利结果。未达到精度不使已有可靠下端失效，必须把“下界有效”和“达到预设精度”分开报告。

每个最终区间保留左右端点、条件概率范围、卡方质量、被积函数中点区间、二阶导数上界、各 G/K 分量、局部积分区间和方法说明。保留初始分支的 A/B/D 区间及二分记录，便于另一实现逐项核查。候选有效包络交集为空时直接报错，不更改端点制造通过。

## 4. 完整几何证据与有限尺度选择

高层验证器先检查完整公开输入、固定不同采样键、源参数在原域、rho/kappa 范围，再对实际源概率作 beta 和 beta+kappa 的三态分类。几何输入使用全域、全部设计和相同容量；不得将分析源参数送入实际推荐规则。

对每个不同公开尺度值 b，按从大到小的固定顺序分别优化

`margin_proven ∩ {x:s_x>=b}` 和 `margin_possible ∩ {x:s_x>=b}`。

每一项都保存精确容量约束 HV 的上下端与组合。选择第一个满足 `H_L>0` 且 `H_L>=rho*H_base_U` 的尺度，并保留该组合。重新从同一组合计算真实 `min s_x` 用于积分。有限尺度定理保证这相当于在所有已证明达标组合中最大化最小尺度；不是概率面板搜索，也不是只测试一个任意 margin 最优代表。

若 `H_base_U=0`，相对参考未定义；若 `H_base_L>0` 且完整 margin possible 集合的 `H_U<rho*H_base_L`，则没有符合此充分条件的组合；其他没有可证见证的情形为未定。只有几何和 r-CDF 资格均已证明，才把纯事件积分下端发布为实际安全质量成功下界。未获证时仍可保留全部条件诊断，但实际下界为零，`integration=None`。

## 5. 两层实现接口

纯概率接口为：

`curved_probability_bounds(sample_size, precision, minimum_scale, r, *, tolerance=F(1,10**6), max_leaves=4096)`。

它不接受 theta/v、目标或响应，也不包含任何 `actual_safe` 或 `safe_success_lower` 字段。主要返回 `integral_interval`、`converged`、`integral_width_exact`、`tail_success_interval`、`final_leaves`、`splits`、`leaves`、`q_max_exact`、`minimum_scale_exact`、`precision_exact`、`r_exact`、`empty_event`，以及固定常数、完整局部数值证据和零调用记录。

高层接口为：

`check_curved_margin_condition(means, standard_deviations, objectives, *, source_parameter, domain, sampling_keys, rho, kappa, r, eta=None, capacity=3, tolerance=..., max_leaves=...)`。

返回 `quality_status`、`r_status`、`eta_status`、`event_eta_status`、`application_requirement_proven`、`safe_success_lower_exact`、`proof_portfolio_keys`、`selected_minimum_scale_exact`、`selected_scale_threshold_exact`、`scale_thresholds`、`base`、`margin`、`per_design`、`r_CDF_interval`、`integration` 与完整输入。

`eta_status` 只允许在合法实际成功下界达到 eta 时标为已证明；否则不能因充分事件上端偏小就否定实际成功率。单列 `event_eta_status`，用积分上下端三态判断这个特定充分事件是否达到 eta。没有积分时为 `not_evaluated`。eta 未指定时不宣称应用要求达到；eta=0 也不绕过正参考、几何及 r 资格。

## 6. 必要边界与独立测试设计

1. **域和精确输入：** N 的 12/24/32 支持限制，T/s 正性，float/bool 拒绝，采样键互异有效、N 不超设计数、源参数和目标范围、容差和工作预算。
2. **禁止盲平方：** 负 r、零 r、r=z_plus、r 在该有理数两侧相差极小有理数；所有 r<=z_plus 情况必须为空、零积分。
3. **r 资格：** CDF 上端等于 beta+kappa 包含等号；下端严格大于才判不合格；阈值落区间内部保持未定，不启动实际成功下界发布。
4. **截断：** q_r 小于、等于及大于 256；前两者尾零，后一项只调用受支持的尾计算，计入容差。
5. **积分：** 用独立高精度直接被积函数和 quadrature 检查少量固定输入；用限额一区间验证未收敛仍保留有效宽包络。此类检查是实施单元验证，不是原问题性能面板。
6. **组合：** 对固定小型及 32 点确定性夹具独立穷举至多三点组合，验证最高可证最小尺度、见证真正的 min s、并列规则、低尺度但高 HV 的 margin 最优代表不会遮住另一合格组合。
7. **几何与概率分层：** 空参考、无余量组合、几何未定、r 不合格/未定都不能发布正实际下界，即使纯概率函数在相同 T/s/r 上有正结果。
8. **语义：** eta 缺失、零和未达到；充分事件不足只能影响 `event_eta_status`，不否定实际算法。未达积分容差仍可发布有效下端，但状态必须可见。
9. **数学包含：** 对同一 r 和同一见证，在独立精确检查矩形条件后验证曲线包含、显式正概率条带；不能借数值区间下端差证明所有 r 的严格提升。截断若小于矩形上端，更不能把仅积分有限段的事件当成包含整个矩形。

## 7. 研究范围

新模块只是同一理想 Gaussian 固定终点规则的充分事件计算及可核查见证选择，不改变推荐算法，不使用仿真响应，也不证明工程目标已经实现。可靠事件下端只有在同源参数、同目标和同预算的全部条件成立后，才可以与已有适用的信息上界比较。数学曲线的确切事件包含关系、r 替代误差、积分数值宽度和实际问题价值分别报告。
