# `cc2dd95 → OR-v8` 投稿前准确性收口、OR 近邻对标重写与逐项可追溯修订报告（2026-11-28）

> **基线提交**：`cc2dd95`（分支 `codex/shetmoo-stage3-20261124`）  
> **独立审阅依据**：[Review_cc2dd95_20261127.md](../reviews/review_cc2dd95_20261127/Review_cc2dd95_20261127.md)、[Improvement_Plan_cc2dd95_20261127.md](../reviews/review_cc2dd95_20261127/Improvement_Plan_cc2dd95_20261127.md)、[OR_Aligned_Writing_Draft_cc2dd95_20261127.md](../reviews/review_cc2dd95_20261127/OR_Aligned_Writing_Draft_cc2dd95_20261127.md)  
> **预冻结方案**：[Research_Plan_and_Pipeline_ORv8_20261128.md](Research_Plan_and_Pipeline_ORv8_20261128.md)  
> **核心原则**：**零新增优化仿真（0 new optimization simulations）**，100% 保留 `cc2dd95`（`OR-v7`）经 `C1/C2` 修复并验证无误的 `7,160` 条规范实验矩阵；所有历史目录（`results_or_v4..v7/`、`paper/or_v4..v7/`、`cluster/or_v4..v7/`）保持只读不动；本轮仅在 `gpu2` 通过 `scheduleurm`（任务 `t42746`）执行一次零新增仿真的取证摘要字段修复与矢量图重绘，本机未拉取任何原始 `.jsonl` 轨迹文件。

---

## 一、本轮改动总览（全部隔离于新建 `OR-v8` 目录，既有算法与历史目录零破坏）

### 1.1 修改的既有文件（仅 1 个入口文档，核心算法/基线/测试集代码零改动）
| 文件路径 | 改动内容 | 修改依据 |
|---|---|---|
| [README.md](README.md) | 置顶 `OR-v8` 投稿候选稿规范入口与全部可追溯资产链接，完整保留 `OR-v4..v7` 历史入口 | 项目可追溯治理 |

### 1.2 隔离新建的 `OR-v8` 交付物清单
- **预冻结方案与审计报告**：
  - [Research_Plan_and_Pipeline_ORv8_20261128.md](Research_Plan_and_Pipeline_ORv8_20261128.md)
  - [Revision_Report_cc2dd95_to_ORv8_20261128.md](Revision_Report_cc2dd95_to_ORv8_20261128.md)（本报告）
  - [Symbol_Formula_Acronym_Audit_ORv8_20261128.md](Symbol_Formula_Acronym_Audit_ORv8_20261128.md)（明确标注人工注册清单 + 自动化公式块抽取 + 真实阅读顺序简称首次展写扫描：`55` 组人工符号清单、`28` 条公式块、`49/49` 简称 `0` 漏展）
- **零新增仿真取证修正与矢量图重绘管线（`cluster/or_v8_20261128/` & `paper/generate_or_v8_figures.py`）**：
  - [recompute_forensic_and_figures_or_v8.py](cluster/or_v8_20261128/recompute_forensic_and_figures_or_v8.py)（严格读取原始字段 `hv_feas`，断言全量 5,400 条合成运行满足 `|hv_feas / true_hv - hv_ratio| <= 5e-6`，零新增仿真）
  - [collect_audit_or_v8_gpu2_task_v2.jsonl](cluster/or_v8_20261128/collect_audit_or_v8_gpu2_task_v2.jsonl)（`scheduleurm` 派发至 `gpu2`，任务 `t42746` 正常退出 0）
  - [generate_or_v8_figures.py](paper/generate_or_v8_figures.py)（将 Fig. 4(a) 与 Fig. 5(a) 坐标轴目标符号从 `$f_1(x), f_2(x)$` 统一为与全文完全一致的 `$\mu_1(x), \mu_2(x)$`）
- **修正后的轻量汇总（`results_or_v8_20261128/merged/`，0 原始 `.jsonl`）**：
  - [SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json](results_or_v8_20261128/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json)（`achieved_hv == hv_feas == 1.236572 == true_hv`，`ratio_reconstruction_abs_err = 0.0`；`max_ratio_consistency_abs_err = 1.16e-6`；`new_simulations_run = 0`；5,400 条合成运行中 `0` 条超过 `1.0`；`BoTorch` `0/349,540` 异常回退；`or_v7_vs_or_v6_stage3_joint_c1_c2_diff` 明确标注 `C1+C2` 联合修复差异）
  - 完整复制且保留权限正常的 `OR-v7` 轻量 CSV/JSON（`MERGE_SUMMARY.json`、`figure_coverage_audit.json`、`prose_statistics.json`、全部 `summary.csv` 与 `wilcoxon_holm.json`）
