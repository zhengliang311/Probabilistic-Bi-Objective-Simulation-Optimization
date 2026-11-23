# 最终结果同步说明

仅在 GPU2 完成全部合并后使用；不读取中途效果，不新增仿真。结果根为 `/home/erzhu419/shetmoo_revision_20261123/merged`，下列位置均相对该根。主文及 EC 原有受影响的性能表已移除，以下资产补回对应结果段、图表及最终摘要和结论。

| 最终小型资产 | 主文与 EC 对应内容 |
|---|---|
| `results_phase4_20seeds/phase4_summary.csv`、`phase4_wilcoxon_holm.json` | 主文第6节：N=500 主表、预算变化、质量—风险—计算成本；EC：十题×三预算×八方法全部单元。|
| `results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv` | 主文组件比较与 EC 全24行：复制数、结构、尾调整及联合分配干预。派生行不算额外独立重复。|
| `results_ed24_v23_20seeds/ed24_full_summary.csv`、`ed24_wilcoxon_holm.json` | 主文急诊案例；EC 三预算全部方法。严格5%为主，6.5%作敏感性。|
| 同目录 `ed24_gamma_sweep_summary.csv` | EC 终端阈值敏感性，五行含默认0.72；不据结果重新选默认阈值。|
| `results_microgrid24_caiso2024_20seeds/microgrid24_full_summary.csv`、`microgrid24_wilcoxon_holm.json` | 主文微电网案例及 EC，保留 Pooled 和 GaussPlugin。|
| `paired_primary_differences.csv` | 逐种子配对差值和离散程度；Holm 比较族为每一问题／预算内 S-HetMOO 与其他方法的比较。|
| `original_to_revision_changes.csv`、`MERGE_SUMMARY.json` | 修订和复现记录，不进入论文叙事。|

图1是四个既定问题的三预算曲线，误差棒为标准误；图2实际为 N=800 的同十题平均，文件名中的 `n500` 不代表内容；图3是策略对照，不是独立因果识别；图4是两案例×三列的严格HV、误纳比例、设计违约率，5%参照线仅用于最后一列。图文件在 `/home/erzhu419/shetmoo_revision_20261123/paper/figures`。仅复制最终小表及图，不拉模型或原始响应。

## 补充小表

由 GPU2 在完整合并后运行：

```bash
cd /home/erzhu419/shetmoo_revision_20261123/source
/home/erzhu419/shetmoo_venv/bin/python -m paper.summarize_publication_details \
  --results-root /home/erzhu419/shetmoo_revision_20261123/merged
```

默认写入 `merged/publication_details/`：

- `synthetic_recommendations.csv`：240行，逐问题／预算／方法的 `n_rec`、`n_feas`、`max_viol` 的记录数、均值、样本标准差、最小值、最大值，以及空推荐运行数、`igd_n_recorded`。`max_viol` 是最大正机会裕量，不是违约概率。现有IGD仅对有真可行返回的运行取均值，新增字段只记录其有效分母；零HV和零可行数仍进入原有全运行均值。
- `shetmoo_saved_allocation.csv`：36行，只汇总合成题和两工程案例中 S-HetMOO 实际保存的 `s2_new/s2_rep/s3_ocba`：记录数、均值、样本标准差、范围和总数。不推测其他基准的 `n_unique`。
- `engineering_evaluation_costs.csv`：52行，包括两案例全部方法／预算和四个额外急诊阈值。输出来源、优化调用、独立评价调用、总物理调用、推荐数及分别记录的优化／独立评价时间。默认0.72来自主比较，不重复计入阈值运行；复用历史行的成本不是本轮新增调用。

所有字段以 `_n_recorded` 明示分母，统计量只使用已记录值；未记录时留空，不填零。总数仅在该组每个运行均记录该字段时输出；仅一个记录时样本标准差留空。历史复用记录若没有独立评价计时，该列保持空，不估算。

现有合成汇总在无真可行解时将IGD写为 `None`，CSV中为空，不生成 `NaN`；完整合并已拒绝非有限性能指标。TeX保留这个约定，并对不足20次的IGD与其他缺失统计显示有效分母；全部缺失显示 `-- (n=0)`。不将零解的HV或可行数改成缺失，也不以宽泛的非有限值替换掩盖异常。

## 结果解释

逐问题、逐预算保留 R1 质量优势、小预算 SAAS 优势、谱置乱退化、Homo-Null 代价、偏态残余风险、Pooled 优势及任何新增不利结果；这些历史现象是否仍成立须由完整修复结果决定。不能用跨题平均、显著比较计数或平均违约率替代具体效应和逐设计风险。交通失败数值只作为主文现有历史试验；EC Phase0 历史表保留。最后据完整结果限定摘要与结论，不扩展当前实验范围。

## 固定 TeX 表格

在上述补充小表完成后，由 GPU2 运行：

```bash
"$PYTHON" -u -m paper.generate_result_tables --results-root "$REV_ROOT/merged"
```

默认输出 `merged/publication_tables/`。只格式化现有均值、SD、配对检验和调用记录，不重新计算统计检验或排名。以下安排在看到修复结果前已固定：

- 主文 `main_synthetic.tex`：既定四题 HD-Sparse-50、HD-Nonlin-20、HD-Skewed-20、Homo-Null-20，N=500，八方法的可行HV均值±SD和误纳比例。
- 主文 `main_engineering.tex`：急诊N=500、微电网N=800，八方法的严格5%经验可行HV均值±SD和误纳比例。主文仅此两张结果表；组件比较全放EC。
- EC `ec_synthetic.tex`：十题×三预算×八方法，HV、IGD、误纳、最大正机会裕量、推荐数、真可行数、固定面板方差误差及优化时间。
- EC `ec_pairwise.tex`：原有全部逐问题／预算配对效应与Holm调整结果，不增加比较族。
- EC `ec_components.tex`：完整24行既有消融和敏感性。
- EC `ec_engineering.tex`、`ec_threshold.tex`：两案例全预算、5%与6.5%口径、逐设计风险和既定五阈值。
- EC `ec_allocation.tex`、`ec_costs.tex`：实际保存的S-HetMOO分配与工程调用成本。未记录项以破折号显示，记录分母不足时明示，不填零。

最终将九个TeX片段小量拉回 `paper/revision_20261123/tables/`。主文在第6节与工程案例末尾分别 `\input{tables/main_synthetic.tex}`、`\input{tables/main_engineering.tex}`。EC增加 `longtable` 宏包，在完整结果部分依次输入七个 `ec_*.tex` 片段；`ec_synthetic.tex` 提供 P1–P10 对照。用新目录为工作目录编译并检查最终表宽及跨页。表中误差为SD，与图的SE明确区分。

1320个未受影响历史记录复用；共享CPU集群本轮曾出现已修复的跨周期CPU预留漏计，未重启计算。这个执行事实只进复现记录。论文将历史计时和共享CPU条件的限制集中在成本解释中说明一次；墙钟时间仅作开销描述，不据此单独宣称严格受控的倍数加速，也不重开运行时间实验。
