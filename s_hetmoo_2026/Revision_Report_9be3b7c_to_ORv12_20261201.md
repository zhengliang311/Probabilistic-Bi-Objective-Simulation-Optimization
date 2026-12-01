# `9be3b7c (OR-v11) → OR-v12` 逐项修改记录、科学依据与零未发表残留收口报告（2026-12-01）

> **基线提交**：`a2ce74a` / `9be3b7c`（`OR-v11`），分支 `codex/shetmoo-stage3-20261124`  
> **审阅依据**：[Review_9be3b7c_20261201.md](../reviews/review_9be3b7c_20261201/Review_9be3b7c_20261201.md)（19 页独立评审）、[Improvement_Plan_9be3b7c_20261201.md](../reviews/review_9be3b7c_20261201/Improvement_Plan_9be3b7c_20261201.md)（阶段 A–D 已完成项）、[COMPLETION_RECORD.md](../reviews/review_9be3b7c_20261201/COMPLETION_RECORD.md) 以及作者明确要求——**全面落定第一类 1–5 项收口，并从主文、电子补充材料、全部图表、参考文献、投稿信及伴随文件中彻底清除 Tan 未发表前身参考稿件的全部算法、比较器、缩略语、引文与命名痕迹**（仅保留其写作范式参考，不让任何未发表内容进入投稿件）。  
> **机器生成对照与不变性核验**：[comparison_9be3b7c_to_or_v12.md](cluster/or_v12_20261201/comparison_9be3b7c_to_or_v12.md) / [COMPARISON_9be3b7c_to_ORv12.json](cluster/or_v12_20261201/COMPARISON_9be3b7c_to_ORv12.json)（由 [compare_revisions_9be3b7c_to_or_v12.py](cluster/or_v12_20261201/compare_revisions_9be3b7c_to_or_v12.py) 生成）  
> **最终投稿目录**：[paper/or_v12_20261201/](paper/or_v12_20261201/)（全部历史目录 `paper/or_v4..v11/`、`results_or_v4..v10/`、`cluster/or_v4..v11/` 保持原样只读不动）  
> **学术诚信与零仿真底线**：本轮**新增仿真运行严格为 `0`**；核心求解器 `s_hetmoo/optimizer.py` 与 `s_hetmoo/surrogate.py` 相对 `9be3b7c` **0 行变动**（相对 `b72d1f1` `ast_identical = True`）；受保护路径（`baselines/`、`benchmarks/`、`ed_staffing_24.py`、`microgrid_bess_24.py`、`skeleton.py`、`acquisition.py`）与 `results_or_v10_20261130/merged/` **0 文件改动**；移除未发表比较器后，全部剩余已发表比较器家族的双侧配对 Wilcoxon–Holm 检验 $p$ 值均基于既有全精度结果严格重算，并 **100% 诚实披露全部 3 处显著性边界变化**（含 2 处对 `S-HetMOO` 新增临界不利项）。

---

## 一、本轮修订目标与核心收口清单

本轮在 `9be3b7c`（`OR-v11`）及 `review_9be3b7c_20261201` 独立审阅修订副本（`paper/review_revision_9be3b7c_20261201/`）基础上，一次性完成 **6 项收口工作**：

1. **整合 `review_9be3b7c_20261201` 阶段 A–D 全部有益改进并建独立洁净定稿目录 `paper/or_v12_20261201/`**：
   - 继承 EC 附录 A 完整尾校准机制（式 `(A.7)` 筛选、中心化标准化、线性插值上分位、样本量修正与融合上截断）及第 4 信赖域标量化正常回退分支；
   - 继承正文连续机制说明（§4.2）、收窄理论措辞（去掉 `r_0=3` 过宽表述与纯误差锚点“一般必要条件”夸大）、EC Table C.21 差值单位更正为百分点（`percentage points`）、精简引言/综述/结论重复防御句以及 `REBUILD.md` / `verify_symbolic_proofs.py` 的诚实范围界定。