- **完全对标 *Operations Research* 投稿指南与近邻顶刊的新版成稿与伴随脚本（`paper/or_v8_20261128/`）**：
  - 主文 PDF：[S_HetMOO_Operations_Research_Manuscript.pdf](paper/or_v8_20261128/S_HetMOO_Operations_Research_Manuscript.pdf)（总计 **30 页**，不含参考文献与文末表格的正文 **25 页 $\le 30$ 页**；Abstract **177 词**纯文本零公式；引言 **0 公式**；Subject Classifications 严格 **3 项**；**Tables 1–4 规范置于 References 之后**；Figs 1–5 贴近正文讨论）
  - 电子补充材料 PDF：[S_HetMOO_Electronic_Companion.pdf](paper/or_v8_20261128/S_HetMOO_Electronic_Companion.pdf)（**30 页 $\le$ 主文总页数 30 页**）
  - 全部 LaTeX 源（`S_HetMOO_Operations_Research_Manuscript.tex`、`main_sec1_to_4.tex`、`S_HetMOO_Electronic_Companion.tex`、`ec_appendix_a_algorithms.tex`、`ec_appendix_b_proofs.tex`、`ec_appendix_c_specs.tex`、`ec_appendix_c_tables.tex`、`bibliography_or_v8.tex`、11 份 `tables/*.tex`、5 张矢量 `figures/*.pdf`）
  - 诚实定界的形式化与符号伴随脚本：[S_HetMOO_Proofs.lean](paper/or_v8_20261128/S_HetMOO_Proofs.lean)（Lean 4.36.0 `exit 0`，0 `sorry`，纯核心公理，严格声明为 `Rat` 上 6 项选定标量代数核心）、[verify_symbolic_proofs.py](paper/or_v8_20261128/verify_symbolic_proofs.py) & [SYMBOLIC_PROOF_AUDIT.json](paper/or_v8_20261128/SYMBOLIC_PROOF_AUDIT.json)（清晰分离符号标量恒等式 / 25 次 $8\times 8$ 随机正定矩阵数值验证 / $r\in\{2..10\}$ 有限数表 / 15 例真实 $k^\star(n)$ 二项 KL Chernoff 验证）
  - 升级版审稿核查器：[verify_or_v8_manuscript.py](paper/or_v8_20261128/verify_or_v8_manuscript.py)（含 11 项正反 `--self-test`、实内容检查 `achieved_hv == hv_feas`、1–3 Subject Classifications 检查、Tables 位于 References 之后检查、`0` 编码问题通过）与 [generate_sfa_audit.py](paper/or_v8_20261128/generate_sfa_audit.py)（真实阅读顺序简称首次展写扫描 `0` 失败）

---

## 二、逐阶段（Stage A–E）对标 `Review_cc2dd95` 与 `Improvement_Plan_cc2dd95` 的 1-对-1 修订表

