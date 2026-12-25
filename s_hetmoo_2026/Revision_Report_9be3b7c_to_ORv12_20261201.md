# `a2ce74a / 9be3b7c (OR-v11) → OR-v12` 逐项修改记录、科学依据与零未发表残留终审收口报告（2026-12-01）

> **基线提交**：`a2ce74a`（`OR-v11` 投稿终审收口稿件、无碰撞 Fig. 3、Lean 4 / SymPy / 13 项校验与注释同步）与 `9be3b7c`（`OR-v11` 修订报告、AST/Diff 自动对照器与零仿真复算回执），分支 `codex/shetmoo-stage3-20261124`  
> **独立审阅与取证依据**：[Review_9be3b7c_20261201.md](../reviews/review_9be3b7c_20261201/Review_9be3b7c_20261201.md)（19 页独立评审）、[Improvement_Plan_9be3b7c_20261201.md](../reviews/review_9be3b7c_20261201/Improvement_Plan_9be3b7c_20261201.md)（五阶段有界方案）、[THEORY_REVIEW.md](../reviews/review_9be3b7c_20261201/THEORY_REVIEW.md)、[EVIDENCE_REVIEW.md](../reviews/review_9be3b7c_20261201/EVIDENCE_REVIEW.md)、[LITERATURE_REVIEW.md](../reviews/review_9be3b7c_20261201/LITERATURE_REVIEW.md)、[REFERENCE_REGISTER.md](../reviews/review_9be3b7c_20261201/REFERENCE_REGISTER.md)、[EDITORIAL_REPLACEMENTS.md](../reviews/review_9be3b7c_20261201/EDITORIAL_REPLACEMENTS.md)、[COMPLETION_RECORD.md](../reviews/review_9be3b7c_20261201/COMPLETION_RECORD.md)，以及作者明确指示——**落实第一类 1–5 项收口，并从主文、电子补充材料、全部图表、参考文献、投稿信及伴随文件中彻底清除 Tan 未发表前身参考稿件的全部算法、比较器、缩略语、引文与命名痕迹（仅作写作范式参考，不让任何未发表内容进入投稿件）**  
> **机器生成零仿真对照与不变性核验**：[comparison_9be3b7c_to_or_v12.md](cluster/or_v12_20261201/comparison_9be3b7c_to_or_v12.md) / [COMPARISON_9be3b7c_to_ORv12.json](cluster/or_v12_20261201/COMPARISON_9be3b7c_to_ORv12.json)（由 [compare_revisions_9be3b7c_to_or_v12.py](cluster/or_v12_20261201/compare_revisions_9be3b7c_to_or_v12.py) 自动生成）  
> **零仿真图表与统计重算脚本**：[generate_or_v12_assets.py](paper/generate_or_v12_assets.py)（输出 [OR_V12_METRICS_SUMMARY.json](cluster/or_v12_20261201/OR_V12_METRICS_SUMMARY.json) 与 [sensitivity_n800_5ext_compact.csv](cluster/or_v12_20261201/sensitivity_n800_5ext_compact.csv)）  
> **最终投稿目录**：[paper/or_v12_20261201/](paper/or_v12_20261201/)（所有历史目录 `paper/or_v4..v11/`、`results_or_v4..v10/`、`cluster/or_v4..v11/` 保持原样只读不动）  
> **学术诚信与零仿真底线**：本轮**新增仿真与优化运行严格为 `0`**；核心求解器 `s_hetmoo/optimizer.py` 与 `s_hetmoo/surrogate.py` 相对 `9be3b7c` **0 行改动**（相对 `b72d1f1` `ast_identical = True`）；全部 6 类受保护路径（`baselines/`、`benchmarks/`、`ed_staffing_24.py`、`microgrid_bess_24.py`、`skeleton.py`、`acquisition.py`）及 `results_or_v10_20261130/merged/` 相对 `9be3b7c` **0 文件改动**；微电网等不利案例原样保留。  
> **勘误补充（2026-12-25，依 `review_30f27f0_20261201` 独立审阅与 GPU2 `t43832` 全量复核更正 4 项文档/脚本误差）**：(1) 本报告 §3.2 及原对照脚本手写的“3 处显著性变化”不完整且归因有误——基于既有 `sensitivity_wilcoxon_holm.csv` 全自动重算全部 516 项保留比较（72 组）证实实际跨 0.05 阈值变化为 **11 项**（20 种子 5 项：3 胜 2 负；15 种子 6 项：2 胜 4 负；其中 15 种子 `Het-ZDT1 vs hetGP-cParEGO` 原已显著 `0.005127 → 0.004272`，实际新增跨线为 `MORBO-c` 胜与 `Unrep-HetMOO` 负，均 `0.051270 → 0.041016`）；(2) M1 尾校准函数实为 `s_hetmoo/surrogate.py::_calibrate_tail_quantile`（L1276），M3 第 4 信赖域回退分支直接实现于 `s_hetmoo/acquisition.py::DiscreteTrustRegionBank.update_centers_and_radii`（L149–183）；(3) 原 `generate_or_v12_assets.py:888` 存在可达 `NameError`（`PROB_DISPLAY` 应为 `DISPLAY_PROB`）；(4) U3 应准确表述为“统一展示名称并补引经典 ZDT 来源与实际函数定义”，而非“改名切断历史谱系”，五项外部比较器宜统一称作“五项已发表方法适配实现”。上述全部误差已在 [Revision_Report_30f27f0_to_ORv13_20261225.md](Revision_Report_30f27f0_to_ORv13_20261225.md) 与 [paper/or_v13_20261225/](paper/or_v13_20261225/) 中全量修正。

