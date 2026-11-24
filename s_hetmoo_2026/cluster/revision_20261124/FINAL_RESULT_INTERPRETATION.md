# 终端复制计数修订后的结果判读

日期：2026-11-24。本文为修订与复现档案；比较基线为保留的 `b168265`。

## 本轮回答的问题与完成情况

本轮只检验：终端复制优先级和二项否决同步使用最新复制数、超限数后，已有可行帕累托质量、风险及评价成本结论是否保持。候选机制、预算、阈值、推荐规则和随机流沿用冻结方案，修正后的结果用于收束论文主张。[研究方案](../../Research_Plan_Revision_20261124.md)

240片、1920次受影响运行已全部完成；合并保留4360条未受影响记录和160条零新增评价的等价派生记录，共6440条。未决、损坏、孤立及冲突重复记录均为0，160组跨表对应记录无不一致。GPU2分析任务实际退出码为0。[合并摘要](../../results_revision_20261124/MERGE_SUMMARY.json)、[退出记录](receipts/analysis_t37452.exit)

本轮实际新增成本为 **1,012,000次优化评价＋2,638,000次独立OOS评价＝3,650,000次物理评价**；历史复用记录的2,324,000次优化评价及5,405,000次OOS评价另列，不计为本轮新增成本。HPC与GPU2的182/58片完整覆盖原清单，逐片身份、8/8计数和成本核对通过。[完成元数据](receipts/all_shards_metadata_contract.json)、[合并摘要](../../results_revision_20261124/MERGE_SUMMARY.json)

## 合成问题：主要优势保持，复制优势须收缩

在N=800的九个异方差问题上，S-HetMOO相对Pooled-S-MOO的可行HV均通过现有配对Wilcoxon–Holm检验，最大校正p为0.00166。相对BoTorch，在八个未打乱结构的异方差问题上为7胜、1未拒绝；相对SAASBO，在全部十题上为5胜、1负、4未拒绝。跨十题平均归一化HV为95.893%，Pooled为90.900%；这些是描述性均值，应与逐问题结果共同呈现。[现成统计汇总](../../results_revision_20261124/publication_details/prose_statistics.json)、[逐问题配对结果](../../results_revision_20261124/results_phase4_20seeds/phase4_wilcoxon_holm.json)

R1反例仍然成立：N=800时S-HetMOO相对R1为0胜、2负、8未拒绝，两项显著劣势为打乱结构的HD-Spectral-30-Permuted和Het-RZDT5-Smooth。R1跨题平均归一化HV为95.933%、CVR为1.967%，S-HetMOO分别为95.893%、2.548%。这组证据不支持复制分配普遍提高质量或降低误纳。[现成统计汇总](../../results_revision_20261124/publication_details/prose_statistics.json)

结构适配也是实质条件：N=800时，打乱结构题的S-HetMOO归一化HV为0.9163，低于BoTorch的0.9574和SAASBO的0.9433，校正p分别为0.00001和0.00040。同方差Homo-Null-20上，S-HetMOO为0.9380、Pooled为0.9463，差异未显著（校正p=0.30341）。保留这些反例，可将优势准确限定为适合当前特征共享与噪声学习结构的问题。[合成汇总](../../results_revision_20261124/results_phase4_20seeds/phase4_summary.csv)、[配对结果](../../results_revision_20261124/results_phase4_20seeds/phase4_wilcoxon_holm.json)

## 工程问题：有质量收益，也有明确风险与成本权衡

下表均为S-HetMOO在N=800的现成汇总。严格HV衡量按OOS风险估计及5%阈值判为可行的子集覆盖；严格CVR是返回设计中判为不可行的比例的跨运行平均；“全部推荐可行”是整组推荐均可行的运行比例。HV、CVR与该运行比例不是同一指标，CVR也不是单个设计的物理违约概率。

| 问题 | 严格OOS HV | 严格CVR | 全部推荐可行 | 平均推荐数 | 平均OOS评价数 |
|---|---:|---:|---:|---:|---:|
| 急诊 | 0.60000 | 24.93% | 20% | 11.50 | 11,500 |
| 微电网 | 0.01329 | 22.50% | 70% | 1.45 | 1,450 |