2. **补齐第一类审阅 3 处未收口微瑕**：
   - **EC Table A.1**（[ec_appendix_a_algorithms.tex](paper/or_v12_20261201/ec_appendix_a_algorithms.tex)）：新增 `Tail calibration` 固定常数行 $(m_{\mathrm{tail,min}}, u_{\max}, \text{gates}, \kappa, \Delta q_{\max}) = (25, 0.985, 0.35/0.25/1.75, 25, +0.38)$，使新补写的式 `(A.7)` 与总参数表 100% 对齐；
   - **EC Appendix B Proposition 2 标题统一**（[ec_appendix_b_proofs.tex](paper/or_v12_20261201/ec_appendix_b_proofs.tex)）：将 §B.3 小节标题与 *Proof of Proposition 2* 标题统一为 *Weighted Within-Design Sum-of-Squares Calibration / Identity*，消除与主文 §3.2 的措辞残留分歧；
   - **修正 `OR-v11` 修订报告 4 处偏宽表述**（[Revision_Report_b72d1f1_to_ORv11_20261201.md](Revision_Report_b72d1f1_to_ORv11_20261201.md)）：补充勘误并直接收紧 `18,978,000` 统计口径、12 条无 DOI 文献表述、SymPy 7 类核对范围及三层复现范围。
3. **彻底清除 Tan 未发表前身稿件的一切内容、算法、缩写、引文与命名痕迹**：
   - **外部比较器收口**：从主文、EC、全部 9 份数据驱动表格（Table 2, Table 4, EC Tables C.2–C.10, C.13–C.14, C.19, C.21）与 4 份重绘图（Figs. 1, 2, 5, 6）中完整剔除 `POSLS-KG (VEPM)`（内部标识 `Tan-GPR-KG-Fixed`），仅保留 **5 项 100% 源自已发表同行评议文献的外部基线**（`BoTorch-qLogNEHVI`、`SAASBO-cMOO`、`MORBO-c`、`hetGP-cParEGO`、`SK-EHVI-Rep`）及内部消融对照（合成 8 法、运营 9 法）；
   - **测试题名称脱敏**：将 P1–P3 的展示名称统一由 `Het-RZDT1 / Het-RZDT2 / Het-RZDT5-Smooth` 改为经典 ZDT 衍生命名 **`Het-ZDT1 / Het-ZDT2 / Het-ZDT5-Smooth`**（与既有结果 CSV 一一映射，不改动底层测试函数与实验记录）；
   - **文献、表 1、正文、符号表与投稿信彻底清理**：移除 `Anonymous2023Working`（主文 71→**70** 篇 100% 已发表文献，EC 16→**13** 篇 100% 已发表文献，同时移除 EC 中仅用于旧比较器说明的 `Negoescu2011` 与 `Zheng2022`；主文保留已发表的 `Negoescu2011` 和 *EJOR* 2022 `Zheng2022`）；将主文 Table 1 中 `Linear-belief KG / VEPM` 行改为 `Linear-belief KG`（`Negoescu, Frazier, and Powell 2011`）；清除 `main_sec1_to_4.tex`、EC §C.1、`Cover_Letter_OR_Draft.md`、`SCOPED_SYMBOL_REGISTER.md`（移除 `M216` $\zeta_x$，389→**388** 语义对象族）与 `generate_sfa_audit.py`（55→**53** 登记缩略语）中的全部 `VEPM` / `POSLS-KG` / `unpublished precursor` 痕迹。
