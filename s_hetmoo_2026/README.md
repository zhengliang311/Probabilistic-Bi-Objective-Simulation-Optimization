# 当前投稿入口：OR-v13 零仿真全量统计修正与 *Operations Research* 终稿精修（2026-12-25）

基于 `30f27f0`（`OR-v12`）与独立审阅（[交付总入口](../reviews/review_30f27f0_20261201/DELIVERY_README.md) · [完整评审](../reviews/review_30f27f0_20261201/Review_30f27f0_20261201.md) · [改进方案](../reviews/review_30f27f0_20261201/Improvement_Plan_30f27f0_20261201.md) · GPU2 `t43832` 回执），制定并落地六阶段零仿真精修管线（[研究修订方案与执行管线](Research_Plan_and_Pipeline_ORv13_20261225.md)）：**新增仿真与求解器逻辑改动均为 `0`**（`OR-v4..v12` 全部历史目录及原始实验结果只读保留），主文与 EC 不含任何未发表参考稿件的引文、算法、比较器或实验结果：

- **最终投稿主文与补充材料（[paper/or_v13_20261225/](paper/or_v13_20261225/)）**：[主文 PDF（35 页；正文 27 页 + 文末表 3 页 = 非文献 30 页 + 参考文献 5 页；73/73 精确双射）](paper/or_v13_20261225/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料 PDF（35 页；编号 A.1–A.4 / B.1–B.6 / C.1–C.2；Tables A.1 & C.1–C.21；14/14 精确双射）](paper/or_v13_20261225/S_HetMOO_Electronic_Companion.pdf) / [三层复现说明](paper/or_v13_20261225/REBUILD.md) / [*OR* 投稿信草稿（保留 4 处作者事实占位）](paper/or_v13_20261225/Cover_Letter_OR_Draft.md)
- **可追溯修订、零硬编码 Holm 全量审计与端到端重建脚本**：[`30f27f0 → OR-v13` 逐项修改报告与审阅研判](Revision_Report_30f27f0_to_ORv13_20261225.md) / [机器生成零仿真对照、全量 11 项 Holm 变化与 SHA-256 账本](cluster/or_v13_20261225/comparison_30f27f0_to_or_v13.md) / [端到端零仿真资产与 Holm 审计脚本](paper/generate_or_v13_assets.py) / [符号、公式与首现缩略语审计（37 组 / 390 对象族 / 94 显示块 / 54/54 简称 0 失败）](Symbol_Formula_Acronym_Audit_ORv13_20261225.md)
- **同步核验回执（全部 `exit 0`）**：Lean 4.36.0 **9/9**（0 `sorry`）[S_HetMOO_Proofs.lean](paper/or_v13_20261225/S_HetMOO_Proofs.lean) · SymPy 7 类符号与特殊函数核对 + 25×8×8 ARD UK [SYMBOLIC_PROOF_AUDIT.json](paper/or_v13_20261225/SYMBOLIC_PROOF_AUDIT.json) · 14 项总检器 **`PASS`（0 issues，0 未发表残留，0 工程日志词）**[verify_or_v13_manuscript.py](paper/or_v13_20261225/verify_or_v13_manuscript.py) · 自动对照器 **`PASS`（11/11 Holm 变化与 GPU2 `t43832` 误差 `0.0`）**

本轮核心升级：(1) 端到端修复 `DISPLAY_PROB` 并以全自动 588→516 项 Holm 审计（全部 11 项状态变化，含 6 项不利变化）取代旧硬编码 3 项列表，配对表升级 4 位小数 $p$ 值并同步正文严格上界；(2) 补引 `Zitzler2000`、`Herzel2021`（*IJOC*）、`MullerDay2019`（*IJOC*），EC §C.1 采用零冲突归一化坐标 $\check{x}_j$ 分通道逐行给出 P1–P3 真实响应定义，Table A.1 改写为 `Tail-rule constants` 并逐行显示四项尾校准条件；(3) 主文补齐 §§3–4 及 §5.1 引领段、拆出六处逐行公式与机理阐释，EC Appendix A 升级正式编号 `A.1–A.4`，按 4 条去防御化铁律全面精炼正文与 EC 叙事并完成 `OR-v12` 报告 4 项勘误。投稿前尚余 Stage E 作者事实项（投稿信 4 处方括号声明、代码/数据实际链接、EC 适用版式及作者据实确认的历史来源说明）。

---

# 历史归档：30f27f0 独立审阅副本与 OR-v12 提交入口（2026-12-01）

以下保留 `30f27f0` 独立审阅副本（`paper/review_revision_30f27f0_20261201/`，已由 `paper/or_v13_20261225/` 完整吸纳并进一步升级替代）与原 `OR-v12` 及更早版本历史记录；原 `OR-v12` 报告统计变化与两处源码定位已补充勘误，统一以 `OR-v13` 为准。

---

# 当前投稿入口：OR-v12 零仿真终审收口与全已发表文献纯净定稿（2026-12-01）

基于 `9be3b7c`（`OR-v11`）及独立审阅（[交付总入口](../reviews/review_9be3b7c_20261201/DELIVERY_README.md) · [完整评审](../reviews/review_9be3b7c_20261201/Review_9be3b7c_20261201.md) · [改进方案](../reviews/review_9be3b7c_20261201/Improvement_Plan_9be3b7c_20261201.md)），完整吸纳第一类全部修订并**从主文、电子补充材料、全部图表、参考文献、投稿信与伴随文件中彻底清除未发表前身参考稿件的全部算法、比较器、缩略语、引文与命名痕迹**（仅将其作为写作范式参考）；**新增仿真与求解器逻辑改动均为 `0`**（`OR-v4..v11` 全部历史目录及原始实验结果只读保留）：

- **最终洁净投稿主文与补充材料（[paper/or_v12_20261201/](paper/or_v12_20261201/)）**：[主文 PDF（35 页；正文含文末表 30 页 + 参考文献 5 页；70/70 100% 已发表文献双射）](paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料 PDF（34 页；Tables A.1 & C.1–C.21；13/13 100% 已发表文献双射）](paper/or_v12_20261201/S_HetMOO_Electronic_Companion.pdf) / [三层复现说明](paper/or_v12_20261201/REBUILD.md) / [*OR* 投稿信草稿（保留 4 处作者事实占位）](paper/or_v12_20261201/Cover_Letter_OR_Draft.md)
- **可追溯修订、零仿真重算与自动对照账本**：[`9be3b7c → OR-v12` 逐项修改记录与零未发表残留收口报告](Revision_Report_9be3b7c_to_ORv12_20261201.md) / [机器生成零仿真对照、零泄露扫描与 SHA-256 账本](cluster/or_v12_20261201/comparison_9be3b7c_to_or_v12.md) / [5 项已发表外部基线零仿真重算与图表生成脚本](paper/generate_or_v12_assets.py) / [符号、公式与首现缩略语审计（37 记号组 / 388 语义对象族 / 78 显示块 / 53/53 简称 0 失败）](Symbol_Formula_Acronym_Audit_ORv12_20261201.md)
- **同步核验回执（全部 `exit 0`）**：`pytest` **23/23**（`s_hetmoo/test_s_hetmoo.py`）· Lean 4.36.0 **9/9**（0 `sorry`）[S_HetMOO_Proofs.lean](paper/or_v12_20261201/S_HetMOO_Proofs.lean) · SymPy 7 类符号与特殊函数核对 + 25×8×8 ARD UK [SYMBOLIC_PROOF_AUDIT.json](paper/or_v12_20261201/SYMBOLIC_PROOF_AUDIT.json) · 13 项总检器 **`PASS`（0 issues，0 未发表残留）**[verify_or_v12_manuscript.py](paper/or_v12_20261201/verify_or_v12_manuscript.py)

本轮核心收口：整合 EC 式 `(A.7)` 完整尾校准规则及第 4 信赖域标量化正常回退分支；补齐 EC Table A.1 `Tail calibration` 固定常数行并统一 EC §B.3 Proposition 2 标题；移除未发表比较器并收口为 5 项已发表同行评议外部基线（P1–P3 展示名规范为 `Het-ZDT1 / Het-ZDT2 / Het-ZDT5-Smooth`，汇报去重运行 `6,280` 次、部署调用 `11,447,000` + 轨迹诊断 `5,858,000` = `17,305,000` 总调用），基于全精度配对 Wilcoxon 记录重算 20 种子及 15 种子 Holm 校正 $p$ 值并 100% 诚实披露全部 3 处边界变化（含 2 处新增临界不利项）；同步修正 `OR-v11` 修订报告 4 处偏宽表述。投稿前尚余第二类 Stage E 作者事实项（投稿信 4 处方括号声明、代码/数据实际链接及 EC 模板版式确认）。