| 阶段/编号 | 审阅指出的具体问题 | 本轮实际修正动作 | 科学依据与验证结果 |
|---|---|---|---|
| **Stage A1.1** | `ec_appendix_b_proofs.tex` Prop. B.4 允许 $w\in[0,1]$，但将等号条件误写为仅在两误差方差相等且相关系数为 1 时成立，遗漏项目可达端点 $w\in\{0,1\}$（Algorithm A.4 对 $n_i<3$ 设 $w=0$）与零方差情形 | 精确改为：端点 $w\in\{0,1\}$ 自动取等号；$w\in(0,1)$ 时当且仅当 $v_{\mu,3,i}=v_{\mathrm{emp},i}=\mathrm{Cov}(\Delta_{\mu,i},\Delta_{\mathrm{emp},i})$（两方差为正时等价于等方差且相关系数 1，同时覆盖零方差情形） | [ec_appendix_b_proofs.tex](paper/or_v8_20261128/ec_appendix_b_proofs.tex) Prop. B.4 & 证明；视觉核查 EC 第 8 页清晰无误 |
| **Stage A1.2** | `S_HetMOO_Proofs.lean` 说明中出现 `"arbitrary ordered field"` 与 `"strictly inside the convex hull"`，超出实际 `Rat` 特化与闭区间端点范围；EC B 开头称 `"Key algebraic identities"` 偏宽 | 全部收窄为：6 项选定标量代数核心在 `Rat`（$\mathbb{Q}$）上的形式化校验，`"strictly inside"` 改为 `"within"`；EC B 开头与 §B.5 明确为 `"Selected scalar algebraic components"`，概率/矩阵/积分/渐近论证归于纸面证明；主文 §4.4 仅用 `OR_Aligned_Writing_Draft` 推荐的克制一句带过 | Lean 4.36.0 `exit 0`（0 `sorry`，仅 `[propext, Classical.choice, Quot.sound]`）；EC 第 11 页视觉核查通过 |
| **Stage A1.3** | `verify_symbolic_proofs.py` 标题宣称验证全部代数/矩阵/累积量/概率恒等式；$r=2..10$ 数表被标为全域单调证明；二项 KL veto 实际仅检 $(1-p)^n\le e^{-np}$ 未检实际 $k^\star(n)$ 与 KL 下尾界 | 将输出结构拆分为 4 个边界明确的板块：`symbolic_scalar_identities`（3 项符号残差 `"0"`）、`random_spd_matrix_checks`（25 次 $8\times 8$ 随机 SPD 矩阵，`max_loo=9.38e-13`, `max_rank1=5.55e-17`）、`finite_r0_cumulant_table`（明示全域单调性与极限 $\to 2$ 依赖 EC B.1 积分证明）、`finite_binomial_veto_checks`（补做 **15 组真实 $k^\star(n)$ 二项 KL Chernoff 界** + 零超限指数界校验） | [SYMBOLIC_PROOF_AUDIT.json](paper/or_v8_20261128/SYMBOLIC_PROOF_AUDIT.json)，`python verify_symbolic_proofs.py` 退出码 `0` |
| **Stage A2** | `SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json` 的 `global_max` 因 `merge_or_v7.py:L169` 误读不存在字段 `hv` 而输出 `achieved_hv: 0.0`（与 `true_hv=1.236572, hv_ratio=1.0` 矛盾）；且 Fig. 4(a)/5(a) 坐标轴沿用旧符号 `$f_1(x), f_2(x)$` | 通过 `scheduleurm` 在 `gpu2` 提交零新增仿真短任务 `t42746`（读取 `OR-v7` 已归并原始 `.jsonl` 的严格字段 `hv_feas`，无 0 缺省，并在全量 5,400 条记录上验证 `|hv_feas / true_hv - hv_ratio| <= 5e-6`），同步重绘全部 5 张矢量图将 Fig. 4(a)/5(a) 轴标统一为 `$\mu_1(x), \mu_2(x)$`；`verify_or_v8_manuscript.py` 升级为逐字段校验 `achieved_hv == hv_feas > 0` | `t42746` 退出 0；修正后 `achieved_hv = hv_feas = 1.236572 = true_hv`（重构误差 `0.0`，全量最大六位舍入误差 `1.16e-6`，`0/5,400` 超 1）；Fig. 4/5 视觉确认轴标为 `$\mu_1(x), \mu_2(x)$` |
| **Stage A3** | 核查外部基线算法与测试问题源码保真度，确认无偷懒简化、无错误参数设置、无为成绩篡改 | 只读核查 `baselines/sota_baselines.py`（2,500+ 行，全部 6 个外部比较器）、`benchmarks/synthetic_suite.py`（10 题，维度 $5\to 50$，解空间最大 $11^{50}$）、`ed_staffing_24.py` 与 `microgrid_bess_24.py`（24 维，$11^{24}$），确认所有实现与 EC Table C.1–C.2 逐项一致且全套 52 项 pytest 已通过 | 详见下文第三节源码审计记录 |
| **Stage B1** | 将 `SAASBO` `N=26` 终端一致过度解释为所有生产轨迹与随机流完全等价；将旧任务 `started_at=null` + 空 PID + `launch_ack_uncertain=true` 过度解释为“已证明远端零执行且先洁净取消再恢复” | 在本修订报告与执行档案中严格收窄表述：(1) `SAASBO` 热修前后终端逐位一致仅在已验证案例（`Het-RZDT1, seed 4000, N=26`）成立，源码比对确认仅增 `torch.no_grad()` 与内存清理，不主张默认 80 步 NUTS 刷新及 $>160$ 点子样本生产轨迹绝对全序列等价；(2) 对 `t40404/t41151/t41153`（及 `OR-v7` `t41892/t42238`），明确表述为**调度器启动确认状态不确定，最终规范归并零重复**，不声称历史尝试绝对零消费 | 详见下文第四节精确历史回执与范围定界 |
| **Stage B2** | 初始方案 240 片与实际完成 118 片未说清；消融笔误“8 个 Stage-3 活跃配置×280”；收集脚本未说明 `gpu1/gpu2` 汇集路径；`16,550,000` 被称为全项目历史成本；`328/369` 需标明为 `C1+C2` 共同输出差异 | 本报告第四节完整记录：最初按每片 8 项规划 240 片，实际派发合并重分片为 `38+30+50=118` 片（`1,920` 项实验身份与预算完全不变）；明确消融为 **14 个活跃配置 × 20 = 280** 次实跑 + **8 个精确别名配置 × 20 = 160** 条零成本派生；明确 `gpu1` 6 片经 SHA-256 校验直传 `gpu2` 汇集；三层成本保持严格口径（`16,550,000` 仅指 `OR-v6` 正式批次 + `OR-v7` 增量）；`328` 推荐数变化与 `369` HV 变化在 JSON 与报告中明确标注为 **`C1+C2` 联合修复后的输出差异** | [SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json](results_or_v8_20261128/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json) L168；本报告第四节 |
| **Stage C1** | `qNEHVI` 与 `qLogNEHVI` 混称 `"log-space noisy formulations"`；`Salemi2019` 被归入 `"Moderate / Enum."`；`"global metamodels are indispensable"` 过强；Table 1 将 Noisy MOBO 领域笼统归为同方差/均值约束；外部比较器称 `"six published external baselines"`；缺 Tan 未发表原稿 VEPM 来源；符号脚本无条件宣称 `"0 symbol collisions"`；缺 `ARD/RBF/NUTS` 等真实首次展写 | (1) 主文 §2.3 准确拆分 `qNEHVI`（Daulton 2021）与对数数值形式 `qLogNEHVI`（Ament 2023，BoTorch 实现）；(2) §2.1 与 Table 1 将 GMRF DOvS（Salemi 2019 / Semelhago 2021，大离散格网）与枚举式 R&S（Lee 2010 / Applegate 2020 / Rojas Gonzalez 2025）彻底分开，删去 `"indispensable"`；(3) Table 1 区分文献方法家族与本研究统一预算适配（加注指向 EC Table C.2）；(4) 全文统一称 **`six literature-based comparator implementations`**；(5) 新增双盲合规可核验条目 `Anonymous2023Working`（真实 Word 原稿题名与年份，不虚构发表期刊、不泄盲审作者名）清晰交代 VEPM 谱系并同 `Negoescu2011`/`Zheng2022` 区分；(6) 重写 `generate_sfa_audit.py` 为人工注册清单 + 自动化公式块抽取 + **真实阅读顺序首次展写扫描器**，补齐 `ARD/RBF/NUTS/QMC/MLE/LHD/IGD/SD/MEI/IMSPE/SK/VEPM/CAISO/KL/SE/TR` 全部首次展写，并消除 `\kappa_{\mathrm{SE},\nu} \to \kappa_{\mathrm{sub},\nu}` 与标准误 `SE` 的下标重叠 | `generate_sfa_audit.py` 实测 `49/49` 简称 `0` 失败；`verify_or_v8_manuscript.py` 禁用词黑名单封禁全部旧误写 |
| **Stage C2** | Abstract 写 `"among all nine comparators"`（9 为总策略数，比较器为 8；工程为 10 总策略 / 9 比较器）；微电网 `62.4%` 为跨版本均值变化不宜放正文中；工程“单调”应限定为三预算严格 HV 均值；N=800 外部均值排序与 Holm 未显著分开写；OOS 成本下降应写作质量–覆盖–成本权衡 | (1) 新 Abstract（177 词）完全采用 `OR_Aligned_Writing_Draft` 替换稿，彻底消除比较器计数错误；(2) 主文 §5.1 统一 9 总策略（8 比较器）、§5.2 统一 10 总策略（9 比较器）；(3) 主文不出现跨版本 `62.4%` 修复幅度（保留于本修订档案中），严格区分 `N=500` 最低 CVR 与 `Pooled`/`R1` 更高均值、严格区分 `N=800` 对 6 外部比较器均值领先（5/6 raw $p\le 0.0437$，0/6 Holm $<0.05$）与 `Pooled`/`R1` 优势；(4) 工程预算趋势限定为**三预设预算严格可行 HV 均值递增**，同时前置披露 `ED N=800` 25.87% CVR 与 30% 全可行率；(5) 将 `61.4%` OOS 评价下降明确表述为伴随不同前沿的质量–覆盖–成本权衡 | `S_HetMOO_Operations_Research_Manuscript.tex` Abstract、§5.1–§5.2；`ec_appendix_c_tables.tex` |
| **Stage D** | 论文组织仍偏密集组件堆砌、缺少机制引导段、结论外多处重复防御性免责声明 | 全面落实 [OR_Aligned_Writing_Draft_cc2dd95_20261127.md](../reviews/review_cc2dd95_20261127/OR_Aligned_Writing_Draft_cc2dd95_20261127.md) 与两篇 OR 标的（Ankenman et al. 2010；Salemi et al. 2019）及 Tan 原稿叙事骨架：4 段引言 + 3 项清晰贡献 + 路线图；§3→§4 桥接段、方差模块与探索–复测模块机制主题段；§5 以 3 个研究问题开篇，每段遵循“问题→限定范围发现→关键证据→机制解释”；§6 3 段式精炼结论，将适用范围与限制集中于第三段 | 详见下文第五节 OR 近邻对标矩阵 |
| **Stage E** | `Subject classifications` 列 4 项（OR 指南限定 1–3 项）；主文表格内嵌于正文中（OR 官方指南要求表格集中在 References 之后）；EC Table C.2 窄列对齐与长词贴边 | (1) `Subject classifications` 缩减为严格 **3 项**（`Simulation`, `Programming`, `Healthcare`）；(2) 将 Tables 1–4 统一移至 References 后的 `\section*{Tables}`（Figs 1–5 保留在讨论处），消除独立空标题页；(3) EC Table C.2 全部改为左对齐 `>{\raggedright\arraybackslash}` 并优化首列宽消除贴边；(4) 实测主文总 **30 页**（不含参考文献与文末表 **25 页 $\le 30$**）、EC **30 页**（$\le$ 主文）、`verify_or_v8_manuscript.py`（含 11 项正反自测）**0 编码问题**、双 PDF 关键页渲染目检全部通过 | 双 PDF 渲染图已逐页视觉检查；6 套校验脚本退出码全 `0` |

