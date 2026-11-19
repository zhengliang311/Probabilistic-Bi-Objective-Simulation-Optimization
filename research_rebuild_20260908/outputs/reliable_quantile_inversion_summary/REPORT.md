# 95%共同临界值可靠反演的完整结果

2026-09-10。内部研究与复现报告，不是投稿文本。两例各执行一次；新增仿真评价、统计拟合、推荐、性能实验及原六维校准均为0。

主仿真优化以实际仿真复制次数 B_sim 为主要预算，重复候选观测及初始化观测逐次计入。配对共享只降低实验总生成成本，不让某方法免费获得数据。当前120秒与65536累计叶控制确定性校准内核，不能替代 B_sim；叶、节点、特殊函数请求也不是仿真调用。完整讨论及一手出处见 [预算复核](../../reviews/reliable_quantile_inversion_budget_review.md)。

两个合成例均为一个控制变量、九候选水平；p=1/2是均值系数及积分维数。原问题为5个控制变量，每维5个候选值，共3125个候选设计、6个未知均值系数。两个小例不能替代原问题的规模与质量验证。

| 积分维数 | 最终临界区间 | 宽度 | 达到≤0.01 | 查询/成功二分 | 累计叶/全部节点 | 计算秒数 |
|---|---|---:|---|---:|---:|---:|
| 1 | (4.1484375, 4.15625] | 0.0078125 | 是 | 9/9 | 86/163 | 0.434721 |
| 2 | (4.1015625, 4.109375] | 0.0078125 | 是 | 9/9 | 2034/4059 | 38.960044 |

有效上端 u 满足完整CDF下端≥0.95，下端 l 有完整CDF上端<0.95。由单调连续性，最小共同临界值 c* 在 (l,u]。只有 u−l≤0.01 才达到本轮精度；即使未达该精度，既有有效上端仍被保留。0.01仅控制同一上界族额外项≤0.01 aₓS，与物理可行概率0.9、终端90%质量和完整研究成功不同。

| p | 查询序号 | c | 完整CDF包络（向外12位小数） | 判定 | 更新后区间 | 本查询叶数 | 累计叶数 | 累计秒数 |
|---|---:|---:|---|---|---|---:|---:|---:|
| 1 | 0 | 6 | [0.972058763801, 1.000000000000] | at_or_above_target | (4, 6] | 1 | 1 | 0.015599 |
| 1 | 1 | 5 | [0.958075754359, 1.000000000000] | at_or_above_target | (4, 5] | 1 | 2 | 0.018812 |
| 1 | 2 | 4.5 | [0.951485488188, 0.985109919441] | at_or_above_target | (4, 4.5] | 3 | 5 | 0.034182 |
| 1 | 3 | 4.25 | [0.951893021630, 0.959841540843] | at_or_above_target | (4, 4.25] | 6 | 11 | 0.068697 |
| 1 | 4 | 4.125 | [0.948930423084, 0.949925371046] | below_target | (4.125, 4.25] | 12 | 23 | 0.129003 |
| 1 | 5 | 4.1875 | [0.950084154970, 0.958199502430] | at_or_above_target | (4.125, 4.1875] | 6 | 29 | 0.156573 |
| 1 | 6 | 4.15625 | [0.950029189234, 0.950521087086] | at_or_above_target | (4.125, 4.15625] | 16 | 45 | 0.239420 |
| 1 | 7 | 4.140625 | [0.949560809341, 0.949997515963] | below_target | (4.140625, 4.15625] | 17 | 62 | 0.317101 |
| 1 | 8 | 4.1484375 | [0.949810240718, 0.949990636828] | below_target | (4.1484375, 4.15625] | 24 | 86 | 0.434554 |
| 2 | 0 | 6 | [0.964461478061, 0.993206559546] | at_or_above_target | (4, 6] | 8 | 8 | 0.203305 |
| 2 | 1 | 5 | [0.958640138843, 0.983674993779] | at_or_above_target | (4, 5] | 10 | 18 | 0.430491 |
| 2 | 2 | 4.5 | [0.951327236294, 0.970723765436] | at_or_above_target | (4, 4.5] | 13 | 31 | 0.728367 |
| 2 | 3 | 4.25 | [0.950593065012, 0.960583274088] | at_or_above_target | (4, 4.25] | 20 | 51 | 1.193280 |
| 2 | 4 | 4.125 | [0.950045461259, 0.952272816580] | at_or_above_target | (4, 4.125] | 64 | 115 | 2.496300 |
| 2 | 5 | 4.0625 | [0.947870634109, 0.949970111436] | below_target | (4.0625, 4.125] | 68 | 183 | 3.790774 |
| 2 | 6 | 4.09375 | [0.949572490319, 0.949999898986] | below_target | (4.09375, 4.125] | 251 | 434 | 9.351474 |
| 2 | 7 | 4.109375 | [0.950000678657, 0.950797272624] | at_or_above_target | (4.09375, 4.109375] | 153 | 587 | 12.633159 |
| 2 | 8 | 4.1015625 | [0.949942468455, 0.949999994121] | below_target | (4.1015625, 4.109375] | 1447 | 2034 | 38.959807 |

表中CDF包含完整域尾，显示端点分别向下/向上舍入到12位小数；全部精确有理数、端点来源与逐次判号见 report_data.json 和原始查询。只用完整CDF判号，没有以内部概率宽达标替代判号。区间未定时不更新上端。

![可靠临界宽随数值工作量和耗时](critical_width_work_and_time.png)