---

# 历史归档：9be3b7c 独立审阅副本与 OR-v11 提交入口（2026-12-01）

以下保留 `9be3b7c` 独立审阅中间副本（`paper/review_revision_9be3b7c_20261201/`，已由 `paper/or_v12_20261201/` 完整收口替代）与原 `OR-v11` 及更早版本历史记录：

- [9be3b7c 完整评审 MD](../reviews/review_9be3b7c_20261201/Review_9be3b7c_20261201.md) / [分阶段改进方案 MD](../reviews/review_9be3b7c_20261201/Improvement_Plan_9be3b7c_20261201.md) / [交付总入口](../reviews/review_9be3b7c_20261201/DELIVERY_README.md)

# 保存的提交入口：OR-v11 投稿前零仿真终审收口定稿（2026-12-01）

基于 `b72d1f1`（`OR-v10`）独立全面评审（[交付总入口](../reviews/review_b72d1f1_20261130/DELIVERY_README.md) · [完整评审](../reviews/review_b72d1f1_20261130/Review_b72d1f1_20261130.md) · [有界修订方案](../reviews/review_b72d1f1_20261130/Improvement_Plan_b72d1f1_20261130.md)）及投稿前视觉/脚本/文档全量收口，**新增仿真与算法逻辑改动均为 `0`**（所有 `OR-v4..v10` 历史目录及原 20 种子实验结果原样只读保留）：

- **最终洁净投稿主文与补充材料（[paper/or_v11_20261201/](paper/or_v11_20261201/)）**：[主文 PDF（35 页；正文含文末表 30 页 + 参考文献 5 页；71/71 双射）](paper/or_v11_20261201/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料 PDF（35 页；Tables A.1 & C.1–C.21；16/16 双射）](paper/or_v11_20261201/S_HetMOO_Electronic_Companion.pdf) / [复建说明](paper/or_v11_20261201/REBUILD.md) / [*OR* 投稿信草稿（双盲谱系披露）](paper/or_v11_20261201/Cover_Letter_OR_Draft.md)
- **可追溯修订、自动对照与复算依赖**：[`fb3ac0f / b72d1f1 → OR-v11` 逐文件修改报告与科学依据](Revision_Report_b72d1f1_to_ORv11_20261201.md) / [机器生成零仿真修改对照与 AST 不变性核验表](cluster/or_v11_20261201/comparison_b72d1f1_to_or_v11.md) / [零仿真复算脚本、回执与 SHA-256 账本目录](cluster/or_v11_20261201/) / [符号、公式与简称全量扫描（37 组 / 76 显示块 / 55/55 简称 0 失败）](Symbol_Formula_Acronym_Audit_ORv11_20261201.md) / [无碰撞 Fig. 3 自包含复现脚本](paper/generate_or_v11_closure_assets.py)
- **同步核验回执（全部 `exit 0`）**：`pytest` **23/23**（`s_hetmoo/test_s_hetmoo.py`）· Lean 4.36.0 **9/9**（含 `working_precision_variance_contraction`，0 `sorry`）[S_HetMOO_Proofs.lean](paper/or_v11_20261201/S_HetMOO_Proofs.lean) · SymPy 7 项残差 `0` + 25×8×8 ARD UK [SYMBOLIC_PROOF_AUDIT.json](paper/or_v11_20261201/SYMBOLIC_PROOF_AUDIT.json) · 13 项总检器 **`PASS`（0 issues）**[verify_or_v11_manuscript.py](paper/or_v11_20261201/verify_or_v11_manuscript.py)

本轮核心收口：更正 Stage-0 先导口径并新增 15 种子剔除敏感性（EC Table C.21）、补齐轨迹诊断 OOS 调用总账（`13,120,000 + 5,858,000 = 18,978,000`，EC Table C.20）、明确工作精度组合规则与 ARD 残差似然目标、补强 DKW/2D HV 证明、核对 71 条引文并恢复 `Anonymous2023Working`（VEPM 直接前身）、重绘无图例碰撞与标准 en-dash 的 Fig. 3、拆正 EC Table C.11/C.12 表注与 Table C.21 小数精度、清除正文残余套话并同步源码 6 行过时注释与全部伴随核验脚本。中间外部审稿副本 `paper/review_revision_b72d1f1_20261130/` 已由 `paper/or_v11_20261201/` 完整收口替代。

以下保留原 `b72d1f1`（`OR-v10`）及更早版本入口作为历史记录；原 `OR-v10` 报告中的先导门控与成本口径已附加勘误说明，统一以 `OR-v11` 为准。

# 历史入口：OR-v10 路线 A 算法核心升级、零泄露迭代轨迹追踪与 *Operations Research* 顶刊级全文重构（2026-11-30）

基于 `8b40d06`（`OR-v9`，分支 `codex/shetmoo-stage3-20261124`）执行预冻结路线 A；全部外部基线（`baselines/`）、全部 12 个测试问题与运营仿真器（`benchmarks/`、`ed_staffing_24.py`、`microgrid_bess_24.py`）、公开字典与 EHVI 核心（`skeleton.py`、`acquisition.py`）保持 **0 行改动**，历史目录（`OR-v4..v9`）完整只读保留。

- [最新主文 PDF（35 页；Abstract 188 词零公式；Tables 1–4 位于 References 后）](paper/or_v10_20261130/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料 PDF（32 页；1-对-1 完整证明 + 迭代轨迹表）](paper/or_v10_20261130/S_HetMOO_Electronic_Companion.pdf)
- [`8b40d06 → OR-v10` 逐项修改记录、科学依据与可追溯修订报告](Revision_Report_8b40d06_to_ORv10_20261130.md) / [五版本纵向与 `8b40d06 → OR-v10` 逐题对照及 SHA-256 账本](results_or_v10_20261130/merged/publication_details/comparison_8b40d06_to_or_v10.md)
- [先导深度评审与路线 A 预冻结方案](Comprehensive_Review_8b40d06_and_OR_Upgrade_Plan_20261130.md) / [零冲突符号、公式与首现缩略语审计（37 组 / 55 公式 / 55/55 简称通过）](Symbol_Formula_Acronym_Audit_ORv10_20261130.md)
- [Lean 4.36.0 9 项核心定理形式化证明（0 `sorry`）](paper/or_v10_20261130/S_HetMOO_Proofs.lean) / [SymPy 7 残差 `0` + 25×8×8 ARD UK 核验回执](paper/or_v10_20261130/SYMBOLIC_PROOF_AUDIT.json) / [12 项总检器（`PASS`, `0` issues）](paper/or_v10_20261130/verify_or_v10_manuscript.py) / [成稿复建与核验说明](paper/or_v10_20261130/REBUILD.md)
- [全 12 表复现脚本](paper/generate_or_v10_tables.py) / [全 6 图复现脚本（含新增 Fig. 3 迭代轨迹图）](paper/generate_or_v10_figures.py) / [335 片 HPC 复算清单与归并脚本](cluster/or_v10_20261130/) / [7,160 条规范记录零冲突归并摘要（0 原始 `.jsonl`）](results_or_v10_20261130/merged/MERGE_SUMMARY.json)

