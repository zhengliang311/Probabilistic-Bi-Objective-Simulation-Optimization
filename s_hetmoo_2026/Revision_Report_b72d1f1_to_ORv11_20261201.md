# `b72d1f1 (OR-v10) → OR-v11` 投稿前零仿真终审收口、逐文件修改台账与可追溯核验报告（2026-12-01）

> **基线提交**：`b72d1f1`（`OR-v10`，分支 `codex/shetmoo-stage3-20261124`）  
> **审稿依据**：[Review_b72d1f1_20261130.md](../reviews/review_b72d1f1_20261130/Review_b72d1f1_20261130.md)（71 页独立评审）、[Improvement_Plan_b72d1f1_20261130.md](../reviews/review_b72d1f1_20261130/Improvement_Plan_b72d1f1_20261130.md)（五阶段有界方案）、[COMPLETION_RECORD.md](../reviews/review_b72d1f1_20261130/COMPLETION_RECORD.md) 与服务器零仿真核查回执 [TASK_RECEIPTS.md](../reviews/review_b72d1f1_20261130/server_audit/TASK_RECEIPTS.md)  
> **最终投稿目录**：[paper/or_v11_20261201/](paper/or_v11_20261201/)（保留 `paper/or_v10_20261130/` 及全部历史目录 `or_v4..v10` 只读不动）  
> **零新增仿真与零作弊承诺**：本轮**新增仿真与优化调用严格为 `0`**；全部 6 类受保护路径（`baselines/`、`benchmarks/`、`ed_staffing_24.py`、`microgrid_bess_24.py`、`skeleton.py`、`acquisition.py`）相对 `8b40d06` 严格 `0` 行改动；核心算法 `optimizer.py` 与 `surrogate.py` **仅修正 6 行过时注释，0 行逻辑变更**；所有原有 20 种子结果与不利结果（含 `Microgrid-BESS-24`、`HD-Spectral-30-Permuted`、`Homo-Null-20` 与 `Unrep-HetMOO` 覆盖权衡）100% 原样保留。

---

## 一、本轮修订两段演进总览

1. **阶段 A（外部独立评审与初步修订，`b72d1f1 → review_revision_b72d1f1_20261130`）**：
   - 基于 7,000 个去重源运行完成零仿真服务器核查（`t43690` / `t43692`），核实 Stage-0 实际实验口径、补齐剔除先导 5 种子的 15 种子敏感性分析（EC Table C.21）、补齐工程轨迹诊断 OOS 调用成本（`5,858,000` 次，总研究调用 `18,978,000` 次，EC Table C.20）以及 $t=760$ 非齐次样本量（$n=14\text{–}18$）与 `Het-RZDT2` $t=110$ 有限 GD/IGD（$n=19$）口径。
   - 修正 C1–C6 理论与实现表述（工作精度组合规则 $v_{\mathrm{comb},i}$ 替代严格共轭后验与误称的 Fisher 方差；补充实际 ARD 残差似然目标 EC Eq. `ec:eq:ard_objective`；收紧 $d_{\mathrm{eff}}$、$\mathcal{Z}_k$ 回退规则、Lean 4 范围与右偏分布措辞；补强 EC 附录 B 中 DKW 下端点 $h\downarrow 0$ 与二维 HV 切片证明）。
   - 核对 71 篇参考文献元数据并补齐 59 条已核实 DOI，修正 `Hunter2019` 拼写与多处归因偏差，删除无关 conformal 防御句及 `Lei2018`，按字母序恢复双盲匿名直接前身 `Anonymous2023Working`（统一 VEPM 为 *variance estimation parametric model*）。