4. **精确双精度零仿真重算所有统计检验、图表与总调用账本**（[generate_or_v12_assets.py](paper/generate_or_v12_assets.py)）：
   - 直接读取 `results_or_v10_20261130/merged/` 与 `cluster/or_v11_20261201/` 全精度 `wilcoxon_p` 原始检验记录，在缩小后的已发表比较器家族（合成 7 个比较器、运营 8 个比较器）上严格重算 Holm–Bonferroni 步降校正 $p$ 值（同时覆盖原始 20 种子与 15 种子剔除先导敏感性）；
   - 重绘 Figs. 1, 2, 5, 6（其中 Fig. 5 可靠度主轴 `70–100%`、Fig. 6 `75–100%`，100% 囊括所有观测点且无遗漏），保留已无视觉碰撞的 Fig. 3 与 Fig. 4，同步刷新全部 9 份 LaTeX 表格与 `FIGURE_INPUT_AND_COVERAGE.json`。

---

## 二、6 外部 → 5 已发表外部基线精确对账与 Holm 边界披露

### 2.1 运行数、调用数与参考文献对账（零新增仿真）

| 口径项 | `OR-v11`（含 1 项未发表比较器） | `OR-v12`（100% 已发表外部基线） | 变化说明 |
|---|---:|---:|---|
| 去重汇报源运行数 | 7,000 | **6,280** | 剔除 720 次未发表比较器运行（600 合成 + 120 工程） |
| 含共享消融别名表行数 | 7,160 | **6,440** | 保留全部 160 条共享消融对照行 |
| 优化 + 单次终态 OOS 部署调用 | 13,120,000 | **11,447,000** | 剔除未发表比较器 1,673,000 次部署调用 |
| 工程轨迹诊断额外 OOS 调用 | 5,858,000 | **5,858,000** | 仅属 `S-HetMOO` 轨迹检查点（含 842,000 终态重复），不变 |
| **本报告源运行及其轨迹诊断总调用** | **18,978,000** | **17,305,000** | 严格加和守恒，新增仿真 = `0` |
| 主文参考文献数（精确双射） | 71 | **70** | 100% 已发表同行评议文献（59 条附核实 DOI + 11 条已发表会议/图书） |
| EC 参考文献数（精确双射） | 16 | **13** | 100% 已发表同行评议文献（移除 `Anonymous2023Working` 及不再引用的 `Negoescu2011`/`Zheng2022`） |

### 2.2 合成与运营主结论汇总（5 项已发表外部基线，20 种子 & 15 种子）

- **合成 10 题（$N=800$，20 种子）**：`S-HetMOO` 均值可行 HV 为 **93.76%**（对比 5 项已发表外部基线均值 `88.58%–93.38%`，及 `Hom-S-MOO` `89.58%`），均值 CVR **0.77%**（远低于 5 项外部基线 `2.98%–10.75%` 及 `Hom-S-MOO` `4.27%`）；对 5 项已发表外部基线 50 组配对比较为 **14 胜 / 7 负 / 29 不显著**（其中 `MORBO-c` 7/0/3、`hetGP-cParEGO` 3/1/6、`BoTorch-qLogNEHVI` 2/3/5、`SK-EHVI-Rep` 1/1/8、`SAASBO-cMOO` 1/2/7），8 个未打乱异方差基准上为 **11 胜 / 1 负 / 28 不显著**，对 `Hom-S-MOO` 在 **8/9** 异方差题上显著胜出（最大 Holm $p = 0.00364$），`HD-Spectral-30` 对全部 **5/5** 已发表外部基线全胜（$p \le 4\times 10^{-5}$）。
- **运营案例（$N=800$，20 种子）**：`ED-Staff-24` 对 5 项已发表外部基线取得 **3 胜 / 0 负 / 2 不显著**（显著胜 `MORBO-c`、`SK-EHVI-Rep`、`hetGP-cParEGO`，校正 $p \le 0.00193$；对 `SAASBO-cMOO`/`BoTorch-qLogNEHVI` 均值高出 `5.27–11.87 pp` 且 CVR 低 `25.9–26.0 pp`，校正 $p=0.1332$），全可行运行率 **60.0%** 居全部 9 法第一；`Microgrid-BESS-24` 在 $N=300$ 仍居全部 9 法第一（`0.00979` 对比 5 外部 `0.00251–0.00554`），$N=800$ 全部配对不显著（$p\in[0.6750, 1.0]$），并完整诚实保留逆变器下垂钳位下的非单调不利表现。
- **15 种子剔除先导敏感性（$N=800$，EC Table C.21）**：仍保持 `Hom-S-MOO` **8/9** 异方差显著胜（最大 Holm $p = 0.0299$）、`HD-Spectral-30` **5/5** 全胜、`ED-Staff-24` **3/0/2** 与微电网不利事实（`0.0074`，`9/15` 无严格可行解）。