本轮完成三项核心升级并经 HPC 全量 20 种子复算（`pytest` **55/55** 通过；Stage-0 两轮门控剔除 `DerSimonian–Laird` 与 `C_quad_v`；Stage-1 **335/335 分片、2,680 组新跑**与 4,320 保留外部基线 + 160 派生精确归并为 `7,160` 条记录）：
1. **代理与确认核心升级**：分通道解耦各向异性 ARD Matérn-5/2 UK 均值子空间 $\mathcal{Z}_k$（解析梯度 L-BFGS-B）、纯误差锚点权重上限（`4.0×median`）、有效字典重数 $d_{\mathrm{eff}}$ $F$-收缩、Stage-3 $n\ge 2$ 保守防线 + 平滑共轭精度更新 + 边界未重复首复核优先（$n=1\to 2$），以及零泄露迭代轨迹与 `GD` 追踪。
2. **全量 20 种子实证跃升**：合成 10 题 $N=800$ `S-HetMOO` 均值 HV 达 **93.76%**（领先全部 6 外部基线及 `Hom-S-MOO` `+4.18 pp`，对 `Hom-S-MOO` **8/9** 异方差题 Holm 显著胜 0 负；8 个未打乱异方差题对外部基线 **15 胜 0 负**）、全部三预算均获 9 法最低 CVR（`2.11% / 0.98% / 0.77%`）与外部最低 IGD（`0.0644 / 0.0518 / 0.0355`）、三大消融全部 Holm 显著；`ED-Staff-24` ($N=800$) 严格 OOS HV 升至 **`0.6005±0.0910`**、CVR 降至 **`15.27%`**、All-Feas 翻倍至 **`60.0%`**（10 法第一）、OOS 验证成本较 `Unrep` 降 `39.0%`；`Microgrid-BESS-24` $N=300$ 居 10 法第一（`0.00979`），并如实披露 $N=500,800$ 逆变器下垂钳位点质量下的池化权衡。
3. **12 项 *Operations Research* 顶刊级稿件重构**：对标 11 篇已发表 *OR* 顶刊与 Tan 原稿完成零公式 Abstract/Intro、Section 1.1 贡献、71/71 文献双射、Example 1、Algorithm 1 框、37 组零冲突符号与 55/55 首现缩略语核查、Section 5.1.3 迭代轨迹（Fig. 3 + EC Tables C.11–C.12）与 Section 5.3 管理启示；双 PDF 编译 0 错 0 超宽、全套 5 项核验脚本均退出 `0` 并完成逐图逐页视觉目检。

---
# 历史入口：OR-v9 数学定义、图形语义与成稿精修（2026-11-28）

基于 `1914ef4` 落实独立评审及英文应用稿。新稿位于 `paper/or_v9_20261128/`；原提交、稿件和实验结果保留。新增优化与独立验证仿真均为 **0**，算法源码及既有结果数值不变。

- [修订后主文](paper/or_v9_20261128/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料](paper/or_v9_20261128/S_HetMOO_Electronic_Companion.pdf)
- [逐项修订、公式—函数对应与历史勘误](Revision_Report_1914ef4_to_ORv9_20261128.md) / [本轮研究方案与执行管线](Research_Plan_and_Pipeline_ORv9_20261128.md)
- [原评审](../reviews/review_1914ef4_20261128/Review_1914ef4_20261128.md) / [改进方案](../reviews/review_1914ef4_20261128/Improvement_Plan_1914ef4_20261128.md) / [英文应用稿](../reviews/review_1914ef4_20261128/Editorial_Rewrite_1914ef4_20261128.tex)
- [图形复现脚本](paper/generate_or_v9_figures.py) / [GPU2 任务及小型验收记录](cluster/or_v9_20261128/)
- [符号、公式与简称目录](Symbol_Formula_Acronym_Audit_ORv9_20261128.md) / [最终验收摘要](cluster/or_v9_20261128/DOCUMENT_VALIDATION.json) / [成稿构建说明](paper/or_v9_20261128/REBUILD.md)
- [既有结果的 HV/IGD 预算响应与发现](cluster/metric_budget_20261128/FINDINGS.md) / [12 题全部方法比较图](cluster/metric_budget_20261128/outputs/budget_response.pdf) / [过程指标与最小记录规范](cluster/metric_budget_20261128/ANYTIME_METRICS_AND_RECORDING.md)：GPU2 任务 `t42836` 已完成，零新增仿真；三个预算为分别完整运行的终点，过程记录规范尚未实现。

主文 **31 页**（包含文末表的非参考文献页数上界 **28 页**），EC **31 页**。GPU2 零仿真任务 **t42803** 完成；两稿重新编译及文稿检查通过，全部 10 个数值表、固定参数和原算法代码保持不变。

本轮补全复制评分、终端目标混合和确认排序；精确区分整数预算参考与效率指标；将工程图随机目标标为 OOS 样本均值，并恢复急诊可靠度分布的完整低尾。主文与补充材料按问题、方法、理论解释和实验证据组织，主要公式分行，去掉段中黑体小标题和执行历史；R1 的覆盖优势、微电网非显著比较和工程不利结果继续完整呈现。下方历史入口保留原记录；其中 v8 图轴与页数口径已由本轮修订说明校正，不作为当前成稿说明。

---
# 历史入口：OR-v8 投稿前准确性收口、零新增仿真取证修正与 OR 近邻对标定稿（2026-11-28）

基于 `cc2dd95`（`OR-v7`）独立全面审阅（分支 `codex/shetmoo-stage3-20261124`），完整保留 `OR-v4..v7` 全部历史目录只读不动，**新增优化仿真为 `0`**，仅在 `gpu2` 通过 `scheduleurm`（`t42746`）执行一次零仿真取证 HV 字段修复与 Fig. 4–5 坐标轴符号统一。

- [独立审阅报告](../reviews/review_cc2dd95_20261127/Review_cc2dd95_20261127.md) / [分阶段改进方案](../reviews/review_cc2dd95_20261127/Improvement_Plan_cc2dd95_20261127.md) / [OR 近邻全文对标英文应用稿](../reviews/review_cc2dd95_20261127/OR_Aligned_Writing_Draft_cc2dd95_20261127.md)
- [OR-v8 预冻结研究方案与执行管线](Research_Plan_and_Pipeline_ORv8_20261128.md)
- [`cc2dd95 → OR-v8` 逐项修改记录、科学依据与可追溯报告](Revision_Report_cc2dd95_to_ORv8_20261128.md) / [`cc2dd95 → OR-v8` 修改前后对照与四版本纵向指标表](results_or_v8_20261128/merged/publication_details/longitudinal_comparison_cc2dd95_to_or_v8.md)
- [人工符号清单、公式块目录与阅读顺序简称首次展写扫描（55 符号组 / 28 公式块 / 49/49 简称通过）](Symbol_Formula_Acronym_Audit_ORv8_20261128.md)
- [OR-v8 投稿候选主文（总 30 页；不含文献与文末表 25 页；Abstract 177 词零公式；3 项 Subject Classifications；Tables 1–4 规范置于 References 后）](paper/or_v8_20261128/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料（30 页 $\le$ 主文）](paper/or_v8_20261128/S_HetMOO_Electronic_Companion.pdf)；完整 LaTeX 源码、表图依赖、诚实定界的 Lean 4.36.0 伴随脚本（[S_HetMOO_Proofs.lean](paper/or_v8_20261128/S_HetMOO_Proofs.lean)）、分层 SymPy/NumPy 校验脚本（[verify_symbolic_proofs.py](paper/or_v8_20261128/verify_symbolic_proofs.py)）与带 11 项正反自测的文稿核查器（[verify_or_v8_manuscript.py](paper/or_v8_20261128/verify_or_v8_manuscript.py)）位于 `paper/or_v8_20261128/`（6 套脚本全部退出 `0`）。
- [修正后的 5,400 单跑 `hv_feas` 与 `BoTorch` 异常回退取证摘要](results_or_v8_20261128/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json)（`achieved_hv == hv_feas == 1.236572 == true_hv`，重构误差 `0.0`，`0/5,400` 超 1，`new_simulations_run = 0`）与零新增仿真 `gpu2` 重算脚本（`cluster/or_v8_20261128/`）。