急诊N=800相对BoTorch的严格HV为0.6000对0.4230，校正p=0.01014；相对Tan和MORBO也有显著优势。与R1（0.6060）、Pooled（0.5892）及SAASBO（0.5582）的差异未显著。最坏运行中最大物理违约概率的OOS估计为38.3%，因此较高可行子集HV并不等于返回集合满足机会约束。[急诊汇总](../../results_revision_20261124/results_ed24_v23_20seeds/ed24_full_summary.csv)、[配对结果](../../results_revision_20261124/results_ed24_v23_20seeds/ed24_wilcoxon_holm.json)

微电网N=800相对MORBO、Tan和hetGP的严格HV优势显著；相对BoTorch的均值提高约46.37%，但校正p=0.55254，不能写成显著优势。Pooled的严格HV为0.01775、严格CVR为6.25%、全部推荐可行为90%，是重要反例；R1的严格HV为0.01604，亦高于S-HetMOO均值。这两项HV差异均未显著。[微电网汇总](../../results_revision_20261124/results_microgrid24_caiso2024_20seeds/microgrid24_full_summary.csv)、[配对结果](../../results_revision_20261124/results_microgrid24_caiso2024_20seeds/microgrid24_wilcoxon_holm.json)

推荐数差异带来真实评价成本差异：N=800时R1在急诊和微电网的平均OOS成本分别为18,450和36,450，S-HetMOO为11,500和1,450。可以报告该质量—风险—评价成本权衡；这里比较的是相同优化预算，不能改称相同总物理评价预算的比较。[现成成本对照](../../results_revision_20261124/publication_details/prose_statistics.json)

## 相比b168265改变了什么

合成优势的主体未被推翻，但一项复制优势需要撤回：Het-RZDT2、N=800相对R1的原校正p=0.04405；本轮均值差仍为正0.0573，校正p却为0.13273。原有“这一配置显著优于R1”的结论不再成立。[原配对结果](../../results_or_v3_20261123/merged/results_phase4_20seeds/phase4_wilcoxon_holm.json)、[新配对结果](../../results_revision_20261124/results_phase4_20seeds/phase4_wilcoxon_holm.json)

工程变化有利有弊：急诊严格HV在N=300/500/800分别由0.4186/0.4533/0.6046变为0.3451/0.5409/0.6000；对应严格CVR由27.38%/46.31%/25.84%变为45.18%/27.77%/24.93%。N=800最坏运行最大违约概率估计由12.5%变为38.3%，必须保留。微电网N=800严格HV由0.01390变为0.01329，严格CVR由27.68%降至22.50%，最坏运行最大违约概率估计由20.2%降至8.8%；不能将修复解释为质量与风险同时单调改善。[原急诊](../../results_or_v3_20261123/merged/results_ed24_v23_20seeds/ed24_full_summary.csv)、[新急诊](../../results_revision_20261124/results_ed24_v23_20seeds/ed24_full_summary.csv)、[原微电网](../../results_or_v3_20261123/merged/results_microgrid24_caiso2024_20seeds/microgrid24_full_summary.csv)、[新微电网](../../results_revision_20261124/results_microgrid24_caiso2024_20seeds/microgrid24_full_summary.csv)

## 解释范围与下一步

每配置仍为原20个相同种子的正确性重跑，OOS随机流也沿用原规定；这不是新的一批独立确认。跨版本变化反映修正后整条自适应路径，不提供额外的单机制消融结论。运行时间混合了复用结果与不同执行环境，不据此提出严格加速倍数。严格5%终点与6.5%敏感性终点分开报告，固定样本量的二项结论不解释为自适应推荐集合的安全保证。

现有证据已足以进入论文收束：保留异方差结构共享的有条件收益，明确R1、Pooled、同方差和结构打乱反例，更新工程风险、推荐数、实际OOS成本及配对显著性；同步完成既定理论范围修订、主文和补充材料的数据对应与重建。下一步是完成这套有限主张的论文，而不是追加种子、改阈值或扩展新实验。本档案只读取服务器已生成的小型汇总，没有在本地重算正式统计。