---

## 三、基线比较器与测试问题代码保真度审计结论（Stage A3）

基于只读源码核查与既通过的 52 项回归测试（含 `baselines/test_baselines_rigor_or_v6.py` 与 `baselines/test_output_coordinates.py`），确认**零偷懒简化、零参数误写、零刻意削弱基线**：

1. **六个文献驱动外部比较器（`baselines/sota_baselines.py`，2,500+ 行）**：
   - `BoTorch-qLogNEHVI`（L161–468）：使用 `BoTorch 0.17.2` 默认 ARD RBF `SingleTaskGP` 与每步原生 `qLogNEHVI`（64 Sobol QMC 样本），归档实测 `349,540` 次尝试中 `0` 次异常回退；
   - `MORBO-c`（L876–1295）：按 Daulton et al. (2022) & Eriksson & Poloczek (2021) 构建轮转活跃信任域、固定方向增广 Chebyshev 中心、ARD 局部盒、约束 Thompson 采样与全局 LHD 重启；
   - `hetGP-cParEGO`（L1296–1916）：按 Binois et al. (2018) Eqs. (2)–(8) 实现 ARD 联合惩罚极大似然 `hetGP` 与 `checkHom` 检测，结合 ParEGO 标量化 EI 与边界加权 Woodbury 秩一复测启发式（EC Table C.2 如实披露其非全域 IMSPE 前瞻且采用插入均值简单克里金方差）；
   - `SAASBO-cMOO`（L1917–2191）：使用 Pyro NUTS 采样的 `SaasFullyBayesianSingleTaskGP`（128 warmup、64 draws 抽稀至 8）+ 混合矩匹配 + 约束 2D EHVI；
   - `SK-EHVI-Rep`（L2192–2550+）：采用随机克里金内在方差对角阵 + 辅助对数方差 GP + 约束 2D EHVI（$r_{\mathrm{infill}}=2$）+ 周期性间隔与边界复测（EC Table C.2 明确交代与 Rojas-Gonzalez et al. 2020 原 MEI + 简化 MOCBA 的适配关系）；
   - `POSLS-KG (VEPM)`（L469–750）：采用勘误修复后的线性信念知识梯度（Negoescu et al. 2011）与源自未发表先导稿件（`Anonymous2023Working`；真实本地存档文件：`Paper submission/A probabilistically constrained bi-objective simulation-based stochastic optimization.docx`，作者 `Zhen Tan`，最后修改 `2023-02-08`，标题 *"A probabilistically constrained bi-objective simulation-based stochastic optimization framework for urban transportation problems"*）的特征分区 VEPM 异方差共享及局部偏差 $\zeta_x$。