本轮完成五阶段（Stage A–E）收口与写作跃升：
1. **理论条件、伴随核验与取证摘要零误差收口（Stage A–B）**：补正 EC Proposition B.4 混合方差上界在可达端点 $w\in\{0,1\}$ 与 $w\in(0,1)$ 的精确等号条件；准确界定 Lean 4（`Rat` 上 6 项标量代数核心）与 SymPy（分离符号恒等式、随机正定矩阵数值检验、$r=2..10$ 有限数表与 15 例真实 $k^\star(n)$ 二项 KL Chernoff 检验）；通过 `gpu2` 任务 `t42746` 修复 `achieved_hv` 误读字段缺陷并统一 Fig. 4(a)/5(a) 轴标为 `$\mu_1(x),\mu_2(x)$`；如实收窄 `SAASBO N=26` 等价性、不确定启动恢复、118 实际分片、14 活跃消融配置与 `C1+C2` 联合差异表述。
2. **文献定位精准化与 OR 顶刊级叙事重构（Stage C–E）**：全文对标 Ankenman et al. (2010, *OR*)、Salemi et al. (2019, *OR*) 与 Tan 未发表原稿骨架，拆分 GMRF DOvS 与枚举 R&S、拆分 `qNEHVI` 与 `qLogNEHVI`、新增双盲合规条目 `Anonymous2023Working` 透明披露 VEPM 谱系、统一外部比较器为 `"six literature-based comparator implementations"`；全面应用 177 词无公式 Abstract、4 段引言 + 3 项清晰贡献、§3→§4 与机制桥接段、§5 三大研究问题引导与质量–覆盖–成本权衡剖析、3 段式结论；严格落实 OR 指南（3 项 Subject Classifications、Tables 1–4 置于 References 之后、正文 25 页 $\le 30$ 页、EC 30 页 $\le$ 主文），全套自动化校验与双 PDF 渲染目检 0 缺陷通过。

---

# 历史入口：OR-v7 有界定稿修订、Stage-3 同步与去重修复、形式化证明校验与 OR 规范终审（2026-11-27）

基于 `0acef13` 独立全面审阅（分支 `codex/shetmoo-stage3-20261124`），完整保留 `OR-v4`/`OR-v5`/`OR-v6` 及全部历史目录只读不动。

- [独立审阅报告](../reviews/review_0acef13_20261127/Review_0acef13_20261127.md) / [分阶段审阅改进方案](../reviews/review_0acef13_20261127/Improvement_Plan_0acef13_20261127.md)
- [OR-v7 预冻结研究方案与执行管线](Research_Plan_and_Pipeline_ORv7_20261127.md)
- [`0acef13 → OR-v7` 逐项修改记录、科学依据与四版本可追溯报告](Revision_Report_0acef13_to_ORv7_20261127.md)
- [符号 1-对-1 双射、公式与简称全量审计清单（55 符号 / 27 公式 / 52 简称）](Symbol_Formula_Acronym_Audit_ORv7_20261127.md)
- [OR-v7 定稿主文（32 页，不含参考文献 29 页）](paper/or_v7_20261127/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料（29 页）](paper/or_v7_20261127/S_HetMOO_Electronic_Companion.pdf)；完整 LaTeX 源码、表图依赖、Lean 4.36.0 形式化证明（[S_HetMOO_Proofs.lean](paper/or_v7_20261127/S_HetMOO_Proofs.lean)）、SymPy 符号验证（[verify_symbolic_proofs.py](paper/or_v7_20261127/verify_symbolic_proofs.py)）与带反向自测的核验脚本（[verify_or_v7_manuscript.py](paper/or_v7_20261127/verify_or_v7_manuscript.py)）位于 `paper/or_v7_20261127/`（`0` 问题通过）。
- [Stage-0 历史回执与 SAASBO 等价性取证](cluster/or_v7_20261127/STAGE0_RECEIPTS.json) / [HPC 生产环境 52/52 pytest 回执](cluster/or_v7_20261127/HPC_PYTEST_RECEIPT.json)
- [7,160 条零冲突归并摘要与三层成本台账](results_or_v7_20261127/merged/MERGE_SUMMARY.json) / [5,400 单跑 `hv_ratio` 与 `BoTorch` 回退深度审计](results_or_v7_20261127/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json) / [60/60 图形覆盖审计](results_or_v7_20261127/merged/publication_details/figure_coverage_audit.json) / [`71b49b0 → OR-v7` 四版本机器生成对照表](results_or_v7_20261127/merged/publication_details/longitudinal_comparison_71b49b0_to_or_v7.md)（原始 `.jsonl` 留存集群，本机仅同步 247 KB 精简汇总与矢量图表）。

本轮完成七阶段有界定稿修订：
1. **Stage-3 双缺陷精确修复（[s_hetmoo/optimizer.py](s_hetmoo/optimizer.py)）**：`C1` 在返回探索分支前强制执行固定支撑同步拟合与确认态复核；`C2` 在 `_select_finalists()` 引入全局 `tol=1e-8` 目标值去重并屏蔽 Layer-1 胜出者等价副本；**本机与 HPC（`t41874`）全套 `pytest` 52/52 通过**。
2. **1,920 组受影响运行跨 HPC / `gpu2` / `gpu1` 三路并行重算与 `gpu2` 严格归并（`t42265`）**：精确归并 `1,920` 全新 `OR-v7` + `5,080` 未受影响 `OR-v6` + `160` 精确别名 = **`7,160` 条规范记录**（`unresolved=0`、`corrupt=0`、`conflicts=0`、`60/60` OOS 覆盖完整；`0/5,400` 单跑超 `100%`；`BoTorch` `0/349,540` 回退）。核心结果保持稳健且在微电网中预算显著改善：合成 10 题 $N=800$ `S-HetMOO` 均值 HV **93.61%**（居全部池化与外部基线第一，领先 `Pooled` `+5.04 pp`、7/9 异方差题 Holm 胜 0 败）、CVR **1.09%**（全场 9 方法最低，低 `2.7×–9.9×`）；`ED-Staff-24` 三预算严格 HV 单调提升（`0.3671 → 0.5327 → 0.5707`）；`Microgrid-BESS-24` 修复后三预算亦严格单调提升（`0.00734 → 0.00815 → 0.01144`），$N=500$ $\mathrm{CVR}_{5\%}$ 骤降至 **30.17%**（全场 10 方法最低），$N=800$ 均值严格 HV 超全部 6 个外部基线两倍以上（5/6 外部基线 raw $p\le 0.0437$，Holm $p\in[0.0953,0.2229]$），并透明汇报下垂钳位边界条件与 OOS 审计成本权衡（较 `R1-ZeroRep` 减少 `61.4%` OOS 评价）。
3. **形式化证明、文献勘误与 *Operations Research* 规范达标**：Lean 4.36.0 零 `sorry` 证明 6 项核心定理 + SymPy 符号校验通过；逐篇核查并修正 4 处文献错误；统一符号 1-对-1 双射（全表 $|\widehat{\mathcal{P}}|$）、更正 VEPM / `SK-EHVI-Rep` / `POSLS-KG (VEPM)` / 核函数与初始化口径；Abstract 192 词零公式、引言 0 公式、主文不含文献 29 页（$\le 30$）、EC 29 页（$\le$ 主文），`verify_or_v7_manuscript.py`（含 8 项反向自测）**0 问题**通过并完成 PDF 逐页视觉核查。

---

# 历史入口：OR-v6 全面严谨性升级、六大高保真已发表基线、7,160 全量零复用重算与定稿（2026-11-27）

基于深度基线与基准审计（分支 `codex/shetmoo-stage3-20261124`，基线 `8410fd2`），完整保留 `OR-v4`/`OR-v5` 及全部历史目录只读不动。

- [基线保真度、测试问题与根因深度审计](Deep_Audit_Baselines_Benchmarks_and_RootCause_20261126.md)
- [`71b49b0 → OR-v6` 全轮逐项修改记录、科学依据与三版本可追溯报告](Revision_Report_71b49b0_to_ORv6_20261127.md) / [阶段 B `OR-v5 → OR-v6` 专项报告](OR_v6_Revision_Report_20261127.md)
- [OR-v6 最新主文（30 页）](paper/or_v6_20261126/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料（31 页）](paper/or_v6_20261126/S_HetMOO_Electronic_Companion.pdf)；完整 LaTeX 源码、表图依赖与核验脚本位于 `paper/or_v6_20261126/`（`verify_or_v6_manuscript.py` 通过，`0` 问题）。
- [7,160 条零复用零冲突归并摘要](results_or_v6_20261126/merged/MERGE_SUMMARY.json) / [100% 图形覆盖审计](results_or_v6_20261126/merged/publication_details/figure_coverage_audit.json) / [`71b49b0 → OR-v5 → OR-v6` 三版本机器生成对照表](results_or_v6_20261126/merged/publication_details/longitudinal_comparison_71b49b0_to_or_v6.md)（原始 `.jsonl` 留存集群，本机仅同步轻量汇总与发表级图表）。
- [OR-v6 冻结清单与 1,403 超细并行分片管线](cluster/or_v6_20261126/)