---

## 一、本轮修订背景与两阶段演进脉络

在 `a2ce74a / 9be3b7c`（`OR-v11`）提交后，对主文、电子补充材料（EC）、投稿信、代码实现对应关系及全部伴随文档完成了系统独立审阅（`review_9be3b7c_20261201`），并按**零新增仿真、只修真问题、彻底清零未发表前身内容**的原则依次完成两阶段收口：

1. **阶段 A（`a2ce74a / 9be3b7c → review_revision_9be3b7c_20261201` 独立审阅与结构补全）**：
   - 确认 `OR-v11` 全部科学修正与既有实验结论成立、无任何需重跑仿真之代码缺陷；
   - 在独立副本中补齐 `surrogate.py` 实际执行的经验上尾分位数校准规则（EC 式 `(A.7)`）与 `optimizer.py` 第 4 信赖域标量化正常回退分支；收窄同方差“已确认”、纯误差锚点“一般必要条件”与 `r_0=3` 过宽表述；将 §4.2 转为连续 *OR* 机制叙述并精简 §1/§2/§5.2.1/§5.3/§6 重复防御句；更正 Table C.21 合成差值单位为百分点（`percentage points`）；明确 `REBUILD.md` 三层复现范围与 `verify_symbolic_proofs.py` 核对边界；新增 7 个尾校准语义对象（`M217–M223`）至 `SCOPED_SYMBOL_REGISTER.md`。
2. **阶段 B（`review_revision_9be3b7c_20261201 → OR-v12 (paper/or_v12_20261201/)` 第一类收口与未发表前身清零）**：
   - 在独立定稿目录 [paper/or_v12_20261201/](paper/or_v12_20261201/) 中吸纳全部阶段 A 成果，并一次性补齐审阅中查出的 **3 处未收口微瑕**：(i) EC Table A.1 新增 `Tail calibration` 固定常数行；(ii) EC §B.3 小节及 Proposition 2 证明标题统一为 *Weighted Within-Design Sum-of-Squares Calibration / Identity*；(iii) 修正 `Revision_Report_b72d1f1_to_ORv11_20261201.md` 4 处偏宽表述与 `generate_sfa_audit.py` 版本标题标签；
   - 依作者指示，**彻底清除 Tan 未发表前身参考稿件的全部算法、比较器、缩略语、引文与命名痕迹**：由零仿真脚本 [generate_or_v12_assets.py](paper/generate_or_v12_assets.py) 完整剔除 `POSLS-KG (VEPM)`（`Tan-GPR-KG-Fixed`），在保留的 **5 项 100% 已发表外部基线**上精确双精度重算全部 20 种子及 15 种子 Holm 校正 $p$ 值，重绘 Figs. 1, 2, 5, 6 并刷新全部 9 份数据表；将 P1–P3 展示名规范为 `Het-ZDT1 / Het-ZDT2 / Het-ZDT5-Smooth`；清理主文/EC 参考文献（`70/70` 与 `13/13` 100% 已发表文献双射）、Table 1、`Cover_Letter_OR_Draft.md`、`SCOPED_SYMBOL_REGISTER.md`（`388` 语义对象族）与 `generate_sfa_audit.py`（`53/53` 简称），最终通过全套编译、13 项总检器、零泄露扫描、Lean 4、SymPy、AST 核验、`pytest` 与 150 DPI 视觉目检。

---

## 二、逐项具体修改内容、修改前后对照与科学依据（共 19 项）

### 2.1 算法定义补全、理论措辞收紧与伴随核验对齐（`M1–M7`）