2. **阶段 B（独立复核查漏与投稿级洁净收口，`review_revision → OR-v11`）**：
   - **修复 Figure 3 视觉碰撞与连字符**：重写 [generate_or_v11_closure_assets.py](paper/generate_or_v11_closure_assets.py)，将 Panel `(f)` 中与图例框和 $t=720$ 竖线重叠的 `n = 17` 移至下缘纯白空白区并扩展上下留白，将 Panel `(d)` 中的 `n=14--20` 修正为标准 en-dash `$n=14\text{–}20$`，同步更新 [FIGURE_INPUT_AND_COVERAGE.json](paper/or_v11_20261201/figures/FIGURE_INPUT_AND_COVERAGE.json)。
   - **清除正文与表格 4 处残余瑕疵**：将 [main_sec1_to_4.tex](paper/or_v11_20261201/main_sec1_to_4.tex#L225) 与 [ec_appendix_a_algorithms.tex](paper/or_v11_20261201/ec_appendix_a_algorithms.tex#L32) 中残留的 `"Exact post-pooling Total-SSE conservation"` 统一替换为 `"Weighted within-design sum-of-squares calibration"`；删去 [main_sec1_to_4.tex](paper/or_v11_20261201/main_sec1_to_4.tex#L56) 开头的模板套话 `"Following the two-level modeling organization of Ankenman et al. (2010),"`；将 [ec_trace.tex](paper/or_v11_20261201/tables/ec_trace.tex) 中解释 `GD/IGD` 与 `[19]` 的表注移回所属的 Table C.11 下方，为 Table C.12 保留独立运营表注；将 EC Table C.21（[ec_sensitivity_pilot_exclusion.tex](paper/or_v11_20261201/tables/ec_sensitivity_pilot_exclusion.tex)）的 $p_{\mathrm{Holm}}$ 列统一为 4 位小数垂直对齐。
   - **全量同步伴随验证脚本、源码注释与历史勘误**：同步 `S_HetMOO_Proofs.lean`（重命名第 7 定理为 `working_precision_variance_contraction`）、`verify_symbolic_proofs.py`、`SYMBOLIC_PROOF_AUDIT.json`、`generate_sfa_audit.py`（修复 `MLE`/`SSE` 正则并生成 `Symbol_Formula_Acronym_Audit_ORv11_20261201.md`）、新建 `verify_or_v11_manuscript.py`（13 项全检）、清理全部编译日志杂项、修正 `optimizer.py` / `surrogate.py` 6 行过时注释（C7）、修正评审交付说明两处 `figure3_corrected/` 死链、在 `Revision_Report_8b40d06_to_ORv10_20261130.md` 顶部与第三节补充 Stage-0 事实勘误，并拟定投稿信草稿 [Cover_Letter_OR_Draft.md](paper/or_v11_20261201/Cover_Letter_OR_Draft.md)。

---

## 二、逐文件修改对照台账（`b72d1f1 (or_v10_20261130)` → `OR-v11 (or_v11_20261201)`）

### 2.1 主文与电子补充材料 `.tex` / 表格 / 图形

| 文件（`paper/or_v11_20261201/` 下） | 相对 `or_v10` 行变动 | 修改前（`b72d1f1`） | 修改后（`OR-v11`） | 依据 |
|---|---:|---|---|---|
| `S_HetMOO_Operations_Research_Manuscript.tex` | `+54 / -56` | 含部分过强收敛/成本/先导措辞；§5.3 含过度归纳；结语列内部口径 | 收敛 Abstract、§5.1.3 轨迹样本说明、§5.2.3 部署与诊断验证成本区分、§5.3 `Operational Implications and Scope`（含 15 种子敏感性及 `Microgrid-BESS-24` 诚实边界）与 3 段式结论 | Review §3, §5, §8–§11 |
| `main_sec1_to_4.tex` | `+104 / -107` | 引言/综述存在若干引文挂接偏差与缺少 `Anonymous2023Working`；§3 开头有模板套话；§4.2 写 `Exact post-pooling Total-SSE conservation`；§4.3 Prop 3(iii) 写 `conjugate posterior` / `pure-error Fisher variance` | 校正全部文献归因并恢复 `Anonymous2023Working`；删 §3 首句模板套话；§4.2 改为 `Weighted within-design sum-of-squares calibration`；§4.3 明确 ARD 残差似然拟合与工作精度组合规则 $v_{\mathrm{comb},i}$；收紧 $d_{\mathrm{eff}}$、$\mathcal{Z}_k$、右偏分布与 Lean 4 范围 | Review §4–§7, C1–C6；独立复核项 3 |
| `S_HetMOO_Electronic_Companion.tex` | `+2 / -1` | `\externaldocument` 引入重复引用告警风险 | 采用 `\externaldocument[][nocite]{...}` 消除重定义引文，0 告警 | Review 阶段 5 |
| `ec_appendix_a_algorithms.tex` | `+94 / -60` | 缺少 ARD 残差目标公式；Alg A.2 标题写 `Post-Pooling Total-SSE Conservation`；Alg A.3/A.4 存在共轭/去重术语偏差 | 新增 EC Eq. `ec:eq:ard_objective`（残差似然与 12–16 步 L-BFGS-B 调度）；Alg A.2 标题改为 `Weighted Within-Design Sum-of-Squares Calibration`；明确顺序邻域去重与工作精度组合公式 `ec:eq:hybrid_var_eta` | Review C1–C4, §7.3；独立复核项 3 |
| `ec_appendix_b_proofs.tex` | `+77 / -24` | DKW 下端点与 2D HV 切片省略部分步骤；Prop 3(iii) 称共轭更新；Lean 4 写 `without unproved assumptions` | 补全 DKW 下端点 $h\downarrow 0$ 极限与 2D 垂直条带 HV 切片证明；Prop 3(iii) 改写为工作精度组合收缩；Lean 4 改为 `under their stated hypotheses`；补齐 §B.6 统一条件边界 | Review C1, C5, C6 |
| `ec_appendix_c_specs.tex` | `+9 / -7` | `POSLS-KG (VEPM)` 归属不准确 | 显式标注直接未发表前身 `Anonymous2023Working` 与 5 个已发表比较器适配边界 | Review §6 & 引用支持附录 |
| `ec_appendix_c_tables.tex` | `+38 / -18` | 缺少轨迹验证 OOS 总账与 15 种子敏感性说明；轨迹口径未提 $t=760$ 子样本 | 引入 Table C.20（`13,120,000 + 5,858,000 = 18,978,000`）与 Table C.21（15 种子敏感性）；补齐 $t=760$ 子样本和 `Het-RZDT2` 有限 GD/IGD 说明 | Review §9–§10 |
| `bibliography_or_v10.tex` & `bibliography_ec_or_v10.tex` | `+62/-62` & `+13/-10` | 主文 71 条（含 `Lei2018`，无 `Anonymous2023Working`，无 DOI，`Hunter2019` 拼作 `multi-objective`）；EC 15 条 | 移除 `Lei2018`（随无关 conformal 防御句删除），按字母序加入 `Anonymous2023Working`（主文第 5/71、EC 第 3/16）；为 59 条补齐已核实 DOI；修正 `Hunter2019` 为原文 `multiobjective`；主文 `71/71`、EC `16/16` 100% 双射 | Review 阶段 4 & `REFERENCE_AUDIT.md` |
| `figures/fig3_iterative_trajectories.{pdf,png}` & `FIGURE_INPUT_AND_COVERAGE.json` | 重绘 & 同步 | 直接连接非齐次 $t=760$ 点，未标有效 $n$；初步修订版 Panel `(f)` `n=17` 撞图例框且 Panel `(d)` 出现 `--` | 非完整子样本断线并以空心标记；GD/IGD 严格按有效非空返回数算 SE；Panel `(d)` 修正为 en-dash `$n=14\text{–}20$`；Panel `(f)` 扩展留白并将 `$t=760$: $n=17$ (hollow)` 置入无碰撞空白区；同步覆盖 JSON | Review `t43692`；独立复核项 1 |
| `tables/ec_trace.tex` | `+189 / -184` | 无 $n$ 列，未标 `P2 t=110` `[19]`；初步修订版将 GD/IGD 表注错放于 Table C.12 下 | 为 Table C.11/C.12 新增 $n$ 列并标 `2.7653^{[19]}` / `2.1093^{[19]}`；将 GD/IGD 与 `[19]` 表注准确拆回 Table C.11 下方，Table C.12 保留独立 OOS 表注 | Review `t43692`；独立复核项 2 |
| `tables/ec_costs.tex` | `+3 / -3` | 列名 `Total Calls` / `OOS (s)` 易与轨迹总调用混淆 | 改为 `Opt.+Final` 与 `Final OOS (s)`，与 Table C.20 严格分工 | Review §10 |
| `tables/ec_trace_validation_cost.tex` | 新增（Table C.20） | 无 | 逐预算列示 `Terminal OOS/run`、`Trace OOS/run`、`Duplicate final/run` 与 `Total research/run`（总计 `18,978,000`） | Review `t43690` / `t43692` |
| `tables/ec_sensitivity_pilot_exclusion.tex` | 新增（Table C.21） | 无 | 报告 $N=800$ 剔除先导 5 种子后 15 种子 HV、CVR、$\Delta_{\mathrm{Hom}}$、统一 4 位小数 $p_{\mathrm{Holm}}$、外部 W/L/NS 与无可行解计数 | Review `t43690` / `t43692`；独立复核项 2 |
| `tables/lit_position.tex` & `tables/main_engineering.tex` | `+3/-3` & `+1/-1` | `lit_position` 将 VEPM 挂 `Zheng2019/2022`；`main_engineering` 均值±SD 口径略简 | `lit_position` 改挂 `Negoescu2011,Anonymous2023Working` 并标直接未发表前身；`main_engineering` 明示 `across 20 macroreplications, each using plans with...` | Review §6 & §10 |

### 2.2 伴随核验资产、代码注释与仓库文档

| 文件 | 修改内容 | 依据 |
|---|---|---|
| `s_hetmoo/optimizer.py`（L158–159, L612） | 仅改 3 行注释：将 `conjugate precision / DL / Fisher` 改为工作精度组合描述，将过时注释 `p_feas < 0.96` 改为与第 620 行代码一致的 `p_feas < 0.90`（**0 行代码逻辑变更**） | Review C7 |
| `s_hetmoo/surrogate.py`（L330–331, L353, L999–1001） | 仅改 5 行注释：去除过时的 `Exact post-pooling / DerSimonian-Laird / conjugate precision` 注释措辞（**0 行代码逻辑变更**） | Review C1, C7 |
| `paper/or_v11_20261201/S_HetMOO_Proofs.lean` | 定理 7 重命名为 `working_precision_variance_contraction` 并同步头注释，保持 `9/9` 定理零 `sorry` 通过 Lean 4.36.0 | 独立复核项 5 |
| `paper/or_v11_20261201/verify_symbolic_proofs.py` & `SYMBOLIC_PROOF_AUDIT.json` | 键名同步为 `working_precision_identity_residual`，重跑生成新鲜回执（全部残差 `0`） | 独立复核项 5 |
| `paper/or_v11_20261201/generate_sfa_audit.py` & `Symbol_Formula_Acronym_Audit_ORv11_20261201.md` | 同步第 41 组符号为 $v_{\mathrm{spatial},i}, v_{\mathrm{pe},i}, v_{\mathrm{comb},i}$，修复 `MLE`/`SSE` 正则，扫描 **37 符号组 / 76 显示块 / 55/55 简称 0 失败** | 独立复核项 5 |
| `paper/or_v11_20261201/verify_or_v11_manuscript.py` | 升级为 13 项全检器（纳入 `Anonymous2023Working` 字母序双射、EC 16/16、Tables C.20–C.21、残余违禁词、Lean 4/SymPy/零作弊 Git diff/LaTeX 日志） | 独立复核项 5 |
| `paper/generate_or_v11_closure_assets.py` | 新增零仿真收口制图脚本（复现无碰撞 Fig. 3 并更新 `FIGURE_INPUT_AND_COVERAGE.json`） | 独立复核项 1 & 5 |
| `paper/or_v11_20261201/Cover_Letter_OR_Draft.md` & `REBUILD.md` | 新增 *Operations Research* 投稿信草稿（双盲下透明披露 `Anonymous2023Working`）与洁净复建说明 | 独立复核项 4 & 5 |
| `Revision_Report_8b40d06_to_ORv10_20261130.md` & `README.md` | 在旧报告顶部与第三节补齐 Stage-0 与轨迹成本事实勘误；更新 `README.md` 顶层入口指向 `paper/or_v11_20261201/` | 独立复核项 4 & 6 |
| `../reviews/review_b72d1f1_20261130/{DELIVERY_README.md,COMPLETION_RECORD.md}` | 修正不存在路径 `figure3_corrected/` → `server_audit/figure3_and_tables/` | 独立复核项 4 |

---

## 三、全量自动化核验与视觉检查回执（全部退出码 `0`）

| 核验项 | 执行命令 / 工具 | 结果 |
|---|---|---|
| **单元测试回归** | `pytest -q s_hetmoo_2026/s_hetmoo/test_s_hetmoo.py` | **23/23 passed**（0 failed；仅修改注释，零逻辑改动） |
| **Lean 4 形式化核验** | `lean paper/or_v11_20261201/S_HetMOO_Proofs.lean` | **9/9 theorems verified**, 0 `sorry`, 仅标准公理 `[propext, Classical.choice, Quot.sound]` |
| **SymPy 符号与数值核验** | `python paper/or_v11_20261201/verify_symbolic_proofs.py` | **7/7 符号残差 `0`**；25×8×8 ARD UK 最大 LOO 误差 `2.40e-14`、Rank-1 `8.33e-17`；15/15 二项 KL 通过 |
| **LaTeX 交叉编译（3 轮交替）** | `pdflatex -interaction=nonstopmode -halt-on-error`（Main & EC 各 3 遍） | **6/6 exit 0**；Main **35 页**（正文含表 30 页 + 参考文献 5 页）、EC **35 页**；0 错误、0 未定义引用/标签、0 重复引文、0 Overfull > 3pt |
| **符号、公式与简称扫描** | `python paper/or_v11_20261201/generate_sfa_audit.py` | **37 符号组 / 76 显示块 / 55/55 首现简称 0 失败** |
| **13 项投稿总检器** | `python paper/or_v11_20261201/verify_or_v11_manuscript.py` | **`PASS`（`n_issues: 0`）**；零作弊 Git diff（相对 `8b40d06`）通过；Main 71/71、EC 16/16 双射通过 |
| **PDF 渲染视觉复核** | PyMuPDF 150 DPI 渲染目检（Main p.22 Fig. 3；EC p.28 Tables C.11–C.12；EC p.34 Table C.21；EC p.35） | Panel `(f)` 零重叠、Panel `(d)` en-dash 正常、表注归位清晰、$p_{\mathrm{Holm}}$ 小数位垂直对齐 |

---

## 四、核心交付物 SHA-256 指纹账本（`paper/or_v11_20261201/`）

| 交付文件 | 大小（Bytes） | SHA-256（前 16 位） |
|---|---:|---|
| `S_HetMOO_Operations_Research_Manuscript.pdf` | 1,194,308 | `facd7b12a31a03fe` |
| `S_HetMOO_Electronic_Companion.pdf` | 674,990 | `3ab680ffaa1e8145` |
| `S_HetMOO_Operations_Research_Manuscript.tex` | 35,097 | `f45d3e618c40731f` |
| `main_sec1_to_4.tex` | 55,126 | `a2d60f2c9898a139` |
| `ec_appendix_a_algorithms.tex` | 32,838 | `97fab7abe2d34d53` |
| `ec_appendix_b_proofs.tex` | 22,878 | `13ea1a2e6994bf23` |
| `ec_appendix_c_specs.tex` | 11,066 | `3d4b52e62ef95641` |
| `ec_appendix_c_tables.tex` | 8,780 | `40c1aa289b156a5c` |
| `bibliography_or_v10.tex` | 22,171 | `e6dfa5af24a86ee3` |
| `bibliography_ec_or_v10.tex` | 5,038 | `691bf727a632c257` |
| `S_HetMOO_Proofs.lean` | 15,726 | `9133ebeaa1d32392` |
| `SYMBOLIC_PROOF_AUDIT.json` | 4,163 | `5c98fdc6b16a2e2f` |
| `figures/fig3_iterative_trajectories.pdf` | 78,482 | `8ea1e3b4c7cd59bc` |
| `figures/fig3_iterative_trajectories.png` | 516,403 | `6d0d024eb6c5a5fa` |
| `figures/FIGURE_INPUT_AND_COVERAGE.json` | 9,180 | `6b6a5f5ab65f35ec` |
| `tables/ec_trace.tex` | 14,889 | `0f812997a685e3c7` |
| `tables/ec_costs.tex` | 7,581 | `2469aeac78a51d9f` |
| `tables/ec_trace_validation_cost.tex` | 1,345 | `2c86bf5eff0a8458` |
| `tables/ec_sensitivity_pilot_exclusion.tex` | 2,088 | `0f16b4d056e26ec3` |
| `tables/lit_position.tex` | 2,623 | `9586b11415961725` |
| `tables/main_engineering.tex` | 2,669 | `2e45a009c0f397f6` |