本轮落实“**档位 1：全量高保真严谨性大修**”：将全部 6 个已发表外部基线升级至文献级高保真实现（100% 逐步原生 `BoTorch-qLogNEHVI`、真局部重启 `MORBO-c`、Binois et al. 2018/2019 联合 MLE + `checkHom` + Woodbury 前瞻 `hetGP-cParEGO`、新增最直接 OR 近邻基线 `SK-MOO-MOCBA` [Ankenman 2010 + Lee 2010 + Rojas-Gonzalez et al. 2020]、Pyro NUTS `SAASBO-cMOO` 并修复其 GPyTorch 内存泄漏、完整进化前沿搜索 `POSLS-KG (Fixed)`）；修复 `S-HetMOO` 3 项纯逻辑缺陷与 `HD-Spectral-30` 严格置乱不变参考前沿（`trueHV = 1.46359`，0 例 `>100%` 伪影）；**HPC 生产环境 `pytest` 50/50 通过**（`t40372`）。

**1,403/1,403 分片（7,000 全新运行 + 160 派生 = 7,160 条记录，0 复用，12,215,000 次物理仿真评价，0 故障）**跨 `node001..node007` 与 `gpu2` 全部完结，`gpu2`（`t41857`）精确归并（`0` 损坏/`0` 冲突，`60/60` 图形单元 100% 20 种子新鲜覆盖）。在外部基线整体大幅变强的公平擂台上，`S-HetMOO` 表现同步跃升：合成 10 题 $N=800$ 均值 HV **93.60%**（居全部 7 个外部及同方差基线第一，领先 `Pooled` `+5.00 pp`、Holm **8/9** 胜 0 败）、CVR **1.13%**（全场 9 方法最低，低 `2.6×–9.5×`）、全部消融同时提升 HV 与 CVR；`ED-Staff-24` $N=800$ 严格 HV 跃升至 **0.5707**（击败全部 6 个外部基线、领先 `Pooled` `+20.2%` 且略超 `R1-ZeroRep`）；`Microgrid-BESS-24` $N=800$ 严格 HV 达 **0.01237**（超过全部 6 个外部基线与 `GaussPlugin` **两倍以上**，且 OOS 审计成本较 `R1-ZeroRep` 降低 `57.0%`），同时如实披露 `R1-ZeroRep` 合成平滑面优势、`ED N=500` 单种子异常与微电网下垂钳位边界条件。

---

# 历史入口：OR-v5 均值-方差状态同步修复、490 超细并行重算与理论/写作全面校准（2026-11-26）

基于 `71b49b0` 独立审阅（分支 `codex/shetmoo-stage3-20261124`），完整保留 `b168265`、`7cf4bf9`、`71b49b0` 及其历史目录不动。

- [独立审阅报告](../reviews/review_71b49b0_20261126/Review_71b49b0_20261126.md) / [六阶段审阅改进方案](../reviews/review_71b49b0_20261126/Improvement_Plan_71b49b0_20261126.md)
- [OR-v5 预冻结研究方案与执行管线](Research_Plan_and_Pipeline_ORv5_20261126.md)
- [71b49b0 → OR-v5 逐项修改记录、科学依据与三版本对照报告](Revision_Explanation_71b49b0_to_ORv5_20261126.md)
- [OR-v5 最新主文（29 页）](paper/or_v5_20261126/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料（28 页）](paper/or_v5_20261126/S_HetMOO_Electronic_Companion.pdf)；完整 LaTeX 源码、表图依赖与程序化核验脚本位于 `paper/or_v5_20261126/`。
- [6,440 条零冲突归并摘要](results_or_v5_20261126/merged/MERGE_SUMMARY.json) / [图形覆盖审计表](results_or_v5_20261126/merged/publication_details/figure_coverage_audit.csv) / [三版本纵向对照](results_or_v5_20261126/merged/publication_details/longitudinal_comparison_3revs.md)（原始 `.jsonl` 留存集群，本机仅同步轻量汇总与发表级图表）。
- [OR-v5 冻结清单、SHA-256 与 490 分片复算管线](cluster/or_v5_20261126/SOURCE_MANIFEST_SHA256.json)

本轮落实 `71b49b0` 独立审阅全部六阶段改进：修复 `surrogate.py` 普通 `fit(rescreen=False)` 后均值 `noise_diag` 未刷新缺陷（F1，无条件执行固定支撑 Pass-3 刷新）与 `optimizer.py` Stage-3 中点重筛跳过缺陷（F2，全标准预算与返回探索分支统一触发），新增 7 项真实生产路径回归测试，**本机与 HPC（`t39137`）全套 `pytest` 42/42 通过**，`R1-ZeroRep` 与 5 个外部基线逐位零改动。

490/490 超细并行 HPC 分片（`1,960` 新运行，优化评价 `1,032,000` 次 + OOS 评价 `4,346,000` 次）跨 `node001..node007` 全部完结，`gpu2`（`t39703`）精确归并 **6,440 / 6,440 条**（`1,960` 新 + `4,320` 复用 + `160` 派生，对应 `322` 个独立 20 种子单元，`0` 损坏/`0` 冲突），并完成零新增仿真图形覆盖核查。核心结论保持客观克制：合成 10 题三预算 CVR 居 8 方法最低（`2.48% / 1.60% / 1.58%`），$N=800$ 对 `Pooled-S-MOO` 显著胜出 **8/9**（0 败），`Homo-Null-20` 实测 CVR `0.00%`；急诊与微电网完整呈现前沿质量、尾部风险与 OOS 审计成本权衡（如实披露修复后 `ED N=800` HV 变化及下垂钳位下 `Pooled`/`R1` 表现）。主文与 EC 对标 Tan Word 原稿及近邻 OR 顶刊完成理论边界分层与术语校准，通过程序化核验（`0` 缺陷，`10/10` 实解析 `Table A.1`、`35/35` CSV-正文核对、`57/57` 引文、`0` 违禁修辞）。

---

# 历史入口：OR-v4 理论闭环修复与全量 6,440 复算（2026-11-26，注：已由 OR-v5 修正 F1/F2 及若干表述口径）

基于 `7cf4bf9`（分支 `codex/shetmoo-stage3-20261124`），保留全部历史修订目录与结果不动。

- [先导深度评审与破局蓝图](Review_7cf4bf9_and_OR_Breakthrough_Plan_20261124.md)
- [7cf4bf9 → OR-v4 逐项修改记录、科学依据与全量对照报告](Revision_Explanation_7cf4bf9_to_ORv4_20261126.md)
- [OR-v4 最新主文（27 页）](paper/or_v4_20261124/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料（28 页）](paper/or_v4_20261124/S_HetMOO_Electronic_Companion.pdf)；完整 LaTeX 源码、表图依赖与自动化审稿脚本位于 `paper/or_v4_20261124/`。
- [6,440 条零冲突归并摘要与统计结果](results_or_v4_20261124/merged/MERGE_SUMMARY.json)（原始逐运行 `.jsonl` 留存集群，本机仅同步轻量汇总 CSV/JSON 与发表级图表）。
- [OR-v4 冻结清单、SHA-256 校验与复算管线](cluster/or_v4_20261124/SOURCE_MANIFEST_SHA256.json)

本轮一次性闭合 `7cf4bf9` 中的 8 项核心算法与理论裂痕（C1–C8：Post-Pooling Total-SSE 精确守恒、Stage-2 均值-方差 100% 同步、严格零泄漏 $\mathcal{S}\to\mathcal{R}$ 样本切分方向门控、钳位零方差中性删失、Kish $n_{\mathrm{eff}}$ + 理论单位方差 $F$-检、Cauchy–Schwarz 无相关性方差上界与单边保守防线、有界稀疏纯误差核 `17/73/10`、闭环按需 Stage-3），**全部 39 项单元测试通过**，外部 5 个基线与 `R1-ZeroRep` 保持比特级零改动。

