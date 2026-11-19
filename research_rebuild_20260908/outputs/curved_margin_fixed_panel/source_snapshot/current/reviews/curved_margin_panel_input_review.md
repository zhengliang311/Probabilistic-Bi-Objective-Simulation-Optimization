# 固定240条曲线余量诊断：输入和来源审计设计

2026-09-09。此文件是新面板执行前的独立输入核查与审计设计，不是240条输出已经通过的报告。完整阅读 `curved_margin_fixed_panel_next_task.md`，只读旧输入及新几何/条件接口；没有修改producer、旧结果、旧积分或科技稿件，没有读取仿真响应。

## 1. 已完成的旧输入核对

新独立脚本 `reviews/audit_curved_margin_panel.py` 只用标准库和Fraction重写32个公开尺度、目标、完整精度顺序及T。输入检查实际通过，结果为 `reviews/curved_margin_panel_inputs_independent_check.json`。没有新增CDF包络或重算历史积分。

| 输入 | 实际结构 | 取值与配对 |
|---|---|---|
| `outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json` | 48条list | 唯一键(world,budget,Fraction(rho))；U在inversion.success_probability_upper_exact |
| `outputs/constructive_attainment_diagnostic/results.json` | 60条list，48quality+12nonempty | 仅取kind=quality的48条，同键；完整覆盖且达标I在coverage_event_probability_interval |
| `reviews/location_scale_margin_quality_diagnostic.json` | dict，rows含24条，另含worlds与原高精度参照 | 唯一键(world_index,Fraction(kappa))；含0及五个正余量；所有并列与空组合保留 |
| `reviews/margin_existing_sources_check_20260909.json` | dict，24条规范化rows | world字段及source_parameter/H0/H_kappa/全部并列，与原表精确一致 |

独立核查所有48个共同质量身份的源参数、H0、rho H0、固定采样键与有理T完全一致；旧完整积分中的信息U、下端和gap算术一致。原24行的H0、H_kappa、可行键及全部并列与旧独立报告一致，旧来源摘要链也一致。旧完整60条的12个非空事件不能错误加入新质量配对。

固定面板为原四世界×N{12,24,32}×kappa{1/200,1/100,1/50,3/100,1/20}×rho{1/2,4/5,9/10,1}，恰好240条。完整键应按该确定顺序产生，数值身份必须使用精确有理数而非float字面字符串。240条都不是独立随机试验。

## 2. 分位记录的精确合同

拟定 `quantile_records.json` 为五条list，按固定kappa顺序。每条记录kappa、target、r_exact、r_CDF_interval、初始括区及两个端点CDF、最终括区/精确宽度、初始括区证明标记、有效二分次数、停止理由、正事件可用性及完整trace。

trace每步至少有step、left_before、right_before、midpoint、cdf_interval、action、left_after、right_after。独立审计将用Fraction重建：共同初始区间[z_plus,2]；mid恰为两端均值；仅CDF.upper≤target时提高left，仅CDF.lower>target时降低right；未定必须立即停止并保留此前已证区间。最终r必须等于已证left，不能使用midpoint或拟合后的另一个r。

完成40次有效二分时宽度精确为初始宽度/2^40并小于1e−12。提前停止只能保存实际宽度，不能冒称达到该精度；但若此前left>z_plus且CDF条件已证，仍保留合法保守r的可用性。初始括区未证、最终left=z_plus与CDF提前未定应有不同理由，不能统称为算法失败。

五个r只允许依赖kappa和固定分位规格。同一kappa在所有世界/N/rho必须共享同一r。统一保存事件 `all_quantiles_saved` 应含五条文件摘要，并在任何 `condition_started` 之前；逐条读入或事后改写一个r都不能满足此合同。

## 3. 每条条件和积分记录

runner拟定 `results.json` 为240条list；每条含condition_id、world/budget/kappa/rho、source_parameter、sampling_keys、precision_exact、完整geometry、quantile_index、r_status、quality_status、integral_id/path/evaluated/reused、safe_success_lower_exact、curve_event_probability_interval和旧输入comparison。

完整geometry应保存每点CDF状态、base/margin的proven/possible集合及HV上下界、全部公开尺度阈值、实际见证与最小尺度、正质量与分位状态。只要geometry被记录为已证，就应能独立验证实际组合非空、完整键合法、真余量已证、HV正且达到rho H0_U。最高proven阈值不得因rho不同或缓存复用被替换成某个任意H_kappa最优代表；possible仅诊断。

几何或r条件不通过时仍必须保留该行，积分身份/path为null、evaluated=false且无虚构积分；safe下界保守0，理由明确。若提前停止的分位仍给出已证可用left，不得仅因40步未满删除合法条件。对实际积分未收敛的行，保留有效L而不宣称精度通过。

`integration_records/<id>.json` 应保存完整精确integration_identity、其规范化signature及纯core原始integration。身份至少包含N/nu、T、s_min、r、t/c/z_plus、容差、最大叶数、截止256和算术精度。仅相同身份可复用；world/rho的条件身份仍各自保留。不能仅凭quantile_index或显示用近似尺度复用。

每个积分的原记录须包括初始分段/初始包络、全部split_trace、final_leaves、可靠区间、宽度、尾项和converged。来源审计用有理算术复核完整分区、每次最大不确定性选择及最左破并列、父区间移除/子区间加入、最终精确合计和尾部计入；不重跑积分函数。另行独立数学审查负责CDF和导数包络的数学有效性。

## 4. 保存顺序与来源

正式source_snapshot必须先于五个r和条件计算建立，协议明确固定240身份、五个分位规格、模型/预算/目标、精度和预期成本。当前输入及每个源码快照的摘要均应匹配协议；路径必须保持在源快照或研究目录内，不接受路径穿越。

执行事件需能验证：来源/协议先保存，全部五个分位统一保存后才开始首条件，积分仅在缓存未命中时实际计算、持久保存后才被行引用，全部240行保留且最终保存。缓存复用和未计算行不能增加实际积分次数；每个条件只能开始一次，没有按结果重试、换r或删行。

报告的条件行、积分涉及行、唯一积分、缓存命中、未计算行、收敛和未收敛数量均须从原240行与事件独立重算。零仿真/重放/确认声明须与producer数据流一致，而不只依赖JSON计数。

## 5. 容易误判的比较

旧KL的U按同世界/N/rho/容量三/完整域及每点最多一次的总调用制度配对，一个旧U对应五个kappa条件。kappa不改变实际机会要求beta=0.9，不生成新的信息实验。

新已证safe L若大于适用KL U，或大于相同目标/规则旧完整覆盖积分I的可靠上端，才构成需要停止核查的可靠冲突。若新事件上端超过旧完整积分上端，但两区间重叠，不是理论矛盾；上端之间不能直接比较真概率大小。旧完整I的上端也不是实际算法成功U。

原margin表只是独立来源及几何参照。即使它记录了精确最优值，producer也不能用它覆盖新CDF未定并强行接受；应保留不一致/未定说明。根代理另行完成的15项合成几何合同测试属于实现正确性，不计作240面板输出或独立样本。

当前仅旧输入检查已通过。最终240行、五个分位、来源、事件、缓存及积分结构的审计结论应在正式输出完整生成后另写，不提前预判结果。
