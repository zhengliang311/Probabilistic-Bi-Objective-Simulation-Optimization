# `30f27f0 (OR-v12) → OR-v13` 独立审阅研判、逐项修改记录与 *Operations Research* 终稿精修报告（2026-12-25）

> **基线提交**：`30f27f0`（`OR-v12`），分支 `codex/shetmoo-stage3-20261124`  
> **独立审阅与执行方案依据**：[Review_30f27f0_20261201.md](../reviews/review_30f27f0_20261201/Review_30f27f0_20261201.md)、[Improvement_Plan_30f27f0_20261201.md](../reviews/review_30f27f0_20261201/Improvement_Plan_30f27f0_20261201.md)、[COMPLETE_SIGNIFICANCE_CORRECTION.md](../reviews/review_30f27f0_20261201/COMPLETE_SIGNIFICANCE_CORRECTION.md)、[TASK_RECEIPTS.md](../reviews/review_30f27f0_20261201/TASK_RECEIPTS.md)（GPU2 `t43832` 回执）与 [Research_Plan_and_Pipeline_ORv13_20261225.md](Research_Plan_and_Pipeline_ORv13_20261225.md)  
> **零仿真端到端重建与全量 Holm 核账脚本**：[generate_or_v13_assets.py](paper/generate_or_v13_assets.py)（输出 [HOLM_FAMILY_AUDIT.json](cluster/or_v13_20261225/HOLM_FAMILY_AUDIT.json)、[HOLM_FAMILY_SHIFTS.csv](cluster/or_v13_20261225/HOLM_FAMILY_SHIFTS.csv)、[HOLM_RETAINED_COMPARISONS.csv](cluster/or_v13_20261225/HOLM_RETAINED_COMPARISONS.csv) 与 [OR_V13_METRICS_SUMMARY.json](cluster/or_v13_20261225/OR_V13_METRICS_SUMMARY.json)）  
> **机器生成修改对照与 SHA-256 账本**：[comparison_30f27f0_to_or_v13.md](cluster/or_v13_20261225/comparison_30f27f0_to_or_v13.md) / [COMPARISON_30f27f0_to_ORv13.json](cluster/or_v13_20261225/COMPARISON_30f27f0_to_ORv13.json)（由 [compare_revisions_30f27f0_to_or_v13.py](cluster/or_v13_20261225/compare_revisions_30f27f0_to_or_v13.py) 自动生成）  
> **最终投稿目录**：[paper/or_v13_20261225/](paper/or_v13_20261225/)（全部历史目录 `paper/or_v4..v12/`、求解器 `s_hetmoo/`、外部基线 `baselines/`、基准 `benchmarks/`、仿真器 `engineering_cases/` 与结果归并 `results_or_v10_20261130/merged/` 保持 **0 行改动、只读不动**；**新增仿真严格为 `0`**）

---

## 一、对 `review_30f27f0_20261201` 评审结论的采纳与深化

1. **全面采纳 `review_30f27f0_20261201` 查实的 7 项硬技术修正**：
   - 彻底废除 `OR-v12` 对照脚本中的硬编码 3 行变化列表，改由 `sensitivity_wilcoxon_holm.csv` 全自动重算全部 **588→516** 项保留比较（72 组），精确还原全部 **11 项** 跨 0.05 阈值状态变化（20 种子 5 项：3 胜 2 负；15 种子 6 项：2 胜 4 负），并与 GPU2 `t43832` 回执误差 `0.000e+00` 逐位对齐；
   - 修复 `generate_or_v12_assets.py:888` 可达 `NameError`（`PROB_DISPLAY → DISPLAY_PROB`），并在 [generate_or_v13_assets.py](paper/generate_or_v13_assets.py) 中完成**端到端全量零仿真重建**（9 份数据表、Figs. 1/2/5/6 与 `FIGURE_INPUT_AND_COVERAGE.json` 一次性退出 `0`）；
   - 将 EC 配对表 `tables/ec_pairwise.tex` 统一升级为 4 位小数 $p$ 值显示（消除 `0.0498` 误排成 `0.050` 的视觉歧义），并将正文上界严格向上取整（`p <= 4.01e-5`、`p <= 0.00194`、`p < 10^{-4}`）；
   - 补引经典 ZDT 来源 `Zitzler, Deb, and Thiele (2000)`（DOI `10.1162/106365600568202`）并在 EC §C.1 完整披露 P1–P3 离散格点均值、标准差、阈值与参考点；
   - 将 EC 尾校准四项右偏激活不等式改为逐行显示，将 EC Table A.1 `Tail calibration` 符号栏改为普通英文 `Tail-rule constants`（消除 4 个未登记一次性记号）；
   - 修正 [Revision_Report_9be3b7c_to_ORv12_20261201.md](Revision_Report_9be3b7c_to_ORv12_20261201.md) 4 项勘误（3→11 项统计变化、`_calibrate_tail_quantile`、`acquisition.py:149–183`、`DISPLAY_PROB` 及“五项已发表方法适配实现”规范称呼）；
   - 将摘要否定式防御短语改为正面准确表述，不纳入任何 Tan 未发表稿件的引文、算法、比较器或实验结果。