245/245 HPC 分片（1,960 个全新 OR-v4 运行）全部 0 故障完结，`gpu2` 归并总账精确为 **6,440 / 6,440 条**（0 损坏、0 孤儿、0 冲突重复、323/323 单元均为完整 20 种子）。全量结果实现：合成 10 题全部三预算 CVR 居 8 方法第一（`2.73% / 1.68% / 1.36%`）、`Homo-Null-20` 误报清零（`CVR 0.03%`、`RMSE 0.071`）、消融反杀彻底修复；`ED-Staff-24` 全部三预算严格 HV 居全场第一（$N=800$ 达 `0.6176±0.1060`、`AllF 55.0%` 全场第一、`wMax 10.30%` 比 `R1` 安全 `3.3×`）；`Microgrid-BESS-24` ($N=800$) 持出可靠性居 9 方法第一（`CVR 21.97%`、`AllF 70.0%`、`mViol 3.73%`），且完整如实披露微电网 HV 权衡与 `N=500` 波动。主文与电子补充材料直接对标 Tan 原稿及两篇 *Operations Research* 顶刊重写，通过零缺陷自动化与视觉自查（57 篇核验文献、27/27 正文-CSV 零误差）。

---

# 历史入口：Stage-3 计数修订（2026-11-24）

基于 `b168265`，原始结果和稿件保留。当前分支 `codex/shetmoo-stage3-20261124`。

- [研究方案](Research_Plan_Revision_20261124.md) / [统一执行管线与状态](Unified_Pipeline_Revision_20261124.md)
- [本轮评审依据](../reviews/review_b168265_20261124/Review_b168265_20261124.md) / [修订及历史数值勘误](Revision_Notes_20261124.md)
- [修订主文](paper/revision_20261124/S_HetMOO_Operations_Research_Manuscript.pdf) / [电子补充材料](paper/revision_20261124/S_HetMOO_Electronic_Companion.pdf)；源文件及表图依赖位于 `paper/revision_20261124/`。
- [完整结果判读](cluster/revision_20261124/FINAL_RESULT_INTERPRETATION.md)
- [b168265 → 7cf4bf9 详细修订说明与依据](Revision_Explanation_b168265_to_7cf4bf9_20261124.md)

两处 Stage-3 计数同步已修复，代码与冻结范围保存为 `ed9bc29`。**3 项代码回归、5 项合并测试、4360 条复用记录核验及首批 24/24 条实际记录核验均已通过**。固定范围仍为 **240 个活动分片、1920 个新运行、4360 个复用、160 个等价派生，共 6440 条记录**。

本批已通过 Scheduleurm 提交并持续执行，按用户授权使用高优先级。**全部七个 HPC 节点及 GPU2 隔离计算环境均已核验合格**，GPU2 的 `compute_venv` 必需依赖版本与 HPC 一致，原分析环境保留。当前分片分布为 **GPU2 58 片、HPC 182 片**；运行与排队进度以实际任务回执为准。

225 个 HPC 分片的 4 CPU／4 worker 资源适配，以及三轮 GPU2 迁移（12、24 和 22 片），均只取消确认未启动的原任务，再以相同切片提交替代任务。已运行或完成分片保持原位，配置、随机流、预算和实验总数不变。原新任务身份、前序条件和调度历史统一见 [SUBMISSIONS.json](cluster/revision_20261124/SUBMISSIONS.json)及[执行管线](Unified_Pipeline_Revision_20261124.md)。

**GPU2完整结果核验、合并与分析，以及主文和EC的数值、图表、理论范围与结论同步均已完成**。两份PDF各23页。最终小型摘要位于[results_revision_20261124](results_revision_20261124/)。下面旧入口与旧进度保留为历史记录。

截至2026-11-24 20:29，全批1920/1920个运行、240/240片完成，GPU2分析`t37452`实际退出0。6440条合并记录完整，未解决、损坏、孤儿、冲突重复均为0，160组跨表身份一致。新运行实际消耗1,012,000次优化评价和2,638,000次独立OOS评价；原始结果保留服务器，未扩展实验范围。

修正结果保留异方差特征共享的有条件收益：N=800的九个异方差合成问题均显著优于Pooled；相对R1没有显著胜出配置，且有两项显著劣势。急诊和微电网N=800严格CVR为24.93%和22.50%，相关风险、推荐数及独立评价成本已完整报告。现有证据已足以收束本轮修订，不追加实验；共享调度器未修改。

---

# 历史入口：审阅后正确性修订（2026-11-23）

原始提交 `18e9e2e` 和所有原结果目录保留不动。当前修订分支为 `codex/shetmoo-correctness-20261123`。

- [当前研究方案](Research_Plan_Revision_20261123.md)
- [当前统一执行管线与状态](Unified_Pipeline_Revision_20261123.md)
- [独立审阅报告](../reviews/review_18e9e2e_20261123/Review_18e9e2e_20261123.md)
- [修订主文（20页）](paper/revision_20261123/S_HetMOO_Operations_Research_Manuscript.pdf)
- [修订补充材料（30页）](paper/revision_20261123/S_HetMOO_Electronic_Companion.pdf)
- [完整结果判读](cluster/revision_20261123/FINAL_RESULT_INTERPRETATION.md)

本轮修复通用克里金条件预测、基准输出尺度、急诊仿真时钟及理论适用范围。44 项针对性回归及七节点环境核对通过；固定清单的 4840 个新增运行、605 个原分片全部完成（仿真源码提交 `0e2cf78`），另复用 1320 个未受影响记录并派生 160 个等价消融表行。下方原提交的进度与性能数字仅作历史记录，当前结论以本轮完整结果和修订稿为准。

2026-11-23：4840/4840 个新增运行及 605/605 个原分片全部正常完成。GPU2 最终分析任务 `t35846` 退出码为 0；6320 条记录完整，缺失、损坏、孤儿和冲突重复均为零，160 组跨表对应一致。最终小型汇总和图表位于 [results_revision_20261123](results_revision_20261123/)，主文与补充材料已同步、编译及逐页检查完成。原始响应和逐运行档案仍留在服务器。

当前结论保留结构匹配合成问题上的质量—风险收益，同时明确 R1、SAAS、谱置乱及工程风险反例。急诊 N=500 和微电网 N=800 的平均推荐误纳比例分别为 83.13% 和 48.0%，不支持可靠工程可行性主张。固定的是优化预算，独立评价成本另列；全部不利结果进入正文和完整补充表。本轮实验已收束。

---

# 18e9e2e 历史入口（以下记录仅对应原提交）

# S-HetMOO: Structured Heteroscedastic Multi-Objective Chance-Constrained Simulation Optimization

> **Workspace Isolation Rule (Strict)**: All historical directories in the parent workspace (`Multiobj-KG_Tan/`, `OldVersion_Python/`, `Final_Submission/`, `Paper submission/`, `research_rebuild_20260908/`, etc.) are strictly **read-only / untouched**. All new research code, reproductions, benchmarks, experiments, and manuscript drafts live exclusively inside `s_hetmoo_2026/`.

## Research Positioning (Target: *Operations Research*, INFORMS)

- **Core Problem**: Large-scale discrete chance-constrained bi-objective stochastic simulation optimization under **unknown heteroscedasticity** (and potential non-Gaussian tails) within realistic **finite evaluation budgets** $N \in \{300, 500, 800\}$:
  $$\min_{x \in \mathcal{X} \subset \mathbb{Z}^d} \bigl(\mu_1(x), \mu_2(x)\bigr) \quad \text{s.t.} \quad \Pr_{\xi}\bigl(G(x,\xi) \le \tau\bigr) \ge 1 - \alpha, \qquad |\mathcal{X}| \in [10^6, 10^{70}].$$
- **Method (`S-HetMOO`)**: Structured orthogonal/spectral/graph-Laplacian prior skeleton + budgeted micro-replication pure-error anchors + joint sparse mean/log-variance compression + active-subspace residual `hetGP` + discrete multi-trust-region search + fast Gauss–Hermite / Woodbury rank-1 explore–replicate acquisition + residual quantile tail calibration + finalist OCBA-Feasibility confirmation.

## Directory Layout

