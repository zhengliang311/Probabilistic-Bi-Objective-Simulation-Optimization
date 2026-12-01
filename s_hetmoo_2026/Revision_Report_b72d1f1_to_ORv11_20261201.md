# `fb3ac0f / b72d1f1 (OR-v10) → OR-v11` 逐项修改记录、科学依据与可追溯终审收口报告（2026-12-01）

> **基线提交**：`fb3ac0f`（`OR-v10` 算法、335 片 HPC 全量 7,160 记录归并及主文/EC 重构）与 `b72d1f1`（`OR-v10` 修订报告、五版本对照账本及 `README.md` 入口），分支 `codex/shetmoo-stage3-20261124`  
> **独立审阅与取证依据**：[Review_b72d1f1_20261130.md](../reviews/review_b72d1f1_20261130/Review_b72d1f1_20261130.md)（71 页独立评审）、[Improvement_Plan_b72d1f1_20261130.md](../reviews/review_b72d1f1_20261130/Improvement_Plan_b72d1f1_20261130.md)（五阶段有界方案）、[COMPLETION_RECORD.md](../reviews/review_b72d1f1_20261130/COMPLETION_RECORD.md) 与服务器零仿真核查回执 [TASK_RECEIPTS.md](cluster/or_v11_20261201/TASK_RECEIPTS.md)  
> **机器生成对照与不变性核验**：[comparison_b72d1f1_to_or_v11.md](cluster/or_v11_20261201/comparison_b72d1f1_to_or_v11.md) / [COMPARISON_b72d1f1_to_ORv11.json](cluster/or_v11_20261201/COMPARISON_b72d1f1_to_ORv11.json)（由 [compare_revisions_b72d1f1_to_or_v11.py](cluster/or_v11_20261201/compare_revisions_b72d1f1_to_or_v11.py) 生成）  
> **最终投稿目录**：[paper/or_v11_20261201/](paper/or_v11_20261201/)（所有历史目录 `paper/or_v4..v10/`、`results_or_v4..v10/`、`cluster/or_v4..v10/` 保持只读不动）  
> **学术诚信与零仿真底线**：本轮**新增仿真与优化运行严格为 `0`**；全部 6 类受保护路径及 `results_or_v10_20261130/merged/` 相对 `b72d1f1` **0 文件改动**；核心求解器 `s_hetmoo/optimizer.py` 与 `s_hetmoo/surrogate.py` 通过 Python AST 抽象语法树等价性检验（`ast_identical = True`，仅修正 9 行过时注释，0 行逻辑变更）；所有既有 20 种子结果与不利算例（`Microgrid-BESS-24`、`HD-Spectral-30-Permuted`、`Homo-Null-20`、`Unrep-HetMOO` 覆盖权衡）100% 完整保留。
> **表述收紧勘误（2026-12-01，依 `review_9be3b7c_20261201` 独立审阅修正 4 处偏宽表述）**：(1) `18,978,000` 为 `OR-v11` 所含 7,000 次规范源运行及其工程轨迹诊断的实际调用之和，而非全部历史探索与先导开发调用；(2) `OR-v11` 71 篇参考文献中 59 条附官方核实 DOI，其余 12 条保留核实题录或匿名未发表说明、不补写未核实 DOI（不把未查得表述为严格证明均无 DOI）；(3) `verify_symbolic_proofs.py` 为 7 类符号与特殊函数核对（含 25 组随机 8×8 ARD UK、有限 $r_0$ 与 15 组二项 KL 数值检核），而非全部数学命题的形式化证明；(4) 复现分为三层——论文目录级 PDF 自包含编译、仓库级由紧凑汇总再生图表与对照表、服务器级从原始 `.jsonl` 复算每运行调用与 15 种子敏感性（原始大轨迹留存服务器，不随轻量仓库分发）。后续 `OR-v12` 已在此基础上进一步移除全部未发表前身内容，详见 [Revision_Report_9be3b7c_to_ORv12_20261201.md](Revision_Report_9be3b7c_to_ORv12_20261201.md)。