| 编号 | 修改文件与精确位置 | 修改前（`a2ce74a / 9be3b7c`） | 修改后（`OR-v12`） | 修改依据与科学理由 |
|---|---|---|---|---|
| **M1** | [ec_appendix_a_algorithms.tex](paper/or_v12_20261201/ec_appendix_a_algorithms.tex#L179-L197)；[main_sec1_to_4.tex](paper/or_v12_20261201/main_sec1_to_4.tex#L298)；[SCOPED_SYMBOL_REGISTER.md](paper/or_v12_20261201/SCOPED_SYMBOL_REGISTER.md#L395-L404) | 正文泛称“blends $\hat q_{1-\alpha}$ between $z_{1-\alpha}$ and the empirical $(1-\alpha)$-quantile”，EC 附录 A 未写出实际执行的筛选集合、中心化标准化、线性插值分位及样本量修正公式 | EC 附录 A 新增 *Empirical Upper-Tail Calibration* 节及式 `(A.7)`（`ec:eq:tail_calibration`），完整给出 $\mathcal{S}_{\mathrm{tail}}$ 筛选（$m_{\mathrm{tail}}\ge 25$）、$z_i^{\mathrm{tail}}$ 标准化、$u_{\mathrm{tail}}=\min\{(m_{\mathrm{tail}}+1)(1-\alpha)/m_{\mathrm{tail}},0.985\}$、四项右偏门槛（$>0.35, >0.25, >1.75, >z_{1-\alpha}$）与融合截断 $\frac{25z_{1-\alpha}+m_{\mathrm{tail}}q_{\mathrm{tail,up}}}{m_{\mathrm{tail}}+25}$；主文 §4.5 改称“sample-size-adjusted empirical upper quantile”并交叉引用式 `(A.7)`；新增 7 个就近定义语义对象 `M217–M223` | `review_9be3b7c` 阶段 B-1 & `THEORY_REVIEW.md`：核对 `s_hetmoo/surrogate.py:_calibrate_constraint_quantile` 源码证实代码采用样本量修正分位水平与四项门槛融合，而非朴素 $(1-\alpha)$ 样本分位数；补齐公式确保读者仅凭论文与 EC 即可 100% 复现实际执行规则。 |
| **M2** | [ec_appendix_a_algorithms.tex](paper/or_v12_20261201/ec_appendix_a_algorithms.tex#L290) | EC Table A.1 固定常数表缺少尾校准常数行（与新补写式 `(A.7)` 不闭环） | 在 Table A.1 `Trust regions` 与 `Safeguard` 之间新增 `Tail calibration` 行：$(m_{\mathrm{tail,min}}, u_{\max}, \text{gates}, \kappa, \Delta q_{\max}) = (25, 0.985, 0.35/0.25/1.75, 25, +0.38)$ | 第一类收口查漏项（#2）：使 EC 附录 A 全部固定常数与式 `(A.7)` 一一对应，消除算法文本与总参数表之间的脱节。 |
| **M3** | [ec_appendix_a_algorithms.tex](paper/or_v12_20261201/ec_appendix_a_algorithms.tex#L104) | Algorithm A.3 仅写“three scalarization-oriented regions and one diversity region”，未写明可行候选不足时的分支 | 明确补写：“The fourth uses diversity selection when at least three visited designs have $\widehat P_{\mathrm{feas}}\ge 0.55$; otherwise it uses its scalarization direction.” | `review_9be3b7c` 阶段 B-2：核对 `s_hetmoo/optimizer.py` 证实该分支是可行点稀疏时的正常标量化回退，补全可复现定义。 |
| **M4** | [main_sec1_to_4.tex](paper/or_v12_20261201/main_sec1_to_4.tex#L271)；[ec_appendix_a_algorithms.tex](paper/or_v12_20261201/ec_appendix_a_algorithms.tex#L175) | 称 `d_pool = 0.35` 的触发条件为 `"when homoscedasticity is confirmed"` | 改为 `"under strong pooling of the constraint-variance model"` / `"When the constraint-variance fit has strong pooling ($\rho_3\le 0.1$ with $|\mathcal{R}|\ge 20$ anchors)"` | `review_9be3b7c` 阶段 B-2：$\rho_3\le 0.1$ 仅代表工作模型处于强收缩池化状态，而非严格假设检验“已证实同方差”，修正统计表述严谨性。 |
| **M5** | [main_sec1_to_4.tex](paper/or_v12_20261201/main_sec1_to_4.tex#L186)；[S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.tex#L133) | 主文 §4.1 写 `"Learning heteroscedastic noise free of mean-model bias requires replicated pure-error anchors"` 与 `"establish the exact variance-efficiency rationale for r_0=3"`；§5.1.4 写 `"Consistent with Proposition 1, default r_0=3 outperforms..."` | 收窄为 `"Replicated pure-error anchors separate within-design variability from mean-model fitting error"`、`"give a fixed-count, coverage-constrained variance-efficiency comparison motivating r_0=3"` 以及 `"In the empirical sensitivity comparison, default r_0=3 outperforms..."` | `review_9be3b7c` 阶段 B-3：避免把纯误差锚点写成消除均值偏差的“唯一一般必要条件”，也避免把固定覆盖约束下的参考命题 1 夸大为全自适应流程全局最优性证明。 |
| **M6** | [main_sec1_to_4.tex](paper/or_v12_20261201/main_sec1_to_4.tex#L176,L206,L235-L237)；[ec_appendix_b_proofs.tex](paper/or_v12_20261201/ec_appendix_b_proofs.tex#L70-L72)；[generate_sfa_audit.py](paper/or_v12_20261201/generate_sfa_audit.py#L37) | Algorithm 1、§4.2 小节标题、Proposition 2 标题、EC §B.3 小节标题与 Proof of Proposition 2 标题中仍残留 `"Post-Pooling Conservation"` / `"Post-pooling Total-SSE"` | 全文与 EC 彻底统一为 `"aggregate variance calibration"` / `"Weighted Within-Design Sum-of-Squares Calibration"` / `"Weighted within-design sum-of-squares identity"` | 第一类收口查漏项（#3）与 `review_9be3b7c`：消除 `OR-v11` 仅改正文而遗留 EC §B.3 与 Algorithm 1 的术语不统一。 |
| **M7** | [S_HetMOO_Electronic_Companion.tex](paper/or_v12_20261201/S_HetMOO_Electronic_Companion.tex#L45-L48)；[verify_symbolic_proofs.py](paper/or_v12_20261201/verify_symbolic_proofs.py#L10)；[generate_sfa_audit.py](paper/or_v12_20261201/generate_sfa_audit.py#L1,L93,L161,L215-L250) | EC 用硬换页 `\clearpage`；SymPy 注释写 `"singularity cancellation at r=0"`；SFA 标题写 `Zero-Collision Symbol Bijection (OR-v11)` 且 `R&S` 正则未兼容空格写法 | EC 改为 `\FloatBarrier` 避免无谓留白（EC 由 35 页收敛为更紧凑的 **34 页**）；SymPy 注释收紧为 `"closed-form derivative with a continuous zero-distance extension"`；SFA 改称 `Registered Notation Groups (OR-v12)`，修复 `R&S` 正则，主输出写至目录内 `NOTATION_AND_EQUATION_CATALOG.md` 并同步副本至顶层 [Symbol_Formula_Acronym_Audit_ORv12_20261201.md](Symbol_Formula_Acronym_Audit_ORv12_20261201.md) | `review_9be3b7c` 阶段 D：准确区分“37 个便于阅读的记号组”与“388 个有作用域语义对象族”，准确描述符号核对范围并优化 EC 浮动体分页。 |

### 2.2 彻底清除 Tan 未发表前身参考稿件的全部内容与痕迹（`U1–U8`）

| 编号 | 修改文件与精确位置 | 修改前（`a2ce74a / 9be3b7c`） | 修改后（`OR-v12`） | 修改依据与科学理由 |
|---|---|---|---|---|
| **U1** | [generate_or_v12_assets.py](paper/generate_or_v12_assets.py)；9 份数据表（`tables/main_synthetic.tex`, `main_ablation.tex`, `main_engineering.tex`, `ec_synthetic.tex`, `ec_pairwise.tex`, `ec_engineering.tex`, `ec_costs.tex`, `ec_trace.tex`, `ec_sensitivity_pilot_exclusion.tex`） | 包含未发表前身适配比较器 `POSLS-KG (VEPM)`（`Tan-GPR-KG-Fixed`）；合成 9 法（6 外部）、运营 10 法（6 外部）；Holm 校正按 8/9 个比较器计算 | 完整剔除 `POSLS-KG (VEPM)`，仅保留 **5 项 100% 已发表同行评议文献外部基线**（`BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`, `hetGP-cParEGO`, `SK-EHVI-Rep`）及内部消融（合成 8 法、运营 9 法）；基于既有双精度 `wilcoxon_p` 在 7/8 比较器家族上严格重算全部 20 种子及 15 种子 Holm 步降校正 $p$ 值 | 作者明确指令：Tan 原稿尚未发表，仅作写作范式参考，其算法、比较器与结果不得进入主文或补充材料；零仿真重算保证不篡改既有数据且统计检验口径完全自洽。 |
| **U2** | [fig1_scaling_synthetic.pdf](paper/or_v12_20261201/figures/fig1_scaling_synthetic.pdf)、[fig2_mechanism_diagnostics.pdf](paper/or_v12_20261201/figures/fig2_mechanism_diagnostics.pdf)、[fig5_ed24_operational.pdf](paper/or_v12_20261201/figures/fig5_ed24_operational.pdf)、[fig6_microgrid24_operational.pdf](paper/or_v12_20261201/figures/fig6_microgrid24_operational.pdf)、[FIGURE_INPUT_AND_COVERAGE.json](paper/or_v12_20261201/figures/FIGURE_INPUT_AND_COVERAGE.json)；[S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.tex#L148) | Figs. 1, 2, 5, 6 均绘制 `POSLS-KG (VEPM)` 曲线/散点，Fig. 1 面板标题为 `Het-RZDT1` / `Het-RZDT2` | 重绘 4 幅矢量/位图（均剔除 `POSLS-KG (VEPM)`，Fig. 1 面板标为 `Het-ZDT1` / `Het-ZDT2`；Fig. 5 主可靠度轴设为 `70–100%` 并同步图注写明 100% 涵盖全部观测点，Fig. 6 主轴 `75–100%`；保留已无碰撞且无 `RZDT`/`POSLS` 的 Fig. 3 与 Fig. 4）；更新 `FIGURE_INPUT_AND_COVERAGE.json` 覆盖率与洁净键名（`reported_distinct_source_runs = 6280`） | 保证主文全 6 幅图与重算数据表 100% 一致且视觉无重叠、无裁切、无未发表元素。 |
| **U3** | [S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.tex#L66,L91-L94)；[ec_appendix_c_specs.tex](paper/or_v12_20261201/ec_appendix_c_specs.tex#L23-L25)；[ec_appendix_c_tables.tex](paper/or_v12_20261201/ec_appendix_c_tables.tex#L32)；全部合成与敏感性表 | 将 P1–P3 展示命名为源自 Tan 草稿的 `Het-RZDT1 / Het-RZDT2 / Het-RZDT5-Smooth` | 全部统一规范为基于经典 ZDT 族的 **`Het-ZDT1 / Het-ZDT2 / Het-ZDT5-Smooth`**（与存档结果 CSV 键名 1-对-1 映射，不改动底层测试函数与实验数值） | 彻底切断与未发表手稿 `RZDT` 专有命名的关联，回归已发表多目标经典基准 ZDT（Zitzler–Deb–Thiele）标准谱系。 |
| **U4** | [bibliography_or_v10.tex](paper/or_v12_20261201/bibliography_or_v10.tex)；[bibliography_ec_or_v10.tex](paper/or_v12_20261201/bibliography_ec_or_v10.tex) | 主文 71 篇含 `Anonymous2023Working`；EC 16 篇含 `Anonymous2023Working` 及仅在旧 `POSLS-KG` 说明中引用的 `Negoescu2011`、`Zheng2022` | 主文移除 `Anonymous2023Working` → **70/70** 篇 100% 已发表同行评议文献（59 条官方核实 DOI + 11 条已发表会议/专著）；EC 移除 `Anonymous2023Working`、`Negoescu2011`、`Zheng2022` → **13/13** 篇 100% 已发表同行评议文献（主文保留已发表的 `Negoescu2011` 与 *EJOR* 2022 `Zheng2022`） | 确保双文档参考文献 100% 精确双射且全部源自公开已发表学术文献，零未发表匿名条目。 |
| **U5** | [tables/lit_position.tex](paper/or_v12_20261201/tables/lit_position.tex#L4,L16) | 表注含 `"including an unpublished direct precursor"`；表行写 `"Linear-belief KG / VEPM | Negoescu2011, Anonymous2023Working | ... | Unconstrained / working chance"` | 删除表注中的未发表前身短语；该行改为 `"Linear-belief KG | Negoescu2011 | Feature-structured discrete sets; single objective | Linear-belief correlated knowledge gradient | Unconstrained"` | 使文献定位表严格对标公开已发表流派，杜绝未发表 `VEPM` 混入分类谱系。 |
| **U6** | [main_sec1_to_4.tex](paper/or_v12_20261201/main_sec1_to_4.tex#L51)；[S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.tex#L43,L67-L69,L91-L97,L138,L152-L194)；[ec_appendix_c_specs.tex](paper/or_v12_20261201/ec_appendix_c_specs.tex#L62,L73,L79)；[ec_appendix_c_tables.tex](paper/or_v12_20261201/ec_appendix_c_tables.tex#L22,L28,L58,L62) | 主文 §2、Abstract、§5、§6 与 EC §C.1–C.2 按 6 外部比较器与 7,000 运行 / 18,978,000 总调用汇报，并专段讨论 `POSLS-KG (VEPM)` / `Anonymous2023Working` | 删除全部 `POSLS-KG (VEPM)` 与未发表前身段落，全文数值、比较器计数、胜负统计、耗时、OOS 验证对比、总运行数（`6,280`）、总调用数（`11,447,000 + 5,858,000 = 17,305,000`）与 15 种子敏感性计数全部精确同步至 5 项已发表外部基线口径 | 保障主文与 EC 每一句叙述与重算后的表、图、检验统计量 100% 数值守恒、逻辑闭环。 |
| **U7** | [SCOPED_SYMBOL_REGISTER.md](paper/or_v12_20261201/SCOPED_SYMBOL_REGISTER.md#L3-L5,L226)；[generate_sfa_audit.py](paper/or_v12_20261201/generate_sfa_audit.py#L89-L105)；[verify_or_v12_manuscript.py](paper/or_v12_20261201/verify_or_v12_manuscript.py)；[compare_revisions_9be3b7c_to_or_v12.py](cluster/or_v12_20261201/compare_revisions_9be3b7c_to_or_v12.py) | 符号表含 `M216`（`\zeta_x`, VEPM，共 389 对象）；缩略语表含 `POSLS-KG` 与 `VEPM`（共 55 个）；原验证器放行 `Anonymous2023Working` | 移除 `M216`（更新为 **388** 个语义对象族）与 `POSLS-KG`/`VEPM`（更新为 **53** 个技术简称）；在 13 项投稿总检器与自动对照脚本中新增严格禁词正则（禁止 `Anonymous2023Working`, `POSLS-KG`, `\bVEPM\b`, `\bRZDT\d`, `Tan-GPR-KG-Fixed`, `unpublished precursor`），以机检锁死零泄露底线 | 防止任何符号登记、缩写目录或伴随脚本残留未发表稿件术语。 |
| **U8** | [Cover_Letter_OR_Draft.md](paper/or_v12_20261201/Cover_Letter_OR_Draft.md) | 含失实夸大句（“测试问题及六比较器完全不重合”）、整节未发表前身披露及未经作者确认的“无利益冲突”自动承诺 | 重写为克制、准确的 *OR* 投稿信草稿：仅介绍本稿方法与 5 项已发表外部基线实证边界，删除未发表前身段与失实夸大句，并在方括号中保留 4 处作者事实声明占位（待 Stage E 作者亲自填实） | `review_9be3b7c` 阶段 C-1/C-2 & 阶段 E-1，叠加作者清除未发表前身内容的决定。 |

### 2.3 叙事精炼、单位修正与文档/复现范围诚实化（`E1–E4`）

| 编号 | 修改文件与精确位置 | 修改前（`a2ce74a / 9be3b7c`） | 修改后（`OR-v12`） | 修改依据与科学理由 |
|---|---|---|---|---|
| **E1** | [main_sec1_to_4.tex](paper/or_v12_20261201/main_sec1_to_4.tex#L17,L31,L42,L49,L219-L233)；[S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.tex#L153,L182,L193) | §4.2 采用 4 条带斜体小标题的编号清单；§1/§2/§5.3/§6 反复出现同类防御句；§5.2.1 堆砌急诊细节数字 | §4.2 改为连贯的 4 段 *OR* 机制叙述（对标 *Ankenman et al. 2010* / *Salemi et al. 2019* 行文节律）；删去引言、综述、讨论、结论中的重复防御套话，同时完整保留方法处的数学条件与讨论中的先导种子、微电网及覆盖–可靠–成本权衡；精简 §5.2.1 重复数字（完整明细保留于 EC） | `review_9be3b7c` 阶段 C-3/C-4/C-5：提升顶刊审稿人阅读流利度，消除“过度防御”观感。 |
| **E2** | [tables/ec_sensitivity_pilot_exclusion.tex](paper/or_v12_20261201/tables/ec_sensitivity_pilot_exclusion.tex#L23-L28) | Table C.21 表注将合成 HV 差值单位笼统写为百分比口径 | 明确更正为：“Synthetic HV is expressed as a percentage and its differences in **percentage points**; operational HV and its differences retain their original scale.” | `review_9be3b7c` 阶段 C-5：严格区分百分点（percentage points）与相对百分比变化，杜绝审稿人歧义。 |
| **E3** | [REBUILD.md](paper/or_v12_20261201/REBUILD.md) | 原版将不同层级的复现依赖混在一起表述 | 明确拆分为三层可复现范围：(1) **目录级** PDF 自包含编译；(2) **仓库级**由轻量紧凑汇总零仿真再生图/表/对照账本；(3) **服务器级**从原始 `.jsonl` 重算每运行调用与敏感性（明确不随轻量仓库分发原始大轨迹）；同时准确写明 Lean 4 / SymPy / `verify_or_v12_manuscript.py` 各自边界与 Stage E 投稿前作者待办 | `review_9be3b7c` 阶段 D：诚实披露依赖层级，不把单一脚本退出 0 夸大为“绝对正确”。 |
| **E4** | [Revision_Report_b72d1f1_to_ORv11_20261201.md](Revision_Report_b72d1f1_to_ORv11_20261201.md#L8,L26,L37,L56,L66-L69,L99,L110) | 存在 4 处偏宽表述：“研究总调用 18,978,000”、“12 篇无 DOI”、“7/7 符号残差 0”、“任意克隆一键全链路复现” | 首页增补勘误说明并逐条收紧原文：(1) 限定为 `OR-v11` 7,000 规范源运行及其轨迹诊断实际总调用；(2) 改称“其余 12 条保留核实题录或匿名未发表说明（不补写未核实 DOI）”；(3) 改称“7 类符号与特殊函数核对通过”；(4) 明确三层复现范围 | 第一类收口查漏项（#4）：使历史 `OR-v11` 修订报告与最新审阅事实口径完全对齐。 |

---

## 三、核心量化对账：`OR-v11`（6 外部）→ `OR-v12`（5 已发表外部基线，零新增仿真）

### 3.1 运行数、调用总账与参考文献双射对账

| 口径项 | `OR-v11`（`9be3b7c`） | `OR-v12`（当前定稿） | 差值与精确核账说明 |
|---|---:|---:|---|
| 去重汇报源运行数 | 7,000 | **6,280** | 剔除 720 次未发表比较器运行（600 合成 + 120 工程） |
| 含共享消融别名表行数 | 7,160 | **6,440** | 保留全部 160 条共享消融对照行 |
| 优化 + 单次终态 OOS 部署调用 | 13,120,000 | **11,447,000** | 剔除未发表比较器 1,673,000 次部署调用（合成 320,000 + 工程 1,353,000） |
| 工程轨迹诊断额外 OOS 调用 | 5,858,000 | **5,858,000** | 仅属 `S-HetMOO` 轨迹检查点（含 `842,000` 次终态重复评估），不变 |
| **本报告源运行及其轨迹诊断总调用** | **18,978,000** | **17,305,000** | 精确守恒，新增仿真 = `0` |
| 主文参考文献数（精确双射） | 71 | **70** | 移除 `Anonymous2023Working`；100% 已发表同行评议文献（59 核实 DOI + 11 会议/专著） |
| EC 参考文献数（精确双射） | 16 | **13** | 移除 `Anonymous2023Working, Negoescu2011, Zheng2022`；100% 已发表文献 |
| 语义对象族 / 记号组 / 显示公式 / 首现简称 | 382 / 37 / 76 / 55 | **388 / 37 / 78 / 53** | 语义对象 `+7`（`M217–M223`）`-1`（`M216`）；公式 `+2`（尾校准）；简称 `-2`（`POSLS-KG, VEPM`） |

### 3.2 Holm 检验家族缩小后全部显著性边界变化（100% 诚实披露）

因外部基线由 6 项收口为 5 项（合成比较器数由 8 减至 7，运营比较器数由 9 减至 8），Holm–Bonferroni 步降乘数略微缩小，共引起 **3 处**既有检验由不显著越过 $0.05$ 阈值（其中 **2 处对 `S-HetMOO` 不利**），全部已诚实更新至正文、主表与 EC：

| 样本组 | 测试问题 | 预算 $N$ | 比较器 | 原 6-外部 $p_{\mathrm{Holm}}$ | 新 5-外部 $p_{\mathrm{Holm}}$ | 变化与论文披露位置 |
|---|---|---:|---|---:|---:|---|
| 20 种子主结果 | `Het-ZDT5-Smooth` | 800 | `BoTorch-qLogNEHVI` | `0.0598` | **`0.0498`** | 不显著 → **临界不利（`-0.39 pp`）**，已在主文 §5.1.1 与 Table 2 标注 `^\dagger` |
| 20 种子主结果 | `Microgrid-BESS-24` | 500 | `Unrep-HetMOO` | `0.0561` | **`0.0491`** | 不显著 → **临界不利（`-0.00953`）**，已在主文 §5.2.2 与 Table 4 标注 `^\dagger` |
| 15 种子敏感性 | `Het-ZDT1` | 800 | `hetGP-cParEGO` | `0.0566` | **`0.0472`** | 不显著 → **临界显著胜**，已反映于 EC Table C.21（`3/0/2`） |

### 3.3 20 种子主结果与 15 种子剔除先导敏感性全表（$N=800$，5 项已发表外部基线）

摘自机器生成对照账本 [comparison_9be3b7c_to_or_v12.md](cluster/or_v12_20261201/comparison_9be3b7c_to_or_v12.md) 与 [sensitivity_n800_5ext_compact.csv](cluster/or_v12_20261201/sensitivity_n800_5ext_compact.csv)：

| Problem | HV (20) | HV (15) | CVR (15,%) | $\Delta_{\mathrm{Hom}}$ (15) | $p_{\mathrm{Holm}}$ (15) | Ext. W/L/NS (15) | No feas. (15) |
|---|---:|---:|---:|---:|---:|---|---:|
| `ED-Staff-24` | 0.6005 | 0.5859 | 18.25 | +0.0448 | 1.0000 | 3/0/2 | 0/15 |
| `HD-Nonlin-20` | 96.6951 | 96.5248 | 0.74 | +4.5432 | 0.0004 | 1/0/4 | 0/15 |
| `HD-Skewed-20` | 92.8774 | 92.8179 | 0.00 | +6.8727 | 0.0299 | 0/0/5 | 0/15 |
| `HD-Sparse-20` | 94.1593 | 94.1869 | 0.00 | +7.0882 | 0.0009 | 0/0/5 | 0/15 |
| `HD-Sparse-50` | 93.3556 | 92.6965 | 0.00 | +6.2848 | 0.0004 | 0/0/5 | 0/15 |
| `HD-Spectral-30` | 96.3386 | 96.2977 | 0.06 | +3.9734 | 0.0017 | 5/0/0 | 0/15 |
| `HD-Spectral-30-Permuted` | 89.1100 | 88.8696 | 0.57 | +2.0090 | 0.0134 | 2/3/0 | 0/15 |
| `Het-ZDT1` | 95.2643 | 95.2443 | 2.51 | +6.7534 | 0.0009 | 3/0/2 | 0/15 |
| `Het-ZDT2` | 87.3211 | 86.6898 | 0.00 | +1.3709 | 1.0000 | 1/0/4 | 0/15 |
| `Het-ZDT5-Smooth` | 99.6113 | 99.5667 | 0.00 | +0.9562 | 0.0198 | 0/0/5 | 0/15 |
| `Homo-Null-20` | 92.8520 | 92.4013 | 2.41 | -0.7911 | 0.2838 | 0/4/1 | 0/15 |
| `Microgrid-BESS-24` | 0.0084 | 0.0074 | 66.41 | -0.0011 | 1.0000 | 0/0/5 | 9/15 |

核心结论稳健性确认：
- **合成 10 题（$N=800$，20 种子）**：`S-HetMOO` 均值 HV **93.76%**（对比 5 项已发表外部基线均值 `88.58%–93.38%` 及 `Hom-S-MOO` `89.58%`），均值 CVR **0.77%**（远低于 5 外部 `2.98%–10.75%` 及 `Hom-S-MOO` `4.27%`）；对 5 外部基线 **14 胜 / 7 负 / 29 不显著**（`MORBO-c` 7/0/3、`hetGP-cParEGO` 3/1/6、`BoTorch-qLogNEHVI` 2/3/5、`SK-EHVI-Rep` 1/1/8、`SAASBO-cMOO` 1/2/7），对 `Hom-S-MOO` **8/9** 异方差显著胜（最大 Holm $p=0.00364$），`HD-Spectral-30` **5/5** 全胜（$p\le 4\times 10^{-5}$）。
- **运营案例（$N=800$，20 种子）**：`ED-Staff-24` 对 5 外部基线 **3/0/2**（显著胜 `MORBO-c`、`SK-EHVI-Rep`、`hetGP-cParEGO`，校正 $p\le 0.00193$），全可行运行率 **60.0%** 居全部 9 法第一；`Microgrid-BESS-24` 在 $N=300$ 仍居全部 9 法第一（`0.00979` 对比 5 外部 `0.00251–0.00554`），$N=800$ 全部配对不显著（$p\in[0.6750, 1.0]$），并如实保留下垂钳位边界效应与非单调表现。
- **15 种子剔除先导后**：仍稳健维持 `Hom-S-MOO` **8/9**、`HD-Spectral-30` **5/5**、`ED-Staff-24` **3/0/2** 及微电网不利结果（`9/15` 无严格可行解）。

---

## 四、全量自动化核验与视觉目检回执（全部 `exit 0`）

| 核验流水线 | 命令 / 工具 | 核验结果 |
|---|---|---|
| **LaTeX 3 轮交替编译** | `pdflatex -interaction=nonstopmode -halt-on-error`（Main & EC 各 3 遍） | **6/6 exit 0**；Main **35 页**（正文 27 页 + 文末表 3 页 = 非文献 **30 页** $\le 30$，参考文献 5 页）；EC **34 页**（$\le$ 主文 35 页）；0 错误、0 未定义引用/标签、0 重复引文、0 Overfull > 3pt |
| **零未发表残留全目录 & PDF 文本扫描** | `verify_or_v12_manuscript.py` + PyMuPDF 69 页全文正则扫描 | `paper/or_v12_20261201/` 全部源码与双 PDF **严格 `0` 处** `Anonymous2023Working` / `POSLS-KG` / `VEPM` / `RZDT` / `Tan-GPR-KG-Fixed` / `unpublished precursor`（双 PDF 唯一 `\bTan\b` 命中为已发表 *EJOR* 2022 `Zheng, Bao, Xu, & Tan (2022)`） |
| **13 项投稿总检器** | `python paper/or_v12_20261201/verify_or_v12_manuscript.py` | **`PASS`（`n_issues: 0`）**；Main `70/70`、EC `13/13` 精确双射；EC Table A.1 `Tail calibration` 行通过；EC Tables C.1–C.21 完整；受保护路径相对 `8b40d06` 0 改动 |
| **自动化对照与 AST 不变性** | `python cluster/or_v12_20261201/compare_revisions_9be3b7c_to_or_v12.py` | **`PASS`**：`new_simulations_run = 0`、`protected_diff = 0`、`unpublished_leakage_hits = 0`、`optimizer.py` / `surrogate.py` AST 相对 `9be3b7c`（`+0/-0` 行）及 `b72d1f1` 均 `ast_identical = True` |
| **符号、公式与首现缩略语审计** | `python paper/or_v12_20261201/generate_sfa_audit.py` | **37** 记号组 / **388** 有作用域语义对象族（[SCOPED_SYMBOL_REGISTER.md](paper/or_v12_20261201/SCOPED_SYMBOL_REGISTER.md)）/ **78** 显示数学块 / **53/53** 登记技术简称 0 失败（同步至 [Symbol_Formula_Acronym_Audit_ORv12_20261201.md](Symbol_Formula_Acronym_Audit_ORv12_20261201.md)） |
| **Lean 4.36.0 形式化核验** | `lean paper/or_v12_20261201/S_HetMOO_Proofs.lean` | **9/9 theorems verified**，0 `sorry`，仅标准公理 |
| **SymPy 符号与数值核验** | `python paper/or_v12_20261201/verify_symbolic_proofs.py` | **7 类符号与特殊函数核对通过**；25 组随机 8×8 ARD UK `max_loo_err = 2.40e-14`、Rank-1 `8.33e-17`；15/15 二项 KL 通过 |
| **单元测试回归** | `pytest -q s_hetmoo_2026/s_hetmoo/test_s_hetmoo.py` | **23/23 passed**（0 failed） |
| **全 6 图 + 15 页 PDF 渲染目检** | 150 DPI 抽查全部 6 幅图 + Main Tables 1–4 & Figs. 1/3/5/6 页 + EC Table A.1 / §B.3 / Table C.2 / Tables C.19–C.21 / EC References | 零图例碰撞、零坐标裁切、零公式越界、Table A.1 尾校准行与 Table C.21 百分点单位清晰、全套图表彻底无未发表残留 |

---

## 五、核心文件行变动、SHA-256 指纹账本与投稿前作者待办（Stage E）

完整 20 文件行变动与 25 份交付物 SHA-256 指纹账本已固化于 [comparison_9be3b7c_to_or_v12.md](cluster/or_v12_20261201/comparison_9be3b7c_to_or_v12.md) 与 [COMPARISON_9be3b7c_to_ORv12.json](cluster/or_v12_20261201/COMPARISON_9be3b7c_to_ORv12.json)，核心交付成品指纹如下：

| 交付文件 | Bytes | SHA-256（前 16 位） |
|---|---:|---|
| `paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.pdf` | 1,179,071 | `1caad1b96ab1af6f` |
| `paper/or_v12_20261201/S_HetMOO_Electronic_Companion.pdf` | 668,662 | `76cd73ffedaca898` |
| `paper/or_v12_20261201/S_HetMOO_Proofs.lean` | 15,726 | `9133ebeaa1d32392` |
| `paper/or_v12_20261201/SYMBOLIC_PROOF_AUDIT.json` | 4,163 | `5c98fdc6b16a2e2f` |
| `paper/or_v12_20261201/verify_or_v12_manuscript.py` | 16,369 | `c92412df988c2caa` |
| `paper/or_v12_20261201/generate_sfa_audit.py` | 15,431 | `e121db5cf3ee5159` |
| `paper/or_v12_20261201/NOTATION_AND_EQUATION_CATALOG.md` | 28,915 | `bc5820952abff20d` |
| `paper/or_v12_20261201/SCOPED_SYMBOL_REGISTER.md` | 40,301 | `90516e62402cc88b` |
| `paper/or_v12_20261201/figures/fig1_scaling_synthetic.pdf` | 55,147 | `439b44957fe82825` |
| `paper/or_v12_20261201/figures/fig2_mechanism_diagnostics.pdf` | 45,586 | `c03fff406f6bdfe9` |
| `paper/or_v12_20261201/figures/fig3_iterative_trajectories.pdf` | 78,482 | `8ea1e3b4c7cd59bc` |
| `paper/or_v12_20261201/figures/fig4_ablation_sensitivity.pdf` | 49,028 | `6d1dc48b0eb38130` |
| `paper/or_v12_20261201/figures/fig5_ed24_operational.pdf` | 66,312 | `27ef860367d59e95` |
| `paper/or_v12_20261201/figures/fig6_microgrid24_operational.pdf` | 55,363 | `4554f3ea26a62269` |
| `paper/or_v12_20261201/figures/FIGURE_INPUT_AND_COVERAGE.json` | 8,579 | `975cc307b54b162d` |
| `paper/or_v12_20261201/Cover_Letter_OR_Draft.md` | 2,291 | `36d80474d2950e7e` |
| `paper/or_v12_20261201/REBUILD.md` | 4,184 | `29115cfefdab41fc` |

### 实际投稿前仅剩的作者侧事项（第二类 Stage E，不涉及算法或仿真改动）
1. **填实 [Cover_Letter_OR_Draft.md](paper/or_v12_20261201/Cover_Letter_OR_Draft.md) 中的 4 处方括号作者事实声明**：通讯作者署名与单位、未一稿多投确认、全体作者同意声明、资助与利益冲突声明。
2. **落定代码/数据公开获取入口**：确定 ScholarOne 附件或实际公开代码仓链接后，填入主文末尾 *Data and Code Availability* 段落。
3. **核对 *Operations Research* 适用模板对 EC 版式的要求**：当前主文已满足 `11pt / 1in / 1.5 倍行距 / 非文献含表 30 页`；EC 为 `34 页`（`0.90in` 页边距、`1.18` 行距紧排），上传前按所选官方 INFORMS 模板确认是否需做 EC 版式适配。