2. **十个合成基准与两个 24 维工程模拟器**：
   - `benchmarks/synthetic_suite.py`：维度涵盖 $d=5, 20, 30, 50$，离散解空间规模从 $40{,}176$（`Het-RZDT5-Smooth`）延伸至 $101^5 \approx 1.05\times 10^{10}$、$11^{20}\approx 6.7\times 10^{20}$、$11^{30}\approx 1.7\times 10^{31}$、$11^{50}\approx 1.2\times 10^{52}$，参数与参考前沿（含 `HD-Spectral-30` 与置乱对照共用确定性近似前沿 $\mathrm{HV}^*=1.46359$）100% 匹配 EC Table C.1。
   - `engineering_cases/ed_staffing_24.py`（$|\mathcal{X}|=11^{24}\approx 9.85\times 10^{24}$，非平稳 $M_t/G/s_t$ 离散事件队列，单调非回退排班）与 `microgrid_bess_24.py`（$|\mathcal{X}|=11^{24}$，2024 CAISO 真实 8,784 小时数据，183 偶数训练日 / 183 奇数独立持出日，1.50 MW 逆变器下垂钳位于 3.10 MW）代码参数 100% 匹配主文 §5.2 与 EC Section C.1。
   - 论文所有未全面领先之处均源于真实物理与有限预算权衡（如 `R1-ZeroRep` 将 100% 预算用于探索从而在平滑合成面获得更高 HV 但付出更高 CVR 与 2.59× 微电网 OOS 验证成本；`Homo-Null-20` 同方差对照下复制储备不带来 HV 收益；`HD-Spectral-30-Permuted` 置乱破坏公开 DCT-II 结构；`Microgrid-BESS-24` 逆变器下垂钳位点质量使全局池化在 $N=800$ 形成额外空间保守缓冲），所有反例与未通过 Holm 校正的比较均完整保留。

