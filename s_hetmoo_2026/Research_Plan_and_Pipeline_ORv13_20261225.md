# `30f27f0 (OR-v12) → OR-v13` 独立评审研判、研究修订方案与分阶段执行管线（2026-12-25）

> **基线提交**：`30f27f0`（`OR-v12`，分支 `codex/shetmoo-stage3-20261124`）  
> **评审对象**：[Review_30f27f0_20261201.md](../reviews/review_30f27f0_20261201/Review_30f27f0_20261201.md) / [Improvement_Plan_30f27f0_20261201.md](../reviews/review_30f27f0_20261201/Improvement_Plan_30f27f0_20261201.md) 及独立修订副本 `paper/review_revision_30f27f0_20261201/`  
> **目标产出目录**：`s_hetmoo_2026/paper/or_v13_20261225/`、`s_hetmoo_2026/cluster/or_v13_20261225/`（全部历史目录 `paper/or_v4..v12/`、求解器 `s_hetmoo/`、外部基线 `baselines/`、基准 `benchmarks/`、仿真器 `engineering_cases/` 与归并实验结果 `results_or_v10_20261130/merged/` 保持 **0 行改动、只读不动**；**新增仿真严格为 `0`**）

---

## 一、对 `review_30f27f0_20261201` 审阅意见与修订方案的逐项研判

| 类别 | 审阅意见内容 | 研判结论 | 处理方案与理由 |
|---|---|---|---|
| **1. 统计变化硬编码缺陷（3 项 → 11 项）** | `compare_revisions_9be3b7c_to_or_v12.py` 手写 3 处变化有误；GPU2 零仿真核账 `t43832` 证实全部 516 项保留比较中实际有 **11 项跨 0.05 阈值**（20 种子 5 项：3 胜 2 负；15 种子 6 项：2 胜 4 负），且原报告对 15 种子 `Het-ZDT1 vs hetGP` 归因错误 | **完全接受** | 在 `generate_or_v13_assets.py` 与 `compare_revisions_30f27f0_to_or_v13.py` 中彻底取消任何硬编码变化列表，改由原始 `sensitivity_wilcoxon_holm.csv` 全自动机器计算全部 588→516 项差分并与 GPU2 `t43832` 回执逐位比对（误差 `0`）；同步修正 `OR-v12` 修订报告勘误及 EC `ec_pairwise.tex` 4 位小数 $p$ 值显示与正文严格上界（`p <= 4.01e-5`、`p <= 0.00194`、`p < 10^{-4}`）。 |
| **2. 脚本 `PROB_DISPLAY` NameError 缺陷** | `generate_or_v12_assets.py:888` 误写未定义名称 `PROB_DISPLAY`（实为 `DISPLAY_PROB`），导致 `t=760` 覆盖分支运行报错 | **完全接受并升级验收** | 修正 `PROB_DISPLAY → DISPLAY_PROB` 并将配对表 `pair_cell()` 统一为 4 位小数，在 `generate_or_v13_assets.py` 中**端到端实际运行全量零仿真图/表/摘要重建**（不局限于局部 AST 检查），确认全部 9 表、4 重绘图与覆盖 JSON 一次性退出 `0` 通过。 |
| **3. 经典 ZDT 漏引与 P1–P3 真实函数披露** | 正文提及经典 ZDT 但未引 `Zitzler, Deb, & Thiele (2000)`，且 P3 为整数格平滑比值问题而非二进制欺骗型 ZDT5 | **完全接受并消除符号重名** | 补引 `Zitzler2000`（DOI `10.1162/106365600568202`）并在 EC §C.1 给出 P1–P3 精确域、均值、标准差、阈值与参考点；同时将审阅副本新增的归一化坐标 `u_j` 改为零冲突记号 $\check{x}_j = x_j/x_{U,j}$（避免与 Lemma 2 残差向量 $u_k(x)$、Lemma 5 阈值 $u$、Stage-2 $u_{\mu,i}$ 及 $u_{\mathrm{tail}}$ 视觉混用），并将均值/标准差展开为更清晰的逐行显示格式。 |
| **4. 尾校准逐行显示与 Table A.1 去冗余符号** | 将四项右偏激活不等式改为逐行显示；Table A.1 改写为普通英文 `Tail-rule constants`，避免引入 4 个仅出现一次且未登记的新符号；修正旧报告两处源码定位 | **完全接受** | 完整继承并同步至 `OR-v13` 与 `OR-v12` 修订报告勘误（`surrogate.py::_calibrate_tail_quantile:1276` 与 `acquisition.py:149-183`）。 |
| **5. 零新增仿真与核心结论定性** | 无代码逻辑或仿真错误，无需重跑算法或增补 `N=1000`；主文保留 5 项已发表方法适配比较器与全部正反结果 | **完全接受** | 保持 `new_simulations = 0`，AST 100% 不变，受保护路径 0 改动；不启动任何不必要的集群重跑任务。 |
| **6. 叙事锋利度、去防御化与 *OR* 深度对标** | `review_revision_30f27f0` 仅做了局部保守修补，尚未彻底清除正文与 EC 中的工程日志残句、反问式防御句（rule 1/4）、§5 冗余数字堆砌、缺失的 §5.1 引领段、Appendix A 无编号小标题与 §§3–4 部分行内拥挤公式 | **在审阅基础上进一步精进（升级至 `OR-v13`）** | 严格执行用户 13 项标准（尤其是“一条公式一行 + 充分数理/物理阐释”“每章/每节引领段”“零段内黑体小标题”“4 条去防御化铁律”“围绕核心主线、去开发日志杂枝”）以及从 `E:\从Dell移动到X1\OR-JOC文献` 增补 2 篇强相关 *IJOC* 文献（`Herzel2021` 与 `MullerDay2019`），打造真正锋利的 *Operations Research* 投稿终稿。 |