### 2.3 Holm 检验家族缩小引致的全部 3 处显著性变化（100% 诚实披露）

因外部基线由 6 项收口为 5 项（比较器总数由 8/9 减至 7/8），Holm 步降乘数略微缩小，共有 **3 处**既有检验由不显著越过 $0.05$ 阈值（其中 **2 处对 `S-HetMOO` 不利**），均已毫无隐瞒地更新至正文与数据表：

| 样本组 | 测试问题 | 预算 $N$ | 比较器 | 原 6-外部 $p_{\mathrm{Holm}}$ | 新 5-外部 $p_{\mathrm{Holm}}$ | 变化与正文/表格标注 |
|---|---|---:|---|---:|---:|---|
| 20 种子主结果 | `Het-ZDT5-Smooth` | 800 | `BoTorch-qLogNEHVI` | `0.0598` | **`0.0498`** | 不显著 → **临界不利（`-0.39 pp`）**，已在主文 §5.1.1 与 Table 2 标注 `^\dagger` |
| 20 种子主结果 | `Microgrid-BESS-24` | 500 | `Unrep-HetMOO` | `0.0561` | **`0.0491`** | 不显著 → **临界不利（`-0.00953`）**，已在主文 §5.2.2 与 Table 4 标注 `^\dagger` |
| 15 种子敏感性 | `Het-ZDT1` | 800 | `hetGP-cParEGO` | `0.0566` | **`0.0472`** | 不显著 → **临界显著胜**，已体现于 EC Table C.21（`3/0/2`） |

---

## 三、全量自动化核验与视觉目检回执（全部 `exit 0`）

| 核验流水线 | 命令 / 工具 | 核验结果 |
|---|---|---|
| **LaTeX 3 轮交替编译** | `pdflatex -interaction=nonstopmode -halt-on-error`（Main & EC 各 3 遍） | **6/6 exit 0**；Main **35 页**（非文献含文末表 **30 页** $\le 30$ + 参考文献 5 页）；EC **34 页**（$\le$ 主文 35 页）；0 错误、0 未定义引用/标签、0 重复引文、0 Overfull > 3pt |
| **零未发表残留全目录 & PDF 文本扫描** | `verify_or_v12_manuscript.py` + PyMuPDF 69 页全文正则扫描 | `paper/or_v12_20261201/` 全源码与双 PDF **严格 `0` 处** `Anonymous2023Working` / `POSLS-KG` / `VEPM` / `RZDT` / `Tan-GPR-KG-Fixed` / `unpublished precursor`（双 PDF 唯一 `\bTan\b` 命中为已发表 *EJOR* 2022 `Zheng, Bao, Xu, & Tan (2022)`） |
| **13 项投稿总检器** | `python paper/or_v12_20261201/verify_or_v12_manuscript.py` | **`PASS`（`n_issues: 0`）**；Main `70/70`、EC `13/13` 精确双射；EC Table A.1 `Tail calibration` 行通过；EC Tables C.1–C.21 完整；受保护路径相对 `8b40d06` 0 改动 |
| **自动化对照与 AST 不变性** | `python cluster/or_v12_20261201/compare_revisions_9be3b7c_to_or_v12.py` | **`PASS`**：`new_simulations_run = 0`、`protected_diff = 0`、`unpublished_leakage_hits = 0`、`optimizer.py` / `surrogate.py` AST 与 `9be3b7c` 及 `b72d1f1` 100% 一致 |
| **符号、公式与首现缩略语审计** | `python paper/or_v12_20261201/generate_sfa_audit.py` | 37 记号组（对应 [SCOPED_SYMBOL_REGISTER.md](paper/or_v12_20261201/SCOPED_SYMBOL_REGISTER.md) **388** 有作用域语义对象族）/ **78** 显示数学块 / **53/53** 登记技术简称 0 失败（同步输出至 [Symbol_Formula_Acronym_Audit_ORv12_20261201.md](Symbol_Formula_Acronym_Audit_ORv12_20261201.md)） |
| **Lean 4.36.0 形式化核验** | `lean paper/or_v12_20261201/S_HetMOO_Proofs.lean` | **9/9 theorems verified**，0 `sorry`，仅标准公理 |
| **SymPy 符号与数值核验** | `python paper/or_v12_20261201/verify_symbolic_proofs.py` | **7 类符号与特殊函数核对通过**；25 组随机 8×8 ARD UK `max_loo_err = 2.40e-14`、Rank-1 `8.33e-17`；15/15 二项 KL 通过 |
| **单元测试回归** | `pytest -q s_hetmoo_2026/s_hetmoo/test_s_hetmoo.py` | **23/23 passed**（0 failed） |
| **全 6 图 + 15 页 PDF 渲染目检** | 150 DPI 渲染抽查全部 6 幅图、Main Tables 1–4 & Figs. 1/3/5/6 页、EC Table A.1 / §B.3 / Table C.2 / Tables C.19–C.21 / EC References | 零图例碰撞、零坐标裁切、零公式越界、Table A.1 尾校准行与 Table C.21 百分点口径清晰无误、全套图表彻底无未发表内容 |