---

## 四、历史执行回执、划片档案与三层成本的准确收窄说明（Stage B1–B2）

1. **`SAASBO-cMOO` 内存热修数值等价范围（收窄）**：
   - [STAGE0_RECEIPTS.json](cluster/or_v7_20261127/STAGE0_RECEIPTS.json) 记录的对照实验（`Het-RZDT1, seed 4000, N=26`，源码 SHA-256 `3c8363eb488b → c25bbc3754b5`）证实热修前后仅增加 `torch.no_grad()` 与中间对象/Pyro 参数存储清理，在该测试案例上推荐集合 `recommended_x` 逐位一致且 `fitted_sig3_abs_diff = 0.0`。
   - **明确边界**：该 `N=26` 终端一致对照不覆盖生产预算 $N\in\{300,500,800\}$ 下的 80 步 NUTS 周期刷新与 $>160$ 点超参数子采样分支，因此**删除“排除所有生产轨迹和随机流偏移可能”的绝对断言**，结论严格限定在源码内存释放审阅与已测 `N=26` 案例终端一致。
2. **历史不确定启动任务恢复范围（收窄）**：
   - 对 `OR-v6` 的 `t40404/t41151/t41153`（重试 `t41854/t41855/t41856` 退出 0）及 `OR-v7` 的 `t41892/t42238`，归档记录显示 `started_at=null`、空 `remote_pids` 与 `launch_ack_uncertain=true`，且旧记录取消时间戳晚于替代任务完成时间。
   - **明确边界**：上述字段仅证明**调度器未收到确认启动回执**，不能独自证明远端绝对零执行或“先取消后恢复”。实际可被数据直接证明的结论是：**最终规范归并（`MERGE_SUMMARY.json`）无重复、无缺失、无冲突（`7,160 / 7,160` 键一一对应）**，不再声称全部历史尝试绝对零算力消耗。
3. **计划分片（240）与实际完成分片（118）、消融配置数及跨节点汇集路径**：
   - `OR-v7` 初始方案按每片 8 项规划 240 片（`1,920` 项）；实际调度阶段为适配集群队列与节点容量合并重划为 **118 个实际完成分片**（`wave1`: 38 片、`wave2`: 30 片、`wave3`: 50 片），全量 `1,920` 项实验身份、种子与预算保持完全一致。
   - 消融与敏感性试验包含 **14 个 Stage-3 活跃重跑配置 × 20 种子 = 280 次实跑**，外加 **8 个零新增成本精确别名配置 × 20 种子 = 160 条派生记录**（修正原方案中“8 个配置 × 280”的笔误），共同构成 22 组（含 2 组已有配置共 24 组）表项。
   - 跨节点汇集步骤：`gpu1` 完成的 6 个分片（12 个结果/完成标记文件）经逐文件 SHA-256 校验后直传至 `gpu2` 归并输入目录，随后由 `gpu2` 归并任务 `t42265` 统一合并 HPC NFS、`gpu2` 本地与 `gpu1` 传回分片；本轮 `OR-v8` 零新增仿真取证修正任务 `t42746` 直接读取 `gpu2` 上只读的 `OR-v7` 已归并档案（`/home/erzhu419/shetmoo_or_v7_20261127/merged/`），输出修正后的小 JSON 与 5 张矢量图。