图显示包括未定查询的全部资源轨迹；未发生有效判号时，已有临界括号保持不变。左图计数的是跨查询终态叶数累计，右图是同次校准的时间；两者不是仿真预算曲线。不同计数项可能重叠，不能相加成等价调用次数。

| p | 旧端点加载与身份核对秒数 | 几何准备秒数（已含在计算中） | 校准计算秒数 | 延迟转换及写入秒数 | 停止原因 |
|---|---:|---:|---:|---:|---|
| 1 | 0.006226 | 0.003652 | 0.434721 | 0.177401 | critical_precision_met |
| 2 | 0.091450 | 0.002986 | 38.960044 | 5.924480 | critical_precision_met |

旧端点读取、输出转换、写文件及后续独立核查在数学计算上限外单列；几何准备已包含在计算时间内，不能重复相加。核查来源/证据及整个执行过程耗时另见 protocol.json 和 summary.json。此次同机各一次耗时不构成重复测速结论。若时间先触发，65536叶并未耗尽；失败或超时都不证明统计不可能。未来固定公共校准若复用，应同时报告首次未摊销开销、实际复用次数和相应摊销开销。

| p | 数值工作计数项 | 次数 |
|---|---|---:|
| 1 | all_attempts.activity_verification_attempts | 163 |
| 1 | all_attempts.center_function_attempts | 163 |
| 1 | all_attempts.critical_enclosure_attempts | 163 |
| 1 | all_attempts.first_derivative_bound_attempts | 25 |
| 1 | all_attempts.full_gaussian_moment_attempts | 163 |
| 1 | all_attempts.moment_anchor_attempts | 163 |
| 1 | all_attempts.moment_remainder_attempts | 163 |
| 1 | all_attempts.node_enclosure_attempts | 163 |
| 1 | all_attempts.positive_part_moment_attempts | 25 |
| 1 | all_attempts.range_fallback_attempts | 25 |
| 1 | all_attempts.survival_interval_requests | 326 |
| 1 | all_attempts.switch_correction_attempts | 25 |
| 1 | all_attempts.taylor_enclosure_attempts | 138 |
| 1 | committed_critical_enclosures | 163 |
| 1 | first_derivative_peak_cache_hits_since_initialization | 24 |
| 1 | first_derivative_peak_cache_misses_since_initialization | 1 |
| 1 | node_enclosure_count | 163 |
| 1 | normal_density_cache_hits_since_initialization | 301 |
| 1 | normal_density_cache_misses_since_initialization | 25 |
| 1 | normal_endpoint_cache_hits_since_initialization | 627 |
| 1 | normal_endpoint_cache_misses_since_initialization | 25 |
| 1 | response_calls | 0 |
| 1 | sf_scalar_cache_hits_since_initialization | 317 |
| 1 | sf_scalar_cache_misses_since_initialization | 335 |
| 1 | simulation_calls | 0 |
| 2 | all_attempts.activity_verification_attempts | 4059 |
| 2 | all_attempts.center_function_attempts | 4059 |
| 2 | all_attempts.critical_enclosure_attempts | 4059 |
| 2 | all_attempts.first_derivative_bound_attempts | 1610 |
| 2 | all_attempts.full_gaussian_moment_attempts | 4059 |
| 2 | all_attempts.moment_anchor_attempts | 4059 |
| 2 | all_attempts.moment_remainder_attempts | 4059 |
| 2 | all_attempts.node_enclosure_attempts | 4059 |
| 2 | all_attempts.positive_part_moment_attempts | 6440 |
| 2 | all_attempts.range_fallback_attempts | 1610 |
| 2 | all_attempts.survival_interval_requests | 8118 |
| 2 | all_attempts.switch_correction_attempts | 1610 |
| 2 | all_attempts.taylor_enclosure_attempts | 2449 |
| 2 | committed_critical_enclosures | 4059 |
| 2 | first_derivative_peak_cache_hits_since_initialization | 1609 |
| 2 | first_derivative_peak_cache_misses_since_initialization | 1 |
| 2 | node_enclosure_count | 4059 |
| 2 | normal_density_cache_hits_since_initialization | 16123 |
| 2 | normal_density_cache_misses_since_initialization | 113 |
| 2 | normal_endpoint_cache_hits_since_initialization | 32359 |
| 2 | normal_endpoint_cache_misses_since_initialization | 113 |
| 2 | response_calls | 0 |
| 2 | sf_scalar_cache_hits_since_initialization | 6891 |
| 2 | sf_scalar_cache_misses_since_initialization | 9345 |
| 2 | simulation_calls | 0 |

计数保存所有新查询节点，已退出查询的缓存差分在查询结束时冻结，再延迟保存完整树。共享缓存可能改变实际计算量；命中/未命中均如实保留。

全量独立数学校核见 [独审结果](../../reviews/reliable_quantile_inversion_output_independent_audit.json)。精确树/代数复核和90位特殊函数检查范围分开；高精度检查不冒充第二份向外算术证明。旧七项完成参考和三项未完只保留原身份，新中点并非原参考条件，不能说旧参考已直接核对这些新查询；新增参考积分0。

之前二维五点面板中c=0/2未达旧精度的事实保持不变。原N3125实验的90%安全质量成功16/64、16/64、5/64也未改变，不能以低维临界值成功宣称质量研究或OR投稿已完成。投稿主文及电子补充材料保持原稿；内部版本、执行记录和审计语言只保留于复现档案。