---

## 四、核心交付物 SHA-256 指纹摘要与投稿前作者待办（第二类 Stage E）

完整 20 文件行变动明细与 25 份成品 SHA-256 指纹账本已固化于 [comparison_9be3b7c_to_or_v12.md](cluster/or_v12_20261201/comparison_9be3b7c_to_or_v12.md)，核心 PDF 与校验指纹如下：

| 交付文件 | Bytes | SHA-256（前 16 位） |
|---|---:|---|
| `paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.pdf` | 1,179,071 | `1caad1b96ab1af6f` |
| `paper/or_v12_20261201/S_HetMOO_Electronic_Companion.pdf` | 668,662 | `76cd73ffedaca898` |
| `paper/or_v12_20261201/S_HetMOO_Proofs.lean` | 15,726 | `9133ebeaa1d32392` |
| `paper/or_v12_20261201/SYMBOLIC_PROOF_AUDIT.json` | 4,163 | `5c98fdc6b16a2e2f` |
| `paper/or_v12_20261201/verify_or_v12_manuscript.py` | 16,369 | `c92412df988c2caa` |
| `paper/or_v12_20261201/Cover_Letter_OR_Draft.md` | 2,291 | `36d80474d2950e7e` |
| `paper/or_v12_20261201/REBUILD.md` | 4,184 | `29115cfefdab41fc` |

### 实际投稿前仍需作者亲自敲定的第二类事项（Stage E，不涉实验或算法变更）
1. **填实 [Cover_Letter_OR_Draft.md](paper/or_v12_20261201/Cover_Letter_OR_Draft.md) 中的 4 处方括号作者事实声明**：通讯作者署名与单位、未一稿多投确认、全体作者同意声明、资助与利益冲突声明（已移除未发表前身披露项）。
2. **落定代码/数据公开获取入口**：确定 ScholarOne 附件或实际公开代码仓地址后，填入主文末尾 *Data and Code Availability* 段落。
3. **核对 *Operations Research* 适用 EC 版式要求**：当前主文已严格满足 `11pt / 1in / 1.5 倍行距 / 非文献含表 30 页`；EC 为 `34 页`（`0.90in` 页边距、`1.18` 行距紧排），投稿上传前请依所选官方 INFORMS 模板确认是否需调整 EC 版式或精简非核心明细表。