4. **三层计算成本与 `328/369` 差异口径**：
   - Layer 1（`OR-v7` 新鲜运行 `1,920` 次）：优化 `1,012,000` + OOS `3,323,000` = **`4,335,000`** 次物理评价；
   - Layer 2a（保留 `OR-v6` 运行 `5,080` 次）：优化 `2,708,000` + OOS `5,129,000` = **`7,837,000`** 次物理评价；
   - Layer 2b（`OR-v7/v8` 规范主矩阵 `7,000` 实跑 + `160` 零成本派生 = `7,160` 条）：优化 `3,720,000` + OOS `8,452,000` = **`12,172,000`** 次物理评价（本轮 `OR-v8` 新增仿真预算为 **`0`**）；
   - Layer 3（仅 `OR-v6` 正式批次 `12,215,000` + `OR-v7` 增量 `4,335,000` 累计）：**`16,550,000`** 次物理评价（不称为自 Tan 初稿以来的全项目历史成本）。
   - `1,920` 次新鲜运行中 `328` 组推荐数变化、`369` 组 HV 变化（以及微电网 `N=500` 严格 HV 均值由 `0.00502` 变为 `0.00815`、描述性变化 `+62.4%`）严格标注为 **`C1+C2` 联合修复后的版本间输出差异**，不拆分为单一缺陷因果效应，且跨版本 `62.4%` 留存本修订档案而不写入投稿正文。

---

## 五、对标两篇 *Operations Research* 顶刊及 Tan 原稿的结构精进对照（Stage D）

| 论文模块 | 对标标的与组织原则 | `OR-v8` 落地改动 |
|---|---|---|
| **Abstract（177 词）** | OR 官方指南（$\le 200$ 词、零公式）+ `OR_Aligned_Writing_Draft` §III | 去除密集内部模块罗列与 `"nine comparators"` 计数误写，前置问题、跨设计字典+纯误差标尺核心机制、限定 $N=800$ 与 7/9 显著性及工程质量–风险–验证成本权衡 |
| **§1 Introduction** | Ankenman et al. (2010) & Salemi et al. (2019) 问题先行 + Tan 原稿动机骨架 | 4 段流畅叙事（运营决策与大离散空间 → 认知与物理双不确定性 → 既有三流派与缺口 → `S-HetMOO` 思路）+ 3 项清晰递进贡献 + 路线图；**0 编号/展示公式**，消除冗余子节与重复免责句 |
| **§2 Literature Review** | 三轴清晰定位 + 准确区分方法家族与实现配置 | 区分 GMRF DOvS 与枚举 R&S、区分 `qNEHVI` 与 `qLogNEHVI`、删去排他性 `"indispensable"`、新增 §2.3 末段明确交代 `Anonymous2023Working`（Tan 未发表原稿）VEPM 谱系，将 Table 1 移至文末 References 之后 |
| **§3 Problem & Conditional Model** | Ankenman et al. (2010) 两层范式（先条件预测模型，后参数估计） | 独立呈现机会约束等价重构（Lemma 1）、公开结构字典、固定参数全通用克里金后验（Lemma 2）与 7 点高斯–埃尔米特可行概率近似 |
| **§4 Estimation, Allocation & Analysis** | Ankenman (2010) 参数估计 + Salemi (2019) 模块对应决策 | 增补 §3→§4 桥接段、方差估计与探索–复测机制主题段；保持 3 阶段完整公式与 4 命题 + 2 定理；文末仅以 1 句准确说明伴随 Lean/SymPy 标量代数校验脚本并引导读者至 EC Appendix B |
| **§5 Numerical Experiments** | Salemi et al. (2019) 研究问题先行、逐题作答 | 以 3 个明确研究问题开篇；主结果段按“问题→限定范围发现→关键证据→机制解释”组织，不再逐行朗读全表；所有 4 张主文表格置于 References 后，5 张矢量图留于正文讨论处 |
| **§6 Conclusion** | 精炼总结 + 单段集中界定适用范围 | 3 段式 OR 规范结论：核心方法总结 → 质量/可靠性/验证成本联合启示 → 集中一段完整交代自适应与固定样本理论边界、结构对齐依赖、钳位池化现象、工程残余违约率及未来方向（含 CRN、多目标、多约束） |

---

## 六、最终独立复验命令与结果回执（全部 6 项脚本退出码 = `0`）