---

## 一、本轮修订背景与两阶段演进脉络

在 `fb3ac0f / b72d1f1`（`OR-v10`）提交后，对主文、电子补充材料、源码、71 篇文献与服务器原始汇总进行了系统独立审计，并按**零新增仿真、只修真问题**的原则依次完成了两阶段收口：

1. **阶段 A（独立系统审阅与主体修订：`b72d1f1 → review_revision_b72d1f1_20261130`）**：
   - 通过服务器零仿真任务 `t43690` / `t43692`（复算脚本归档于 [cluster/or_v11_20261201/audit_trace_costs.py](cluster/or_v11_20261201/audit_trace_costs.py) 与 [redraw_figure3.py](cluster/or_v11_20261201/redraw_figure3.py)）查清并纠正四项关键事实口径：Stage-0 先导实际规模与未全通过事实、先导 5 种子复用后的 15 种子稳健性、工程轨迹诊断 OOS 调用漏计（`5,858,000` 次）以及 $t=760$ 与 `Het-RZDT2` $t=110$ 有效样本量口径。
   - 修正理论、算法与证明中的 C1–C6 偏差，对齐 71 篇参考文献元数据并补齐 59 条已核实 DOI，按双盲规范恢复 VEPM 直接未发表前身 `Anonymous2023Working`，全面收敛 *Operations Research* 顶刊叙事风格。
2. **阶段 B（独立交叉审计查漏与投稿级全量收口：`review_revision → OR-v11 (2026-12-01)`）**：
   - 在对阶段 A 修订副本逐文件 Diff 与 PDF 逐页渲染目检中，额外查出并一次性清零 6 类遗留瑕疵：
     1. **Figure 3 视觉碰撞与连字符缺陷**：阶段 A 重绘版 Panel `(f)` 的 `n=17` 撞入图例框与 $t=720$ 红虚线、Panel `(d)` 出现原始双减号 `--`；现由自包含脚本 [generate_or_v11_closure_assets.py](paper/generate_or_v11_closure_assets.py) 重绘至 100% 无碰撞并同步 `FIGURE_INPUT_AND_COVERAGE.json`。
     2. **EC 表格排版瑕疵**：将 `ec_trace.tex` 错放在 Table C.12 下方的 `GD/IGD` 与 `[19]` 表注拆回 Table C.11 下方；将 Table C.21 的 $p_{\mathrm{Holm}}$ 列统一为 4 位小数垂直对齐。
     3. **正文 2 处自我指出的残余表述**：清除 `main_sec1_to_4.tex` 第 56 行模板套话 `"Following the two-level modeling organization of Ankenman et al. (2010),"`，并将第 225 行及 `ec_appendix_a_algorithms.tex` 第 32 行残留的 `"Exact post-pooling Total-SSE conservation"` 统一替换为 `"Weighted within-design sum-of-squares calibration"`。
     4. **8 份未同步的伴随验证文件与 7 份编译日志杂项**：同步 `S_HetMOO_Proofs.lean`（第 7 定理重命名）、`verify_symbolic_proofs.py`、`SYMBOLIC_PROOF_AUDIT.json`、`generate_sfa_audit.py`（修复 `MLE`/`SSE` 正则，55/55 全绿）、新建 13 项总检器 `verify_or_v11_manuscript.py`、删除全部临时构建日志。
     5. **源码过时注释与历史文档勘误**：仅修改 `optimizer.py`（3 行注释）与 `surrogate.py`（6 行注释）（AST 100% 等价），在 `Revision_Report_8b40d06_to_ORv10_20261130.md` 补齐 Stage-0 与轨迹成本勘误，修正审稿交付说明两处 `figure3_corrected/` 死链，拟定 *OR* 投稿信草稿 `Cover_Letter_OR_Draft.md`。
     6. **复算脚本与紧凑审核数据入库**：将零仿真复算脚本、审核 JSON/CSV 与自动化对照脚本收入 [cluster/or_v11_20261201/](cluster/or_v11_20261201/)（仅 397 KB，0 原始 `.jsonl`），明确区分三层复现范围（目录级 PDF 编译、仓库级图表/对照再生、服务器级原始 `.jsonl` 审计）。