---

## 二、六阶段可验证执行管线与各阶段验收门控

| 阶段 | 具体执行内容 | 量化验收门控（停止条件） |
|---|---|---|
| **Stage 1：零仿真资产与全量 Holm 重算** | 编写并端到端运行 [generate_or_v13_assets.py](paper/generate_or_v13_assets.py)（修复 `DISPLAY_PROB`、4 位小数 $p$ 值、自动输出 516 项留存比较与 11 项状态变化 CSV/JSON）；将结果与 GPU2 `t43832` 回执自动逐位比对 | 脚本端到端 `exit 0`；9 份数据表 + 4 幅重绘图 + `FIGURE_INPUT_AND_COVERAGE.json` 全数生成；`HOLM_FAMILY_SHIFTS.csv` 与 `t43832` 11/11 精确一致（最大数值误差 `< 1e-15`） |
| **Stage 2：主文 *OR* 顶刊级精修（`OR-v13`）** | 独立目录 `paper/or_v13_20261225/`：(1) 增补 `Herzel2021`（*IJOC* 2021）与 `MullerDay2019`（*IJOC* 2019）精确锚定多目标近似与隐约束区分（Main `73/73`、EC `14/14`）；(2) 强化 §3、§4、§5.1 章节引领段；(3) 拆分 §§3–4 拥挤行内公式为逐行显示并补充机理阐释；(4) 按 4 条去防御铁律全面重构 §5 叙事（删去工程集群日志与反问防御句，结论→原因→具体条件，保留 100% 真实正反数值与诚实 5 种子敏感性） | 0 段内黑体小标题；0 工程日志/未发表残留词；主文非参考文献页数严格 **$\le 30$ 页** |
| **Stage 3：EC 规范化与公式/符号彻底对齐** | (1) Appendix A 四个无编号小节改为正式编号 `A.1–A.4` 并加引领句，拆分 Algorithm A.2 拥挤残差融合公式；(2) §C.1 将 P1–P3 归一化坐标改为零冲突 $\check{x}_j$ 并分通道逐行展示公式与物理涵义；(3) 清理 §C.2 开发日志与防御套话，完整保留全部数值、成本账本（`6,280` 运行、`17,305,000` 总调用）及 15 种子敏感性（含 `Het-ZDT1 vs Unrep p=0.0410`） | EC 页数 **$\le$ 主文页数**；`SCOPED_SYMBOL_REGISTER.md`（390 族）与 `generate_sfa_audit.py`（54/54 简称）0 冲突、0 首展失败 |
| **Stage 4：全链路自动化编译与 14 项总检** | 主文与 EC 3 轮交替 `pdflatex` 编译；运行 `generate_sfa_audit.py`、`verify_symbolic_proofs.py`、`lean S_HetMOO_Proofs.lean` 与升级版 14 项总检器 `verify_or_v13_manuscript.py` | 6/6 编译 `exit 0`；0 错误、0 未定义交叉引用/引文、0 Overfull > 3pt；Lean 9/9、SymPy 通过、总检器 `PASS`（`n_issues = 0`） |
| **Stage 5：150 DPI 渲染逐页与全 6 图视觉复核** | 渲染主文关键页（Abstract/Intro、§3–§4 新公式页、§5、References、Tables 1–4）与 EC 关键页（A.1–A.4、Table A.1、P1–P3 公式、Table C.10 4 位小数 $p$ 值、Tables C.19–C.21、EC References）及全 6 图 | 视觉目检确认 0 图例碰撞、0 越界裁切、0 公式拥挤、0 未发表/日志痕迹 |
| **Stage 6：全自动对照账本、报告勘误与本地提交** | 修正 `OR-v12` 报告 3 处勘误；编写并运行零硬编码对照脚本 `compare_revisions_30f27f0_to_or_v13.py`；撰成 `Revision_Report_30f27f0_to_ORv13_20261225.md` 并切 `README.md` 顶栏至 `OR-v13`；清理临时编译文件并执行本地 Git commit | `compare_revisions_30f27f0_to_or_v13.py` `PASS`（`new_simulations_run = 0`, `protected_diff = 0`, `unpublished_leakage_hits = 0`, `holm_shifts = 11`）；本地提交洁净、未推送远端 |