2. **在审阅副本基础上进一步落定 *Operations Research* 顶刊级精修（`OR-v13`）**：
   - **消除新引入符号冲突**：将审阅副本新增的 P1–P3 归一化坐标 `u_j` 改为零冲突记号 $\check{x}_j = x_j / x_{U,j}$（杜绝与 Lemma 2 残差向量 $u_k(x)$、Lemma 5 阈值 $u$、Stage-2 $u_{\mu,i}$ 及 $u_{\mathrm{tail}}$ 的视觉重名），并将 P1–P3 均值与标准差展开为分通道逐行排版；
   - **增补两篇本地 *OR/IJOC* 语料强相关定位文献**：从 `E:\从Dell移动到X1\OR-JOC文献` 核实引入 `Herzel, Ruzika, and Thielen (2021, IJOC)`（区分有限 Pareto 近似与精确前沿表示）及 `Müller and Day (2019, IJOC)`（区分仿真失败隐约束与物理随机机会约束），主文精确双射 **73/73**（62 核实 DOI），EC **14/14**；
   - **一条公式一行 + 充分数理/物理阐释**：将主文 §§3–4 六处拥挤行内公式（$p(x)/\Fcal^*/\mathcal{P}^*$、$q(x)$、$\bar Y_{k,i}/\mathrm{SSE}_{k,i}/d_{k,i}$、$\eta_a/\sigma_a$、$L_{\mathrm{lev},t}(x)$、$\delta_{k,i}$、$w_{\mathrm{hyb},i}/\tilde s_{3,i}^2$）与 EC Algorithm A.2 残差融合目标公式全部拆分为逐行独立显示并补写物理/几何涵义；
   - **章节引领段、正式编号与 4 条去防御化铁律**：补齐 §3、§4、§5.1 章节引领段；将 EC Appendix A 四个无编号小节升级为正式编号 `A.1–A.4`；全面清除正文与 EC 残留的工程集群/开发日志用语（`heterogeneous cluster nodes`、`Exact aliases`、`earlier discarded configurations`）及反问式防御句，按“结论→机理→具体条件”重构 §5–§6，严守 **主文 35 页（非文献含文末表严格 30 页 $\le 30$）、EC 35 页（$\le$ 主文）**。

---

## 二、逐项具体修改对照表（`30f27f0 → OR-v13`，共 14 项）