---

## 二、逐类别具体修改内容、精确依据与科学理由

### 2.1 事实口径、数据透明化与零仿真复算（表与图）

| 编号 | 具体修改内容与位置 | 修改前（`fb3ac0f / b72d1f1`） | 依据与科学理由 |
|---|---|---|---|
| **F1** | **更正 Stage-0 先导口径并新增 15 种子剔除敏感性分析**：新增 EC Table C.21（[ec_sensitivity_pilot_exclusion.tex](paper/or_v11_20261201/tables/ec_sensitivity_pilot_exclusion.tex)）、更新主文 §5.3（[S_HetMOO_Operations_Research_Manuscript.tex](paper/or_v11_20261201/S_HetMOO_Operations_Research_Manuscript.tex#L188)）与 [Revision_Report_8b40d06_to_ORv10_20261130.md](Revision_Report_8b40d06_to_ORv10_20261130.md) 勘误框 | 旧修订报告误称“两轮 70 次 / 7 题 / 全部通过门控”，且未披露前 5 种子（`4000–4004`、`6001–6005`、`7001–7005`）复用情况 | 核查 `build_stage0_pilot.py`（90 跑 / 8 题）、`build_stage0_it2.py`（70 跑 / 6 题，不含 `Sparse20`/`Spectral`）及 [PILOT_IT2_EXISTING_EVIDENCE.json](cluster/or_v11_20261201/PILOT_IT2_EXISTING_EVIDENCE.json) 证实第二轮在 `Homo-Null-20`（HV `0.9420<0.945`）、`ED-Staff-24`（reps `3.4<10`）与 `Microgrid-BESS-24` 未达预置阈值。零仿真重算 `t43690`（[SENSITIVITY_HIGHLIGHTS.json](cluster/or_v11_20261201/SENSITIVITY_HIGHLIGHTS.json)）表明剔除 5 种子后剩余 15 种子仍保留全部核心正向发现（异方差 8/9 胜 `Hom-S-MOO`、`HD-Spectral-30` 6/6 全胜、`ED-Staff-24` 4/0/2），同时诚实保留微电网不利结果（`9/15` 无严格可行解）。 |
| **F2** | **补齐工程轨迹诊断 OOS 验证成本总账**：新增 EC Table C.20（[ec_trace_validation_cost.tex](paper/or_v11_20261201/tables/ec_trace_validation_cost.tex)），修改 [ec_costs.tex](paper/or_v11_20261201/tables/ec_costs.tex) 列名为 `Opt.+Final` 与 `Final OOS (s)`，同步主文 §5.1.3 / §5.2.3 / §5.3 | 仅报告优化 + 单次终态验证的 `13,120,000` 部署调用，未单列轨迹检查点 OOS 评估开销 | 源码核查 `run_ed24_full.py:119–205` 与 `run_microgrid24_full.py` 证实每个检查点均执行 1,000 场景独立 OOS 评估，且终态快照与最终推荐评估重复执行。零仿真核账（[TRACE_COST_AUDIT.json](cluster/or_v11_20261201/TRACE_COST_AUDIT.json)）精确核算出轨迹诊断额外调用 `5,858,000` 次（含 `842,000` 次终态重复），本规范 7,000 次源运行及其轨迹诊断实际调用总计 `18,978,000` 次，必须与部署成本分账列示以防成本口径失真。 |
| **F3** | **明示轨迹非完整子样本与有限 GD/IGD 有效分母**：更新 [ec_trace.tex](paper/or_v11_20261201/tables/ec_trace.tex)（新增 $n$ 列、`Het-RZDT2 t=110` 标 `[19]`、拆分 Table C.11/C.12 各自表注）、重绘无碰撞 [fig3_iterative_trajectories.pdf](paper/or_v11_20261201/figures/fig3_iterative_trajectories.pdf) 并同步 [FIGURE_INPUT_AND_COVERAGE.json](paper/or_v11_20261201/figures/FIGURE_INPUT_AND_COVERAGE.json) | 图 3 将 $t=760$ 直接与 $t=720,800$ 实线相连且未标 $n$；`ec_trace.tex` 未列 $n$ 列与 `[19]`；初步修订版 Panel `(f)` 出现文字与图例重叠且 Panel `(d)` 渲染 `--` | $N=800, t=760$ 处因部分运行提前完成 Stage-3 并返回探索，6 题仅有 14–18 个观测（`Sparse50=14`、`Nonlin/Skewed/RZDT5/Microgrid=17`、`Sparse20=18`），`Het-RZDT2 t=110` 仅 19/20 有非空可行集。将非完整子样本改为断线空心点、按有效样本数算 SE、并调整 Panel `(f)` 坐标留白消除重叠后，图形与表格口径完全透明且无视觉遮挡。 |
| **F4** | **微调 Table 4 表注口径**：更新 [main_engineering.tex](paper/or_v11_20261201/tables/main_engineering.tex) 表注 | 简写为 `mean ± SD over plans with ...` | 明确写为 `across 20 macroreplications, each using plans with ...`，消除把跨 20 次宏观复测标准差误读为跨单次方案标准差的歧义。 |

### 2.2 理论定理、公式定义与证明严格化（C1–C6）

| 编号 | 具体修改内容与位置 | 修改前（`fb3ac0f / b72d1f1`） | 依据与科学理由 |
|---|---|---|---|
| **C1** | **准确界定 Stage-3 工作精度组合规则**：修改主文 Prop 3(iii)（[main_sec1_to_4.tex](paper/or_v11_20261201/main_sec1_to_4.tex#L290-L295)）、EC 算法 A.4（[ec_appendix_a_algorithms.tex](paper/or_v11_20261201/ec_appendix_a_algorithms.tex)）与 EC 证明（[ec_appendix_b_proofs.tex](paper/or_v11_20261201/ec_appendix_b_proofs.tex)） | 将 $v_{\mathrm{comb},i}=(v_{\mathrm{spatial},i}^{-1}+\psi_1((n_i-1)/2)^{-1})^{-1}$ 称为“conjugate posterior”且将 $\psi_1((n_i-1)/2)$ 称为“pure-error Fisher variance” | `v_spatial` 与 `v_pe` 复用同一归档，不满足独立先验+似然的严格贝叶斯共轭条件；且 $\psi_1((n_i-1)/2)$ 是高斯对数方差的抽样方差，而对数方差的 Fisher 逆信息量为 $2/\nu$。改名为“working precision-combination rule”（$v_{\mathrm{spatial},i}, v_{\mathrm{pe},i}, v_{\mathrm{comb},i}$）既保持严格单调收缩结论不变，又完全消除统计概念谬误。 |
| **C2** | **补充实际实现的 ARD 残差似然目标**：主文 §4.3（[main_sec1_to_4.tex](paper/or_v11_20261201/main_sec1_to_4.tex#L273)）与 EC 新增式 `ec:eq:ard_objective`（[ec_appendix_a_algorithms.tex](paper/or_v11_20261201/ec_appendix_a_algorithms.tex)） | 泛称优化边缘对数似然，未区分趋势残差拟合与完整趋势边缘化 UK 协方差 $C_k$ | 源码 `surrogate.py:_fit_ard_matern52_mll` 实际是在固定初始加权岭回归趋势残差 $\boldsymbol{r}_k=\bar Y_k-H_k\beta_{0,k}$ 上执行 12–16 步带对数长度尺度二次惩罚的有界 L-BFGS-B。明确写出实际目标与调度使论文公式与代码 100% 对应。 |
| **C3** | **收紧 $d_{\mathrm{eff}}$、$\mathcal{Z}_k$ 回退、顺序邻域去重与加权平方和校准措辞**：修改 [main_sec1_to_4.tex](paper/or_v11_20261201/main_sec1_to_4.tex#L103)（及 L224–231）与 [ec_appendix_a_algorithms.tex](paper/or_v11_20261201/ec_appendix_a_algorithms.tex#L32) | 将 $d_{\mathrm{eff}}$ 暗示为严格 FWER 多重检验、未写全 $\mathcal{Z}_k$ 跨通道补足与公共回退、将容差去重称作“等价类”、写 `"Exact post-pooling Total-SSE conservation"` | 真实实现中 $d_{\mathrm{eff}}$ 为维度调节的工作收缩分数；$\mathcal{Z}_k$ 按本通道优先+跨通道有界补足+公共坐标回退构建；$\varepsilon_{\mathrm{tie}}=10^{-8}$ 容差去重非严格传递等价关系；对数尺度校准受截断上下界约束宜称 `"Weighted within-design sum-of-squares calibration"`。 |
| **C4** | **补强 EC 附录 B 证明步骤并收紧 Lean 4 / 右偏分布措辞**：更新 [ec_appendix_b_proofs.tex](paper/or_v11_20261201/ec_appendix_b_proofs.tex)（新增 §B.6 统一范围说明）与主文相应语句 | DKW 下端点未显式写 $h\downarrow 0$ 极限；2D HV 切片省略垂条分解；Lean 4 写 `"without unproved assumptions"`；右偏分布结论偏绝对化 | 补全 DKW 与 2D HV 证明细节使其自洽无跳步；将 Lean 4 范围准确限定为 `"under their stated hypotheses"`（9 项 `Rat`/`Nat` 标量与整数代数核），并将右偏分布表述改为 `"For some right-skewed distributions"`。 |

### 2.3 参考文献元数据审计与归因纠正（71 篇主文 / 16 篇 EC）

| 改动类型 | 具体变动 | 依据与科学理由 |
|---|---|---|
| **恢复直接未发表前身** | 主文与 EC 均按字母序加入 `Anonymous2023Working`（主文第 5/71，EC 第 3/16），同步更新 [lit_position.tex](paper/or_v11_20261201/tables/lit_position.tex)、[main_sec1_to_4.tex](paper/or_v11_20261201/main_sec1_to_4.tex#L51) 与 [ec_appendix_c_specs.tex](paper/or_v11_20261201/ec_appendix_c_specs.tex) | Tan 未发表原稿是 VEPM（*variance estimation parametric model*）与线性信念比较器的直接来源，不可将其归于 `Negoescu2011`、`Zheng2019` 或 `Zheng2022`；同时双盲规范下需匿名引用并在 Cover Letter 中向编辑部透明披露谱系与增量。 |
| **移除无关引文** | 移除 `Lei2018`（主文保持 `71/71` 精确双射） | 原稿仅在一句不必要的 conformal prediction 防御性声明中引用 `Lei2018`；删去该防御句后同步移除，保持参考文献 100% 双射。 |
| **元数据与 DOI 全检** | 为 **59** 篇期刊/图书文献补齐经出版社/Crossref 人工比对的官方 DOI；其余 **12** 条保留核实题录或匿名未发表说明（不补写未核实 DOI）；修正 `Hunter2019` 题名拼写 `multi-objective → multiobjective` | 详见 [REFERENCE_AUDIT.md](../reviews/review_b72d1f1_20261130/REFERENCE_AUDIT.md) 与 [CITATION_SUPPORT_REVIEW.md](../reviews/review_b72d1f1_20261130/CITATION_SUPPORT_REVIEW.md)；排除 Crossref 同名错误候选（如 `Amaran2016`、`Kish1965`、`Buhlmann2011`）。 |
| **语义归因校正** | 修正 `Gelbart2014`（承认原文已处理二项成功概率约束）、拆分 `ChenZhou2017` / `LamZhang2025` / `Gu2024`、区分连续 `FanHu2018` 与凸离散 `ZhangZhengLavaei2025`、将医疗文献 `GreenKolesarWhitt2007`/`GreenSoares2006` 仅挂接排班需求背景 | 防止外审发现引用文献结论被过度推广或错误挂接。 |

### 2.4 源码注释、伴随核验脚本与投稿支持资产（C7 及全仓库一致性）

| 文件 | 具体修改 | 依据与验证 |
|---|---|---|
| [s_hetmoo/optimizer.py](s_hetmoo/optimizer.py) | 仅修改 3 行注释（L158–159 去除过时 `conjugate / DL / Fisher` 说法；L612 将 `p_feas < 0.96` 改为与第 620 行代码一致的 `< 0.90`） | Review C7；**AST 等价性验证 `ast_identical = True`**，`pytest` **23/23 passed** |
| [s_hetmoo/surrogate.py](s_hetmoo/surrogate.py) | 仅修改 6 行注释（L330–331、L353、L999–1001 去除过时 `Exact post-pooling / DL / conjugate` 注释） | Review C1/C7；**AST 等价性验证 `ast_identical = True`**，`pytest` **23/23 passed** |
| [paper/or_v11_20261201/S_HetMOO_Proofs.lean](paper/or_v11_20261201/S_HetMOO_Proofs.lean) | 第 7 定理重命名为 `working_precision_variance_contraction` 并同步说明注释 | 与主文 Prop 3(iii) 术语统一；Lean 4.36.0 **9/9 通过、0 `sorry`** |
| [paper/or_v11_20261201/verify_symbolic_proofs.py](paper/or_v11_20261201/verify_symbolic_proofs.py) & [SYMBOLIC_PROOF_AUDIT.json](paper/or_v11_20261201/SYMBOLIC_PROOF_AUDIT.json) | 同步键名 `working_precision_identity_residual` 并重跑生成新鲜回执 | 7 类符号与特殊函数核对通过；25×8×8 ARD UK `max_loo_err = 2.40e-14` |
| [paper/or_v11_20261201/generate_sfa_audit.py](paper/or_v11_20261201/generate_sfa_audit.py) & [Symbol_Formula_Acronym_Audit_ORv11_20261201.md](Symbol_Formula_Acronym_Audit_ORv11_20261201.md) | 同步第 41 组符号，修复 `MLE`/`SSE` 正则并指向 `ORv11` 输出 | 37 符号组 / 76 显示块 / **55/55 首现简称 0 失败** |
| [paper/or_v11_20261201/verify_or_v11_manuscript.py](paper/or_v11_20261201/verify_or_v11_manuscript.py) | 升级为 13 项总检器（放行并校验字母序 `Anonymous2023Working`、EC 16/16、Tables C.20–C.21、残余违禁词、零作弊 Git diff、Lean 4、SymPy、LaTeX 日志） | **`PASS`（`n_issues: 0`）** |
| [paper/generate_or_v11_closure_assets.py](paper/generate_or_v11_closure_assets.py) & [cluster/or_v11_20261201/](cluster/or_v11_20261201/) | 将零仿真复算脚本（`audit_trace_costs.py`、`redraw_figure3.py`）、审核数据与自动化对照脚本 `compare_revisions_b72d1f1_to_or_v11.py` 收入仓库 | 区分目录级 PDF 编译、仓库级图表/汇总再生、服务器级原始 `.jsonl` 复算三层复现范围 |
| [paper/or_v11_20261201/Cover_Letter_OR_Draft.md](paper/or_v11_20261201/Cover_Letter_OR_Draft.md) & [REBUILD.md](paper/or_v11_20261201/REBUILD.md) | 新增 *OR* 投稿信草稿与洁净复建说明 | 补齐双盲谱系披露与一键构建指令 |

---

## 三、核心量化对照摘要（直接摘自机器生成对照表 [comparison_b72d1f1_to_or_v11.md](cluster/or_v11_20261201/comparison_b72d1f1_to_or_v11.md)）

### 3.1 20 种子主结果 vs 剔除 5 个先导种子的 15 种子敏感性（$N=800$，零新增仿真）

| Problem | Endpoint | HV (20) | HV (15) | CVR (15,%) | $\Delta_{\mathrm{Hom}}$ (15) | $p_{\mathrm{Holm}}$ (15) | Ext. W/L/NS (15) | No feas. (15) |
|---|---|---:|---:|---:|---:|---:|---|---:|
| `ED-Staff-24` | strict OOS HV | 0.6005 | 0.5859 | 18.25 | +0.0448 | 1.0000 | 4/0/2 | 0/15 |
| `HD-Nonlin-20` | feasible HV (%) | 96.6951 | 96.5248 | 0.74 | +4.5432 | 0.0005 | 1/0/5 | 0/15 |
| `HD-Skewed-20` | feasible HV (%) | 92.8774 | 92.8179 | 0.00 | +6.8727 | 0.0342 | 0/0/6 | 0/15 |
| `HD-Sparse-20` | feasible HV (%) | 94.1593 | 94.1869 | 0.00 | +7.0882 | 0.0010 | 0/0/6 | 0/15 |
| `HD-Sparse-50` | feasible HV (%) | 93.3556 | 92.6965 | 0.00 | +6.2848 | 0.0005 | 1/0/5 | 0/15 |
| `HD-Spectral-30` | feasible HV (%) | 96.3386 | 96.2977 | 0.06 | +3.9734 | 0.0017 | 6/0/0 | 0/15 |
| `HD-Spectral-30-Permuted` | feasible HV (%) | 89.1100 | 88.8696 | 0.57 | +2.0090 | 0.0134 | 3/3/0 | 0/15 |
| `Het-RZDT1` | feasible HV (%) | 95.2643 | 95.2443 | 2.51 | +6.7534 | 0.0010 | 2/0/4 | 0/15 |
| `Het-RZDT2` | feasible HV (%) | 87.3211 | 86.6898 | 0.00 | +1.3709 | 1.0000 | 1/0/5 | 0/15 |
| `Het-RZDT5-Smooth` | feasible HV (%) | 99.6113 | 99.5667 | 0.00 | +0.9562 | 0.0226 | 0/0/6 | 0/15 |
| `Homo-Null-20` | feasible HV (%) | 92.8520 | 92.4013 | 2.41 | -0.7911 | 0.2838 | 0/5/1 | 0/15 |
| `Microgrid-BESS-24` | strict OOS HV | 0.0084 | 0.0074 | 66.41 | -0.0011 | 1.0000 | 0/0/6 | 9/15 |

### 3.2 部署成本 vs 轨迹诊断 OOS 成本对账（7,000 去重运行）

| 成本类别 | 总仿真调用数 | 说明 |
|---|---:|---|
| 优化 + 单次终态 OOS 验证（部署口径） | `13,120,000` | 与主文/EC Table C.19 一致 |
| 工程轨迹检查点额外诊断 OOS（含终态重复 `842,000`） | `5,858,000` | `ED-Staff-24` (`N=300/500/800`: `31,650 / 62,100 / 78,700` per run) + `Microgrid-BESS-24` (`25,650 / 34,550 / 60,250` per run)，见 EC Table C.20 |
| **本规范源运行及其轨迹诊断实际总调用** | **`18,978,000`** | 限 `OR-v11` 7,000 规范源运行及其轨迹诊断，与部署口径严格分离 |

---

## 四、全量自动化核验与视觉复核回执（全部 `exit 0`）

| 核验流水线 | 命令 / 工具 | 结果 |
|---|---|---|
| **单元测试回归** | `pytest -q s_hetmoo_2026/s_hetmoo/test_s_hetmoo.py` | **23/23 passed**（0 failed） |
| **AST 逻辑不变性 + 零作弊 Diff** | `python cluster/or_v11_20261201/compare_revisions_b72d1f1_to_or_v11.py` | **`PASS`**：`optimizer.py` / `surrogate.py` `ast_identical = True`；6 类受保护路径及 `results_or_v10_20261130/merged/` `0` 改动 |
| **Lean 4.36.0 形式化核验** | `lean paper/or_v11_20261201/S_HetMOO_Proofs.lean` | **9/9 theorems verified**，0 `sorry`，仅标准公理 |
| **SymPy 符号与数值核验** | `python paper/or_v11_20261201/verify_symbolic_proofs.py` | **7 类符号与特殊函数核对通过**；25×8×8 ARD UK 最大 LOO 误差 `2.40e-14`、Rank-1 `8.33e-17`；15/15 二项 KL 通过 |
| **LaTeX 3 轮交替编译** | `pdflatex -interaction=nonstopmode -halt-on-error`（Main & EC 各 3 遍） | **6/6 exit 0**；Main **35 页**（非文献含表 30 页）/ EC **35 页**；0 错误、0 未定义引用/标签、0 重复引文、0 Overfull > 3pt |
| **符号、公式与简称扫描** | `python paper/or_v11_20261201/generate_sfa_audit.py` | **37 符号组 / 76 显示块 / 55/55 首现简称 0 失败** |
| **13 项投稿总检器** | `python paper/or_v11_20261201/verify_or_v11_manuscript.py` | **`PASS`（`n_issues: 0`）**；Main 71/71、EC 16/16 双射通过 |
| **PDF 渲染目检** | 150 DPI 渲染抽查 Main p.22（Fig. 3）及 EC p.28、p.34、p.35 | Fig. 3 Panel `(f)` 零重叠、`en-dash` 正常、表注归位、$p_{\mathrm{Holm}}$ 小数位对齐 |

---

## 五、核心文件行变动与 SHA-256 指纹账本

完整逐文件行变动表（16 份核心 `.tex` / 校验脚本）与 `OR-v11` 交付物 SHA-256 指纹均已同步固化在机器生成账本 [comparison_b72d1f1_to_or_v11.md](cluster/or_v11_20261201/comparison_b72d1f1_to_or_v11.md) 与 [COMPARISON_b72d1f1_to_ORv11.json](cluster/or_v11_20261201/COMPARISON_b72d1f1_to_ORv11.json) 中，核心成品指纹如下：

| 交付文件 | Bytes | SHA-256（前 16 位） |
|---|---:|---|
| `paper/or_v11_20261201/S_HetMOO_Operations_Research_Manuscript.pdf` | 1,194,308 | `facd7b12a31a03fe` |
| `paper/or_v11_20261201/S_HetMOO_Electronic_Companion.pdf` | 674,990 | `3ab680ffaa1e8145` |
| `paper/or_v11_20261201/S_HetMOO_Proofs.lean` | 15,726 | `9133ebeaa1d32392` |
| `paper/or_v11_20261201/SYMBOLIC_PROOF_AUDIT.json` | 4,163 | `5c98fdc6b16a2e2f` |
| `paper/or_v11_20261201/verify_or_v11_manuscript.py` | 16,168 | `eef801fd6ebfd78c` |
| `paper/or_v11_20261201/figures/fig3_iterative_trajectories.pdf` | 78,482 | `8ea1e3b4c7cd59bc` |
| `paper/or_v11_20261201/figures/fig3_iterative_trajectories.png` | 516,403 | `6d0d024eb6c5a5fa` |
| `paper/or_v11_20261201/figures/FIGURE_INPUT_AND_COVERAGE.json` | 9,180 | `6b6a5f5ab65f35ec` |
| `paper/or_v11_20261201/tables/ec_trace.tex` | 14,889 | `0f812997a685e3c7` |
| `paper/or_v11_20261201/tables/ec_costs.tex` | 7,581 | `2469aeac78a51d9f` |
| `paper/or_v11_20261201/tables/ec_trace_validation_cost.tex` | 1,345 | `2c86bf5eff0a8458` |
| `paper/or_v11_20261201/tables/ec_sensitivity_pilot_exclusion.tex` | 2,088 | `0f16b4d056e26ec3` |
| `paper/or_v11_20261201/Cover_Letter_OR_Draft.md` | 4,298 | `402c1e8f8996b47f` |
| `paper/or_v11_20261201/REBUILD.md` | 3,669 | `895dbb945ad2d8c0` |