```powershell
# 1. Lean 4.36.0 标量代数核心校验（exit 0, 0 sorry, 纯核心公理）
lean paper/or_v8_20261128/S_HetMOO_Proofs.lean

# 2. SymPy / NumPy 分层符号与有限验证（exit 0, 15 例真实 k*(n) KL Chernoff 全部通过）
python paper/or_v8_20261128/verify_symbolic_proofs.py

# 3. 审稿格式、OR 规范（1-3 分类 / 文末表 / 25p<=30p / EC 30p<=30p）、修正取证内容与 11 项正反自测
python paper/or_v8_20261128/verify_or_v8_manuscript.py --self-test
python paper/or_v8_20261128/verify_or_v8_manuscript.py

# 4. 人工符号注册清单 + 自动公式块抽取 + 真实阅读顺序简称首次展写扫描（49/49 通过, 0 失败）
python paper/or_v8_20261128/generate_sfa_audit.py

# 5. 四版本描述性纵向对照生成（OR-v4 → OR-v5 → OR-v6 → OR-v7/v8）
python paper/or_v8_20261128/compare_revisions_or_v8.py
```

- **实测汇总**：`self_test=0`、`verify=0`（`0` 编码问题；主文总 **30 页**，不含参考文献与文末表 **25 页**；EC **30 页**）、`sfa=0`（`55` 组人工符号、`28` 公式块、`49/49` 简称首展通过）、`sympy=0`、`lean=0`、`compare=0`，双 PDF 关键页面（含标题摘要、Fig. 4–5 新 `$\mu_1,\mu_2$` 轴标、文末 Tables 1–4、Conclusion、EC Table A.1、Prop. B.4 等号条件、§B.5 与 Table C.2）全部经渲染目检确认版面洁净无瑕。

---

## 七、`cc2dd95 → OR-v8` 修改对照表与关键交付物 SHA-256 指纹账本

完整独立对照文件见 [longitudinal_comparison_cc2dd95_to_or_v8.md](results_or_v8_20261128/merged/publication_details/longitudinal_comparison_cc2dd95_to_or_v8.md) 与 [LONGITUDINAL_COMPARISON_ORv4_to_ORv8.json](paper/or_v8_20261128/LONGITUDINAL_COMPARISON_ORv4_to_ORv8.json)。核心交付物 SHA-256（前 16 位）与字节数如下：

| 关键交付物路径 | 字节数 | SHA-256（前 16 位） | 说明 |
|---|---:|---|---|
| [paper/or_v8_20261128/S_HetMOO_Operations_Research_Manuscript.pdf](paper/or_v8_20261128/S_HetMOO_Operations_Research_Manuscript.pdf) | 1,016,846 | `b9d0ca238f826537` | 最新主文 PDF（30 页；正文 25 页；Tables 1–4 在 References 后） |
| [paper/or_v8_20261128/S_HetMOO_Electronic_Companion.pdf](paper/or_v8_20261128/S_HetMOO_Electronic_Companion.pdf) | 722,066 | `685cb81ebb4a1245` | 最新电子补充材料 PDF（30 页 $\le$ 主文） |
| [results_or_v8_20261128/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json](results_or_v8_20261128/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json) | 6,288 | `22843c5c191e6640` | `gpu2` `t42746` 零仿真修正后的 5,400 单跑 `hv_feas` 与 BoTorch 审计 |
| [paper/or_v8_20261128/SYMBOLIC_PROOF_AUDIT.json](paper/or_v8_20261128/SYMBOLIC_PROOF_AUDIT.json) | 3,445 | `ace325182ed8b7b9` | 分层 SymPy/NumPy 校验输出（含 15 例真实 $k^\star(n)$ KL Chernoff） |
| [paper/or_v8_20261128/S_HetMOO_Proofs.lean](paper/or_v8_20261128/S_HetMOO_Proofs.lean) | 9,160 | `f6721ff84f1561bb` | Lean 4.36.0 `Rat` 6 项标量代数核心（0 `sorry`） |
| [cluster/or_v8_20261128/recompute_forensic_and_figures_or_v8.py](cluster/or_v8_20261128/recompute_forensic_and_figures_or_v8.py) | 7,134 | `516c9b9a76b9802f` | `gpu2` 零仿真取证修正与矢量图重绘脚本 |
| [paper/generate_or_v8_figures.py](paper/generate_or_v8_figures.py) | 15,944 | `f9e2fa142f1a76e1` | 统一 Fig. 4(a)/5(a) $\mu_1,\mu_2$ 轴标的发表级矢量图生成脚本 |