- `PLAN.md` — Master 12-week engineering roadmap (Phases 0–5), Go/No-Go gates (G1–G4), and engineering case survey.
- `DEV_LOG_AND_EVIDENCE_20261120.md` — Complete development changelog, causal rationales, evidence tables, benchmark/noise dictionary, and engineering status log.
- `phase0_tan_errata/` — **Phase 0**: Full M1–M10 & P1–P6 errata-fixed Python reproduction of Tan's original Word/MATLAB algorithm (111 evaluations, 10 seeds, Table 1 & Fig. 1/5 verification).
- `benchmarks/` — **Phase 1**: 8 synthetic discrete heteroscedastic benchmarks ($d = 5 \to 50$) with exact or high-precision ground truth.
- `baselines/` — **Phase 1**: Legitimate BoTorch / GPyTorch / `hetGP` SOTA baselines (`qLogNEHVI`, `MORBO-c`, `hetGP-cParEGO`, `SAASBO-cMOO`, errata-fixed `Tan-GPR-KG`, `Pooled-S-MOO`, `Oracle-Var-S-MOO`).
- `engineering_cases/` — **Phase 1**: Official unmodified 45D RESCO v1.0 `ingolstadt21` (fixed-cohort metrics + stochastic demand perturbation + graph-Laplacian prior) and candidate secondary OR engineering case studies.
- `s_hetmoo/` — **Phase 2**: Core `S-HetMOO` algorithm implementation.
- `experiments/` — **Phases 2–4**: Gate G1–G4 runners, 300/500/800 benchmark suites, ablations, and traffic experiments.

## Progress Tracker

- [x] Project isolation & master plan established (`2026-11-19`)
- [x] **Phase 0**: Tan errata reproduction + 7/7 unit tests + 10-seed 111-eval verification (`phase0_tan_errata/results/phase0_errata_report.md`)
  - RZDT1: IGD `0.0305` (Word `0.055`), HV `93.8%`, `21.0/32` exact hits (beats No-VEPM `0.0948` by 3.1×)
  - RZDT2: IGD `0.0146` (Word `0.103`), HV `98.4%`, `24.9/32` exact hits, both branches restored (beats No-VEPM `0.0997` by 6.8×)
  - RZDT5 (Fig.1c true): IGD `0.0023` ($\tau=0$) / `0.0003` ($\tau=-0.04$, Word `0.005`), HV `98.9–99.8%`, `11.9/12` exact hits (vs Appendix B typo `0.1563`, `0.6/13` hits!)
- [x] **Phase 1 (Core)**: 8 synthetic benchmarks (+ permuted adversarial control) + real BoTorch `qLogNEHVI` & scalable `Tan-GPR-KG-Fixed` baselines + official 45D RESCO v1.0 `ingolstadt21` (exact SHA-256 verified, fixed-cohort + `--scale` demand perturbation + 39-edge Graph Laplacian prior) & 24D `ED-Staff-24` DES engineering case (`N=300` pilot OOS HV 2.3× Pooled)
- [x] **Phase 2**: `S-HetMOO v2` (Pure-Error-Audited Hybrid Log-Variance + 15× Cholesky caching) passed 5/5 math unit tests & Gates G1–G4 (`experiments/results_gates/` + `experiments/results_v2_verify/`):
  - `HD-Sparse-20` (`N=500`): HV **`93.96%`** (5/5 wins vs BoTorch `91.60%`, Pooled `88.84%`), CVR **`0.15%`** (vs BoTorch `11.62%`), `logVarRMSE 0.646` (vs `1.358`)
  - `HD-Sparse-50` (`N=500`, $|\mathcal{X}|=11^{50}$): HV **`91.69% ± 2.18%`** (beats BoTorch `90.08%`, Pooled `83.83%`, Tan `72.01%`), `145 ms/step`, `79s` wall (2.7× faster than BoTorch)
  - `Homo-Null-20` (`N=500`): HV **`95.13%`** (`CVR 1.15%`, beats both Pooled `94.71%` and BoTorch `94.15%`)
  - `HD-Skewed-20` (`N=500`): tail calibration cuts CVR by **81.8%** (`14.8% → 2.7%`) while increasing HV (`90.75% → 91.24%`)
  - `Het-RZDT2` (`N=500`): HV **`98.71%`** (`IGD 0.0121`) vs NoRep/NoOCBA `89.19%`
- [x] **Phase 2B (Full SOTA & Nonlinear/Spectral Rigor)**: Added `MORBO-c` (local BoTorch TR GPs) & `hetGP-cParEGO` (uncompressed hetGP), upgraded `HD-Spectral-30` to strict non-DC modes, added `HD-Nonlin-20` congestion kink benchmark (`experiments/results_sota_verify/`):
  - `HD-Nonlin-20` (`N=500`): `S-HetMOO v2` achieves `logVarRMSE = 0.420` (**62.9% lower** than $r=1$ `R1-ZeroRep` `1.132`!), HV **`95.65%`** beating `hetGP-cParEGO` (`93.53%`), `BoTorch-qLogNEHVI` (`91.63%`), `Pooled-S-MOO` (`91.27%`), and `MORBO-c` (`89.14%`)
  - `HD-Sparse-50` (`N=500`, full 7-method league): **`S-HetMOO v2` #1 (`91.69%`)** > `hetGP-cParEGO` (`90.72%`) > `BoTorch` (`90.08%`) > `MORBO-c` (`85.12%`) > `Pooled` (`83.83%`) > `Tan` (`72.01%`)
  - Non-DC `HD-Spectral-30` vs `Permuted`: DCT **`96.22%`** vs Box `82.02%` (+14.2%, CVR `1.6%` vs `7.4%`), honestly degrading to `90.93%` under coordinate permutation
- [x] **Phase 3 (Complete EC Proofs)**: Full line-by-line *OR* Electronic Companion proofs (Lemmas 1–3, Theorems 1–3, Proposition 4) completed in `THEORY_PROOFS_EC.md`
- [x] **Phase 3B (Real 45D `ingolstadt21` v2 Pilot Audit + `S-HetMOO v2.1` Fixes + `ingolstadt21` v3 Calibration)**:
  - Completed full 4-arm `N=300` `ingolstadt21` v2 SUMO pilot (`results_ingolstadt21_pilot/`) + forensic ANOVA audit -> exposed 3 v2 formulation flaws (`Corr(f1,f2)=0.97` 1-pt collapse, `Corr(scale,tot_CO2)=0.99` -> `ANOVA F=1.15`, missing `x_default` incumbent) AND 3 subtle `s_hetmoo` bugs (`graph` TR off-by-`k_g` index shift, 1-pt PF `marginal_hv=0` starving `s2_rep`, unverified singleton hijack after Stage-3 OCBA)
  - Fixed all 3 bugs in `S-HetMOO v2.1` (**6/6 pytest passing**): `ED-Staff-24` OOS Feasible HV jumped **+46.2%** (`0.3660 -> 0.5350`, beating Pooled `0.3528` by +51.6%); `HD-Skewed-20` HV jumped to **`93.15%`** with **`0.00%` CVR**; `HD-Sparse-50` HV rose to **`92.30%`** (`CVR 1.28%`, `logVarRMSE 0.573`)
  - Verified & calibrated redesigned `ingolstadt21_v3.py` (Major Arterial vs. Minor/Local Street Delay bi-objective + `CO2 g/veh-km` intensity chance constraint): real SUMO physics probe confirmed genuine Pareto trade-off + **20.4× physical variance ratio** (`SNR > 8×`); 18-run stratified calibration archived (`ingolstadt21_v3_baseline.json`, `tau=1.0484`)
- [x] **Phase 4A (Complete 10-Benchmark `N=500` Grand Table + `ED-Staff-24` 10-Seed SOTA + Cluster Bundle)**:
  - **All 10 Synthetic Benchmarks × 7 Methods × 10 Seeds at `N=500` (`experiments/results_phase4_local/`, 980 total runs incl. `N=300`)**: `S-HetMOO v2.2` ranks **#1 on 8/8 (100%)** heteroscedastic benchmarks (`8-Het Mean HV 94.71%` vs `BoTorch 92.30%`, `Pooled 89.68%`, `hetGP 88.37%`, `MORBO-c 85.44%`, `Tan 74.45%`), **#1 lowest 10-bench CVR (`3.18%`)**, **#1 lowest MaxViol (`0.0040`, 8.1× safer than BoTorch/hetGP)**, **#1 lowest `logVarRMSE` (`0.5828`, beating even `R1-ZeroRep 0.6195`)**, **2.3× faster than BoTorch**, and **`26` Holm-significant ($p<0.05$) wins vs `1` loss** (the deliberately scrambled `HD-Spectral-30-Permuted` adversarial control!)
  - **`ED-Staff-24` (`d=24, N=500`, 10 seeds × 7 SOTA, 200-day OOS)**: `S-HetMOO v2.2` sweeps **#1 on all 5 metrics** (`HV 0.3842`, `HV(5%) 0.3531`, `CVR 0.232`, `mViol 0.051` exact SLA, `56.6s` fastest; Holm $p=0.0117$ vs MORBO-c, $p=0.0195$ vs Pooled)
  - **Linux/Slurm Cluster Bundle**: `cluster/s_hetmoo_2026_cluster_bundle.tar.gz` (`0.69 MB`, 51 files, SHA-256 verified official RESCO v1.0 data)