| 编号 | 文件与位置 | 修改前（`30f27f0 / OR-v12`） | 修改后（`OR-v13`） | 依据与科学理由 |
|---|---|---|---|---|
| **R1** | [generate_or_v13_assets.py](paper/generate_or_v13_assets.py)；[compare_revisions_30f27f0_to_or_v13.py](cluster/or_v13_20261225/compare_revisions_30f27f0_to_or_v13.py) | `compare_revisions_9be3b7c_to_or_v12.py` 硬编码 3 项变化且有误；`generate_or_v12_assets.py:888` 存在 `PROB_DISPLAY` NameError | 修复 `DISPLAY_PROB` 并端到端零仿真重建 9 表 + 4 重绘图；由 `sensitivity_wilcoxon_holm.csv` 全自动机算全部 588→516 项差分（原家族误差 `0.0`，全部 11 项状态变化与 GPU2 `t43832` 误差 `0.000e+00`） | `review_30f27f0` §4.1/§4.2 & `t43832` 回执：杜绝手写账本误差并确保归档重建脚本 100% 端到端可执行。 |
| **R2** | [tables/ec_pairwise.tex](paper/or_v13_20261225/tables/ec_pairwise.tex)；[S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v13_20261225/S_HetMOO_Operations_Research_Manuscript.tex#L97,L131,L153) | 配对表 $p\ge 0.001$ 排 3 位小数（`0.0498` 误显为 `0.050`）；正文上界略微向下舍入（`4e-5`、`0.00193`） | 配对表统一 4 位小数（`0.0498`、`0.0499`、`0.0491` 清晰无歧义）；正文同步严格上界 `p <= 4.01e-5`、`p <= 0.00194`、`p < 10^{-4}` | `review_30f27f0` 附录 B：消除临界 $p$ 值显示歧义，保证全部统计不等式严格成立。 |
| **R3** | [bibliography_or_v10.tex](paper/or_v13_20261225/bibliography_or_v10.tex)；[bibliography_ec_or_v10.tex](paper/or_v13_20261225/bibliography_ec_or_v10.tex)；[S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v13_20261225/S_HetMOO_Operations_Research_Manuscript.tex#L68)；[ec_appendix_c_specs.tex](paper/or_v13_20261225/ec_appendix_c_specs.tex#L37-L76) | 未引 `Zitzler2000`，EC 未列 P1–P3 具体响应公式；审阅副本新引入的 `u_j` 与多处 $u$ 记号重名 | 补引 `Zitzler, Deb, and Thiele (2000)`，EC §C.1 以零冲突归一化坐标 $\check{x}_j = x_j/x_{U,j}$ 与 $g_{\mathrm{ZDT}}(\check{x})$ 分通道逐行给出 P1–P3 精确均值、标准差、阈值与参考点（与 `synthetic_suite.py:77–103` 100% 一致），并明确 P3 为平滑整数格比值问题 | `review_30f27f0` §4.3 + 用户零冲突符号标准：精准还原经典来源、源码定义与零符号碰撞。 |
| **R4** | [bibliography_or_v10.tex](paper/or_v13_20261225/bibliography_or_v10.tex)；[main_sec1_to_4.tex](paper/or_v13_20261225/main_sec1_to_4.tex#L31,L49) | §2 未直接引入 `OR-JOC文献` 中关于多目标近似 vs 表示与隐约束的两篇强相关 *IJOC* 文献 | 新增 `Herzel, Ruzika, and Thielen (2021, IJOC)` 与 `Müller and Day (2019, IJOC)`（主文 73/73、EC 14/14 精确双射；62 核实 DOI） | 对标 `E:\从Dell移动到X1\OR-JOC文献` 41 篇 *OR/IJOC* 语料：锐化有限 Pareto 近似定位及随机机会约束与隐约束的界限。 |
| **R5** | [ec_appendix_a_algorithms.tex](paper/or_v13_20261225/ec_appendix_a_algorithms.tex#L71-L82,L190-L202,L309) | Algorithm A.2 残差融合公式与尾校准四条件挤在行内；Table A.1 含 4 个未登记一次性记号；4 个小节无编号 `\subsection*` | 4 个小节升级为正式编号 `A.1–A.4` 并增补附录引领句；残差融合公式与四项尾校准条件全部逐行显示；Table A.1 改写为普通英文 `Tail-rule constants` | `review_30f27f0` T1/T2 + 用户一条公式一行与正式分节规范。 |
| **R6** | [main_sec1_to_4.tex](paper/or_v13_20261225/main_sec1_to_4.tex#L60-L335) | §§3–4 六处核心定义挤在行内；§3/§4 引领段偏简略 | 强化 §3、§4 章节引领段；逐行独立显示 $p(x)/\Fcal^*/\mathcal{P}^*$、$q(x)$、$\bar Y_{k,i}/\mathrm{SSE}_{k,i}/d_{k,i}$、$\eta_a/\sigma_a$、$L_{\mathrm{lev},t}(x)$、$\delta_{k,i}$ 与 $w_{\mathrm{hyb},i}/\tilde s_{3,i}^2$ 并补齐物理/几何涵义阐释 | 对标 *Ankenman et al. (2010)* 与 *Salemi et al. (2019)* 写作结构及用户“一条公式一行 + 深度机理阐释”要求。 |
| **R7** | [S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v13_20261225/S_HetMOO_Operations_Research_Manuscript.tex#L43,L61-L195) | Abstract 含否定式防御短语；§5.1 缺引领段直跳 `\subsubsection`；§5 含 `heterogeneous cluster nodes` 及多处反问式防御句与重复数字堆砌 | Abstract 改为正面结构依赖收益表述；补齐 §5.1 引领段；按 4 条去防御化铁律全面精炼 §5–§6（删去集群硬件与反问防御句，结论→原因→具体条件，保留 100% 真实正反数值与 5 种子重叠敏感性），主文严格收敛至 **35 页（非文献 30 页）** | 用户 4 条去防御化铁律、去工程日志化与 *OR* 30 页非文献红线。 |
| **R8** | [ec_appendix_c_tables.tex](paper/or_v13_20261225/ec_appendix_c_tables.tex#L4-L64) | 含 `Exact aliases`、`earlier discarded configurations` 及多处否定式防御句；未明示 15 种子 `Het-ZDT1` 无复制优势 | 清除全部开发日志与防御套话，补明 15 种子 `Het-ZDT1 vs Unrep-HetMOO`（`+2.24 pp, p=0.0410`），完整保留 `6,280` 运行 / `17,305,000` 总调用与 `Microgrid 9/15` 事实 | `review_30f27f0` §4.1 + 用户去开发日志杂枝要求。 |
| **R9** | [SCOPED_SYMBOL_REGISTER.md](paper/or_v13_20261225/SCOPED_SYMBOL_REGISTER.md)；[generate_sfa_audit.py](paper/or_v13_20261225/generate_sfa_audit.py)；[verify_or_v13_manuscript.py](paper/or_v13_20261225/verify_or_v13_manuscript.py)；[REBUILD.md](paper/or_v13_20261225/REBUILD.md)；[Revision_Report_9be3b7c_to_ORv12_20261201.md](Revision_Report_9be3b7c_to_ORv12_20261201.md) | 符号表 388 族、简称 53 个、13 项校验器、旧报告存 4 项文档/脚本误差 | 同步 390 语义对象族（`E224: \check{x}_j`, `E225: g_{\mathrm{ZDT}}`）、94 显示块、54/54 首现简称（含 `ZDT`）、14 项总检器（新增禁 `\paragraph{}`、禁工程/日志词、检 `A.1–A.4` 与 `Tail-rule constants`）、`REBUILD.md` 与 `OR-v12` 报告 4 项勘误 | 全链路文档、校验器与历史档案 100% 自洽。 |

---

## 三、机器生成的全部 11 项 Holm 显著性状态变化（零硬编码，与 GPU2 `t43832` 误差 `0.0`）

下表完全由 [generate_or_v13_assets.py](paper/generate_or_v13_assets.py) 从原始双精度 `sensitivity_wilcoxon_holm.csv`（588→516 项保留比较，72 组）自动生成，并与 GPU2 服务器任务 `t43832` 独立回执逐位核验一致（`max_abs_diff = 0.000e+00`）：

| 样本组 | 测试问题 | 预算 $N$ | 比较器 | HV 差值 | 旧 $p_{\mathrm{Holm}}$ | 新 $p_{\mathrm{Holm}}$ | 状态变化 |
|---|---|---:|---|---:|---:|---:|---|
| 15 种子 | `HD-Skewed-20` | 500 | `hetGP-cParEGO` | -2.5508 pp | 0.050171 | 0.041809 | `NS → Loss` |
| 15 种子 | `HD-Sparse-50` | 300 | `MORBO-c` | -3.0920 pp | 0.051270 | 0.041016 | `NS → Loss` |
| 15 种子 | `HD-Sparse-50` | 300 | `Hom-S-MOO` | +4.2041 pp | 0.051270 | 0.041016 | `NS → Win` |
| 15 种子 | `Het-ZDT1` | 800 | `MORBO-c` | +5.0475 pp | 0.051270 | 0.041016 | `NS → Win` |
| 15 种子 | `Het-ZDT1` | 800 | `Unrep-HetMOO` | -2.2357 pp | 0.051270 | 0.041016 | `NS → Loss` |
| 15 种子 | `Het-ZDT5-Smooth` | 300 | `hetGP-cParEGO` | -0.5102 pp | 0.057224 | 0.042918 | `NS → Loss` |
| 20 种子 | `HD-Spectral-30-Permuted` | 500 | `MORBO-c` | +2.2026 pp | 0.051544 | 0.034363 | `NS → Win` |
| 20 种子 | `HD-Spectral-30-Permuted` | 500 | `Hom-S-MOO` | +1.1536 pp | 0.079979 | 0.039989 | `NS → Win` |
| 20 种子 | `Het-ZDT1` | 300 | `BoTorch-qLogNEHVI` | +6.5947 pp | 0.058159 | 0.049850 | `NS → Win` |
| 20 种子 | `Het-ZDT5-Smooth` | 800 | `BoTorch-qLogNEHVI` | -0.3887 pp | 0.058095 | 0.049795 | `NS → Loss` |
| 20 种子 | `Microgrid-BESS-24` | 500 | `Unrep-HetMOO` | -0.0095 | 0.055200 | 0.049067 | `NS → Loss` |

注：上述 11 项全部为同一批已存数据因检验家族从 6 外部收口至 5 外部所引发的步降阈值跨越，核心 $N=800$ 结论完全不变（对五项已发表方法适配实现 **14 胜 / 7 负 / 29 不显著**、对 `Hom-S-MOO` **8/9** 异方差显著胜、`HD-Spectral-30` **5/5** 全胜、`ED-Staff-24` 三预算均为 **3/0/2**、微电网 $N=800$ 全不显著且 15 种子 `9/15` 无严格可行解）。

---

## 四、全套核验回执与核心交付物 SHA-256 指纹

| 核验流水线 | 命令 / 工具 | 结果 |
|---|---|---|
| **端到端零仿真资产与 Holm 重算** | `python paper/generate_or_v13_assets.py` | **`OK`**：9 表 + 4 重绘图 + `FIGURE_INPUT_AND_COVERAGE.json` 全数生成；`max_old_family_discrepancy = 0.0`；11/11 变化与 GPU2 `t43832` 误差 `0.000e+00` |
| **LaTeX 3 轮交替编译** | `pdflatex -interaction=nonstopmode -halt-on-error`（Main & EC 各 3 遍） | **6/6 exit 0**；Main **35 页**（正文 27 页 + 文末表 3 页 = 非文献 **30 页** $\le 30$，参考文献 5 页）；EC **35 页**（$\le$ 主文）；0 错误、0 未定义引用/标签、0 Overfull > 3pt |
| **14 项投稿总检器** | `python paper/or_v13_20261225/verify_or_v13_manuscript.py` | **`PASS`（`n_issues: 0`）**；Main `73/73`、EC `14/14` 精确双射；0 未发表残留；0 工程/日志词；0 `\paragraph{}`；Lean 4 `9/9`；SymPy 通过；受保护路径相对 `8b40d06` 0 改动 |
| **自动对照与 AST 不变性** | `python cluster/or_v13_20261225/compare_revisions_30f27f0_to_or_v13.py` | **`PASS`**：`new_simulations_run = 0`、`protected_diff = 0`、`unpublished_leakage_hits = 0`、`optimizer.py` / `surrogate.py` AST 相对 `30f27f0`（`+0/-0`）及 `b72d1f1` 均 `ast_identical = True` |
| **符号、公式与首现缩略语审计** | `python paper/or_v13_20261225/generate_sfa_audit.py` | **37** 记号组 / **390** 语义对象族（零冲突 $\check{x}_j$）/ **94** 显示数学块 / **54/54** 首现简称 0 失败（同步至 [Symbol_Formula_Acronym_Audit_ORv13_20261225.md](Symbol_Formula_Acronym_Audit_ORv13_20261225.md)） |
| **150 DPI 关键页视觉复核** | 渲染抽检 Main p.1/7/10/11/16/27/33/34/35 与 EC p.4/6/9/17/26/34/35 | 逐行公式、编号 `A.1–A.4`、Table A.1 `Tail-rule constants`、$\check{x}_j$ P1–P3 定义、Table C.10 四位小数 $p$ 值与 p.27 紧凑收尾全部版面洁净、无重叠裁切 |

核心交付成品指纹（完整 18 文件账本见 [comparison_30f27f0_to_or_v13.md](cluster/or_v13_20261225/comparison_30f27f0_to_or_v13.md)）：

| 交付文件 | Bytes | SHA-256（前 16 位） |
|---|---:|---|
| `paper/or_v13_20261225/S_HetMOO_Operations_Research_Manuscript.pdf` | 1,184,102 | `3ce07256b3231566` |
| `paper/or_v13_20261225/S_HetMOO_Electronic_Companion.pdf` | 680,641 | `110ee5c1489ca110` |
| `paper/or_v13_20261225/S_HetMOO_Proofs.lean` | 15,726 | `9133ebeaa1d32392` |
| `paper/or_v13_20261225/SYMBOLIC_PROOF_AUDIT.json` | 4,163 | `5c98fdc6b16a2e2f` |
| `paper/or_v13_20261225/verify_or_v13_manuscript.py` | 16,976 | `22c00f62a2e6554c` |
| `paper/or_v13_20261225/NOTATION_AND_EQUATION_CATALOG.md` | 32,089 | `bbe0a4598fb60966` |
| `paper/or_v13_20261225/SCOPED_SYMBOL_REGISTER.md` | 41,057 | `eb11cf6c7c37a3e7` |

### 投稿前作者侧待办（Stage E，不涉算法或实验改动）
1. 填实 [Cover_Letter_OR_Draft.md](paper/or_v13_20261225/Cover_Letter_OR_Draft.md) 中 4 处方括号作者事实声明（署名与单位、未一稿多投、全体作者同意、资助与利益冲突声明），并由作者据实决定是否向编辑部附带任何历史来源说明；
2. 确定 ScholarOne 附件或公开代码仓链接并填入主文末尾 *Replication materials* 段落；
3. 按拟套用的官方 INFORMS *Operations Research* 模板确认 EC 页边距与行距要求（当前主文已严格满足 `11pt / 1in / 1.5 倍行距 / 非文献含表 30 页`）。


---

## 五、追加修订（2026-12-25）：对标已发表 *Operations Research* / *IJOC* 语料的图表重构与正文统一字体精进

### 1. *OR* / *IJOC* 实刊范例锚定（`E:\从Dell移动到X1\OR-JOC文献`）
对语料库 167 份 PDF 逐一筛查，隔离并精读 **12 篇已发表 *Operations Research*** 及 **27 篇已发表 *INFORMS Journal on Computing*** 论文，并直接视觉剖析代表性实刊图表与 EC 版式（Zhang, Zheng, & Lavaei *OR* 2025；Salemi et al. *OR* 2019；Lu et al. *OR* 2019；Lam & Zhang *OR* 2024；Wang et al. *OR* 2020；Eckman, Henderson, & Shashaani *IJOC* 2023；Wang, Ng, & Haskell *IJOC* Online Supplement），提炼并落实 4 条硬规范：
1. **全稿正文字体统一**：主文、补充材料（含全部正文字段、图题、表题、表内单元与表注）中所有方法名及基准名全面去除 `\texttt{}` 等宽打字机字体（`\SHetMOO` 改为 `S-HetMOO`），PyMuPDF 字体审计确认两份 35 页 PDF 嵌入等宽字体数均为 `mono_fonts = []`；
2. **INFORMS *OR* 图表标题与分层表头规范**：主文与 EC 统一启用 `\captionsetup{labelfont=bf,labelsep=period,font=small}`（粗体 **`Table N.`** / **`Figure N.`** + 英文句点），表注统一为斜体 *\textit{Notes.}*，并在 Main Table 2、Table 4 及 EC Tables C.6–C.10、C.13–C.15 采用分层跨列标题（`Proposed | Internal variants | Published-method adaptations` 与 `Strict 5% criterion | 6.5% sensitivity`）；
3. **重塑 6 张核心矢量图的视觉层级与叙事焦点（零新增仿真、全诚实保留不利边界）**：
   - 统一采用 **STIXGeneral** 学术衬线体与克制配色（主推 `S-HetMOO` 深海牛津蓝 `#0B3C5D` 粗实线 + 置信带，内部对照变体 `Hom-S-MOO` / `Unrep-HetMOO` 柔化虚线/空心点并在两行分组图例中明确标注为 `Proposed & internal` vs `Published adaptations`，彻底消除 `Unrep-HetMOO` 视觉遮盖）；
   - **Fig. 1**：聚焦 6 个异方差结构基准（`Het-ZDT1`, `Het-ZDT2`, `HD-Sparse-50`, `HD-Nonlin-20`, `HD-Spectral-30`, `HD-Skewed-20`；全部 10 题含控制组完整见 Table 2 与 Fig. 2），每子图嵌入 `$N=800$ CVR` 风险铭牌，直观呈现 `S-HetMOO` 对 5 个外部基线的质量–可靠性双优；
   - **Fig. 2**：(a) 添加安全区阴影、帕累托支配虚线与全 8 法无遮挡直标，一眼揭示 `S-HetMOO` 对 `Hom-S-MOO` 与全部 5 个已发表方法适配基线的严格帕累托支配；(b) 分层对比异方差学习簇与同方差/无结构 GP 簇的误差–耗时优势；
   - **Fig. 3**：引入三阶段浅色背景分区（高亮 Stage 3 确认段），(a) 增加 `$t\ge 300$` 局部放大插图，(b)–(c) 采用对数纵轴清晰展示 GD/IGD 几何收敛，(d)–(f) 加入由冻结数据机算的 `$N=800$` 终端基线参考线（`Hom-S-MOO` 与最优外部基线），在不新增任何仿真的前提下直观展现收敛领先与 `Microgrid-BESS-24` 诚实边界；
   - **Fig. 4–6**：统一纳入 [generate_or_v13_assets.py](paper/generate_or_v13_assets.py) 确定性重绘，新增默认 `±1 SE` 稳健阴影带、方向指引箭头及 `≥95%` 目标可行区阴影。
4. **补充材料全 22 张表（Table A.1, C.1–C.21）彻底规范化**：
   - 废除错位 `\shortstack`，Tables C.6–C.10 改为规范双行 `\multirow{2}{*}{...}` 配对表（上行显著差异加粗 `$\mathbf{\Delta}$`，下行括号四位小数 $p$ 值）；
   - 所有跨页 `longtable` 配备 `Table C.X (Continued)` / `Continued on next page` 表头尾、块首唯一标识与组间留白，彻底消除 1–2 行孤行断页；
   - Tables C.11–C.12 将原始代码词 `stage1/stage2/stage3/final` 规范为 `Stage 1 / Stage 2 / Stage 3 / Final`；
   - Tables C.19–C.20 全部仿真次数补齐千位分隔逗号，修复 Table C.19 中 4 行 `ED-Staff-24` $\gamma_{\mathrm{term}}$ 灵敏度行排序错位；
   - Table C.16 拓宽配置列消除单行孤词换行；Table C.21 按论文规范顺序拆分为 `Panel A (Synthetic, %)` 与 `Panel B (Operational, raw scale)`；全部 EC 表配齐自洽 *\textit{Notes.}*。

### 2. 追加修订后最终核验回执与更新指纹
- `python paper/generate_or_v13_assets.py`：`OK`（全部 6 图 + 13 表确定性生成，`holm_shifts = 11`, `max_old_family_discrepancy = 0.0`）；
- `pdflatex` 6 遍交叉编译：**Main 35 页**（非文献含表 **30 页** $\le 30$）、**EC 35 页**（$\le 35$），两份均 `overfull > 3pt = 0 (max = 0.00pt)`、`undef = False`、`mono_fonts = []`；
- `verify_or_v13_manuscript.py` **`PASS`（`n_issues = 0`）**；`generate_sfa_audit.py` **54/54 简称 0 失败**；`compare_revisions_30f27f0_to_or_v13.py` **`PASS`**（`new_simulations_run = 0`, `protected_diff = 0`, `unpublished_leakage_hits = 0`, `max_gpu2_t43832_diff = 0.0`）。

| 最终交付 PDF（更新后） | 页数 | Bytes | SHA-256（前 16 位） | 嵌入等宽字体 |
|---|---:|---:|---|---|
| `paper/or_v13_20261225/S_HetMOO_Operations_Research_Manuscript.pdf` | 35（非文献 30） | 972,431 | `fa35ceb14b07f9a8` | `[]`（0） |
| `paper/or_v13_20261225/S_HetMOO_Electronic_Companion.pdf` | 35 | 699,586 | `cabffba47c513236` | `[]`（0） |