- [x] **Phase 4B (Tier-1 `N=800` Budget Scaling Complete — 1,260 Total Phase 4 Runs Archived!)**:
  - **`N ∈ {300, 500, 800}` Flagship Scaling Matrix (`HD-Sparse-50 / HD-Nonlin-20 / HD-Skewed-20 / Homo-Null-20`, 10 seeds each)**: at `N=800`, `S-HetMOO v2.2` achieves **`10–0` Holm-significant ($p<0.05$) wins**, **#1 Mean HV (`94.36%`)**, **#1 lowest CVR (`2.06%` vs BoTorch `10.06%` [4.9×], hetGP `7.01%` [3.4×])**, **#1 lowest MaxViol (`0.0019`, 9.1×–17.4× safer)**, **#1 lowest `logVarRMSE` (`0.4793`, beating even `R1-ZeroRep 0.5242`)**, and **2.24× faster than BoTorch** (`HD-Sparse-50` climbs monotonically `87.68% -> 90.58% -> 93.90%` with `0.5%` CVR while BoTorch stalls at `89.56%` with `13.7%` CVR!)
- [x] **Phase 5 & Route A (*Operations Research* Target Upgrade — ALL 4 Pillars Complete!)**:
  - **`S-HetMOO v2.3` Scale-Invariant Shape Tail Calibration (`s_hetmoo/surrogate.py`)**: Standardizes single-eval LOO residuals to exact zero-mean unit-variance shape (`z_std`), eliminating residual-scale double-counting (14/14 unit tests passing).
  - **240-Run Component Ablation & Hyperparameter Sensitivity (`experiments/results_ablations_sensitivity/`, 10 seeds, `N=500`)**: Empirically reproduces Proposition 1's exact constrained optimum $r_0^*=3$ on 50D `HD-Sparse-50` (`91.65% ± 2.31%` vs `r0=2` `91.17% ± 5.45%` & `r0=4` `90.19% ± 4.60%`), confirms flat insensitivity across $\gamma_{\mathrm{term}} \in \{0.65, 0.72, 0.80\}$ (`<0.01%` variation on `HD-Sparse-50`), and nails `HD-Skewed-20` $\hat{q}_{0.95}=2.013$ (exact `1.996`) cutting CVR to `5.28%`.
  - **Upgraded 1,000-Day Per-Design Paired CRN Engineering Case Studies (10 seeds × 7 SOTA)**:
    - `ED-Staff-24` (`results_ed24_v23/`, exact shift-increase wakeup, Green et al. 2006/2007 arrival profile): `S-HetMOO` ranks **#1 on Strict 5% HV (`0.5587`)** among all SLA-compliant methods (`mViol=0.042`, `MaxViol=0.0605`, `CVR=0.123`, `3.1×` faster than BoTorch; Holm $p=0.0117$ vs MORBO-c).
    - `Microgrid-BESS-24` (`results_microgrid24_v23/`, 1.50 MW inverter droop, CAISO/SGIP profile): `S-HetMOO` sweeps **#1 overall across ALL 7 methods at BOTH `N=300` (`0.01082`) AND `N=500` (`0.01551 ± 0.00325`, strict `0.01410`)**, beating `hetGP` 10/10 (**Holm $p=0.0117$**, 3.22× HV), `MORBO-c` 9/10 (**Holm $p=0.0195$**, 5.60× HV), `Tan-Fixed` 8/10 (**Holm $p=0.0391$**, 2.09× HV), `BoTorch` 9/10 (Wilcoxon $p=0.0273$, +76.9% HV, **4.0× faster**), `Pooled` (+11.5%), and `GaussPlugin` (+36.4%)!
  - **Complete INFORMS *Operations Research* Author–Year (`natbib`) Manuscript & 13-Page Electronic Companion**:
    - [paper/S_HetMOO_Operations_Research_Manuscript.pdf](paper/S_HetMOO_Operations_Research_Manuscript.pdf) (27 pages, 0 errors, 0 overfull, visually QA'd; includes Propositions 1 & 2, Lemmas 1–4, Theorems 1(A)(A')(B), 2, 3, Tables 1–5, Figs 1–4, 32 authentic citations).
    - [paper/S_HetMOO_Electronic_Companion.pdf](paper/S_HetMOO_Electronic_Companion.pdf) (13 pages, 0 errors, 0 overfull, complete line-by-line proofs + Phase 0 errata + real CAISO 2024 provenance + EC Table 3 full 10-benchmark `N=300` & `N=800` 20-seed leaderboards).
- [x] **P1-4 & P1-5 Final Cluster Expansion (6,320 Homogeneous 20-Seed Runs + Real 2024 CAISO CSV + Genuine Pyro NUTS `SAASBO-cMOO` — 100% Verified!)**:
  - **Real Full-Year 2024 CAISO Hourly CSV (`data/caiso_2024/caiso_2024_hourly_sp15.csv`, SHA-256 `880475b4...`)**: 366 days (8,784 hours) directly from CAISO Today's Outlook + OASIS SP15 DAM LMP, strict 183-train vs. 183-disjoint-OOS alternating-day split (`<0.6%` parity).
  - **Genuine BoTorch/Pyro NUTS `SAASBO-cMOO` (`baselines/sota_baselines.py`)**: `SaasFullyBayesianSingleTaskGP` + exact full-data `load_mcmc_samples` conditioning + constrained 2D EHVI; **15/15 unit tests passing** on Windows & HPC Linux.
  - **6,320 Homogeneous 20-Seed Cluster Runs (`scheduleurm`, 192 shards across `node001..node007`, audited on `gpu2`, `cluster/MERGE_AUDIT_CERTIFICATE_20SEEDS.json`)**: `missing=0, dups=0, orphans=0, corrupt=0`, **`160/160` exact cross-table identity** on seeds `4000..4019`:
    - **Phase 4 (4,800 runs, 10 benchmarks × 3 budgets × 8 methods × 20 seeds)**: `S-HetMOO` ranks **#1 aggregate HV** at both `N=500` (`94.91%` 8-Het / `94.16%` 10-Bench) and `N=800` (`95.48%` / `94.93%`), **`95–0` undefeated Holm-significant record across all 9 non-permuted benchmarks** (`26–0 / 34–0 / 35–0`; `104–6` overall with all 6 losses strictly on `HD-Spectral-30-Permuted`), #1 lowest CVR (`2.72%` / `1.60%`), #1 lowest MaxViol (`0.0067` / `0.0049`), #1 lowest `logVarRMSE` (`0.4657` at `N=800`, beating even `R1-ZeroRep`), `2.5×–7.9×` faster than `BoTorch`/`SAASBO-cMOO`.
    - **Table 3 Ablations & Sensitivity (480 runs, 20 seeds)**: confirms $r_0^*=3$ (`18.4×` lower MaxViol on `HD-Sparse-50`), flat $\gamma_{\mathrm{term}}$ (`0.04%` spread), and `HD-Skewed-20` $\hat{q}_{0.95}=1.992$ (exact `1.996`).
    - **Dual 24D Operational Studies (1,040 runs, 20 seeds, `N ∈ {300, 500, 800}`, 1,000-day paired CRN)**: `ED-Staff-24` (`N=500`) #1 among all SLA-compliant solvers (`0.5599 / 0.5770` HV, strict `0.5467 / 0.5641`, `11.2×` faster than `SAASBO-cMOO`, while all 5 external baselines violate the 5% SLA); real 2024 CAISO `Microgrid-BESS-24` sweeps all 5 external SOTA solvers at every budget (`+66.6%` vs `BoTorch`, `+137.7%` vs `SAASBO-cMOO` at `N=800`) and candidly validates Lemma 2's exogenous multi-season skewness boundary condition (`Pooled-S-MOO` `0.01965`).
  - One-click replication verifier (`REPRODUCE.md`, `run_replication.py`) and updated cluster bundle (`cluster/s_hetmoo_2026_cluster_bundle.tar.gz`).
