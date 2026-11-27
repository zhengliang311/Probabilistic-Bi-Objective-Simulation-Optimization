# `0acef13 → OR-v7` 逐项修改记录、科学依据与全量可追溯报告（2026-11-27）

> **基线提交**：`0acef13`（分支 `codex/shetmoo-stage3-20261124`）  
> **评审依据**：[Review_0acef13_20261127.md](../reviews/review_0acef13_20261127/Review_0acef13_20261127.md) 与 [Improvement_Plan_0acef13_20261127.md](../reviews/review_0acef13_20261127/Improvement_Plan_0acef13_20261127.md)  
> **预冻结方案**：[Research_Plan_and_Pipeline_ORv7_20261127.md](Research_Plan_and_Pipeline_ORv7_20261127.md)  
> **历史隔离原则**：`results_or_v4..v6/`、`paper/or_v4..v6/`、`cluster/or_v4..v6/` 全部保持只读未改动；原始逐运行 `.jsonl` 留存集群，本机仅同步 247 KB 轻量级汇总 CSV/JSON、LaTeX 表格与矢量 PDF 图表。

---

## 一、本轮改动文件总览（相对 `0acef13`）

### 1.1 修改的既有源码与文档（仅 4 个文件，全部外部基线与仿真器代码零改动）
| 文件路径 | 修改行数 | 核心改动摘要 | 修改依据 |
|---|---:|---|---|
| [s_hetmoo/optimizer.py](s_hetmoo/optimizer.py) | `+73 / -42` | 修复 Stage-3 `C1`（返回探索前同步拟合 `fit(rescreen=False)` 并复核确认态）与 `C2`（`_select_finalists` 全局 `tol=1e-8` 目标值去重及 Layer-1 胜出者等价副本屏蔽） | `Review_0acef13` §4（C1, C2） |
| [s_hetmoo/test_s_hetmoo.py](s_hetmoo/test_s_hetmoo.py) | `+244 / -0` | 新增 `test_or_v7_c1_stage3_return_to_explore_syncs_before_acq` 与 `test_or_v7_c2_select_finalists_global_tie_dedup` 两项真实生产路径回归测试（总计 52 项） | `Review_0acef13` §4 & `Improvement_Plan` Stage 1 |
| [paper/generate_result_tables.py](paper/generate_result_tables.py) | `+13 / -13` | 诚实重命名外部比较器（`SK-MOO-MOCBA → SK-EHVI-Rep`、`POSLS-KG (Fixed) → POSLS-KG (VEPM)`）；统一返回集合符号 `$|A| \to |\widehat{\mathcal{P}}|$` 与 `$\gamma \to \gamma_{\mathrm{term}}$`；EC 长表行距 `\arraystretch=0.90` | `Review_0acef13` §6.4/6.6/10.4 & 1-对-1 符号双射要求 |
| [README.md](README.md) | `+20 / -1` | 置顶 `OR-v7` 规范入口、可追溯资产链接与实验结论，完整保留历史 `OR-v4..v6` 记录 | 项目可追溯治理 |

### 1.2 隔离新增的 `OR-v7` 完整交付目录与脚本
- **方案与审计报告**：`Research_Plan_and_Pipeline_ORv7_20261127.md`、`Revision_Report_0acef13_to_ORv7_20261127.md`、`Symbol_Formula_Acronym_Audit_ORv7_20261127.md`。
- **论文定稿、形式化证明与核验套件（`paper/or_v7_20261127/`）**：主文与电子补充材料完整 LaTeX 源文件与编译 PDF（`S_HetMOO_Operations_Research_Manuscript.{tex,pdf}`、`S_HetMOO_Electronic_Companion.{tex,pdf}`、`main_sec1_to_4.tex`、`ec_appendix_a_algorithms.tex`、`ec_appendix_b_proofs.tex`、`ec_appendix_c_specs.tex`、`ec_appendix_c_tables.tex`、`bibliography_or_v7.tex`）、10 份机器生成表格 `tables/*.tex`、5 张矢量图 `figures/*.pdf`、绘图脚本 `paper/generate_or_v7_figures.py`、Lean 4.36.0 形式化证明 `S_HetMOO_Proofs.lean`、SymPy 符号验证 `verify_symbolic_proofs.py` & `SYMBOLIC_PROOF_AUDIT.json`、带 8 项反向自测的综合审稿脚本 `verify_or_v7_manuscript.py`、符号公式简称扫描脚本 `generate_sfa_audit.py`、四版本纵向对比脚本 `compare_revisions_or_v7.py` & `LONGITUDINAL_COMPARISON_ORv4_to_ORv7.json`。
- **有界重算与取证管线（`cluster/or_v7_20261127/`）**：`STAGE0_RECEIPTS.json`、`HPC_PYTEST_RECEIPT.json`、`SOURCE_MANIFEST_SHA256.json`、`build_or_v7_manifests.py`、`manifests/{SCOPE_SUMMARY,wave1_eng_and_abl,wave2_synth_n300_n500,wave3_synth_n800}.json`、`submit_or_v7_hpc.py`、`pack_and_deploy_or_v7.py`、`merge_or_v7.py`、`audit_figure_coverage.py`、`collect_analyze_or_v7.sh` 及全量调度任务清单 `*.jsonl`。
- **轻量汇总结果与审计报告（`results_or_v7_20261127/merged/`）**：`MERGE_SUMMARY.json`、`SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json`、`publication_details/{figure_coverage_audit.{json,csv},prose_statistics.json,synthetic_recommendations.csv,shetmoo_saved_allocation.csv,engineering_evaluation_costs.csv,longitudinal_comparison_71b49b0_to_or_v7.md}` 及各基准/工程 `summary.csv` 与 `wilcoxon_holm.json`（**0 原始 `.jsonl`**）。

---

## 二、逐项评审意见（`Review_0acef13_20261127.md`）1-对-1 修改记录与科学依据

| 编号 | 评审指出的问题（原状） | 本轮具体修改 | 科学依据与理由 | 核验证据 / 位置 |
|---|---|---|---|---|
| **R1 (Stage 0)** | 缺 `t40372`（50 项 pytest）、3 例失败分片恢复、50 片转 `gpu2` 与 `SAASBO` 内存热修数值等价回执 | 从集群与 `scheduleurm` 原始状态归档全部回执，并配对验证 `SAASBO` 热修前后（`3c8363eb488b → c25bbc3754b5`）仅增加 `torch.no_grad()` 与内存释放 | 用原始记录与逐位对比代替口头断言，证明 `recommended_x` 逐位一致且 `sig3_diff = 0.0`，排除热修引入随机流偏移的可能 | [STAGE0_RECEIPTS.json](cluster/or_v7_20261127/STAGE0_RECEIPTS.json) |
| **R2 (C1)** | Stage-3 间隔更新下，返回探索前未拟合新观测导致旧 `noise_diag` 与新计数 `n+1` 混用（秩一打分错位） | 在 `optimizer.py` 维护 `s3_has_unfitted_obs`；返回探索前强制执行固定支撑同步拟合 `fit(rescreen=False)`、重算可行性/计数并复核 `all(_is_confirmed)` 后再进入探索 | 保证秩一公式与 `select_next_explore_or_replicate` 严格共享同步的均值/方差/计数状态，且保留唯一中点重筛 | [optimizer.py](s_hetmoo/optimizer.py) L440–585；[test_s_hetmoo.py](s_hetmoo/test_s_hetmoo.py)（误差 `<1e-12`）；HPC `t41874` `52 passed` |
| **R3 (C2)** | `_select_finalists` Layer-1 去重后，Layer-2 回填及低分回退仍可重新引入同预测目标副本；旧报告误写容差 `1e-9` | 在进入 Layer-2 前剔除与 Layer-1 胜出者目标差 `<= 1e-8` 的全部候选，并对低分回退施加相同全局 `tol=1e-8` 去重；全文统一写 `10^{-8}` | 防止平坦或下垂钳位前沿上的等价副本占用 12 个 Stage-3 槽位并稀释确认预算，使代码与主文/EC 表述严格一致 | [optimizer.py](s_hetmoo/optimizer.py) L195–240；[test_s_hetmoo.py](s_hetmoo/test_s_hetmoo.py)；`Microgrid N=500` CVR 下降 23.3 pp |
| **R4 (§5.1)** | 将低信号复制阻尼称为 `"confirmed-homoscedasticity guard"` / `"纯数学逻辑修复"` | 主文、EC 与审稿脚本全量改为 `"low-heteroscedasticity-signal replication damping rule"`（自适应有限预算工作规则），并将 `"confirmed-homoscedasticity"` 加入禁用词黑名单 | `rho_3 <= 0.1` 可能由信号弱或覆盖不足触发，并不证明真实同方差；归入自适应工作规则更严谨 | `main_sec1_to_4.tex` L298；`S_HetMOO_Operations_Research_Manuscript.tex` L89；`ec_appendix_c_tables.tex` L28；`verify_or_v7_manuscript.py` L48 |
| **R5 (§5.2)** | 预测值去重被称为无损删除；跨版本微电网推荐数下降被归因于去重 | 改为 `"tolerance-based prediction-equivalent representative selection"`（容差去重，纳入条件 HV 选择误差项）；跨版本对比仅作描述性展示 | 不同决策在压缩代理上预测相同不代表真实目标等价；避免虚构无损定理或跨版本单因归因 | `main_sec1_to_4.tex` L313；`longitudinal_comparison_71b49b0_to_or_v7.md` |
| **R6 (§5.3)** | `HD-Spectral-30` 参考前沿表述过强，缺单跑最大 `hv_ratio` 全量审计 | 准确表述为 `"common deterministic approximate reference front"`（$\HV^*=1.46359$）；在 `gpu2` 对全量 `5,400` 次合成运行执行单跑最大 `hv_ratio` 审计 | 150,000 候选 + 14 轮整数邻域精炼是充分的共享近似基准而非 $11^{30}$ 全局精确解证明；审计证实 **`0/5,400`** 单跑超 `100%`（`HD-Spectral-30` 单跑最大 `98.51%`） | [SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json](results_or_v7_20261127/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json)；主文 §5.1.1 |
| **R7 (§5.4 / §10.1)** | 主文 §4.4 L298 写 `"After each simulation call"` 与 Stage-3 间隔刷新矛盾；S→R 条件与混合防线措辞偏强 | 精确改为 `"After each Stage-2 simulation call (and at every periodic, midpoint, return-to-exploration, or terminal synchronization point in Stage 3)"`；主文 S→R 补齐确定权重与正加权投影方差前提；混合防线仅主张单边非向下调整；零变差插补称降低伪斜率影响；4 信任域准确表述为 3 标量化 + 1 目标感知多样性域 | 消除主文与 EC 伪代码/实现之间的交叉表述错位，实现理论—算法—实现三层清晰对应 | `main_sec1_to_4.tex` L242–315；`ec_appendix_b_proofs.tex` |
| **R8 (§6.1)** | 误写 BoTorch 0.17.2 默认核为 Matérn-5/2；将 `qlog_fallbacks=0` 夸大为“100% 原生排序无数值回退” | EC Table C.2 更正为 `BoTorch 0.17.2 default ARD RBF SingleTaskGP`；归档全量审计 `0` 异常回退 / `349,540` 次尝试，精确表述为 `"zero exception fallbacks across all 349,540 per-step native qLogNEHVI acquisition attempts"` | 忠实匹配 `botorch==0.17.2` 默认核源码与 `sota_baselines.py` 中异常回退计数器语义 | `ec_appendix_c_specs.tex` Table C.2 & L64；主文 §5.1.1；[SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json](results_or_v7_20261127/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json) |
| **R9 (§6.2–6.4)** | `MORBO-c` / `hetGP-cParEGO` / `SK-MOO-MOCBA` 被称为“文献级忠实复现”；主文误将 Rojas-Gonzalez 2020 写成 EHVI | 将 `SK-MOO-MOCBA` 全局更名为 **`SK-EHVI-Rep`**；主文文献综述更正 Rojas-Gonzalez et al. (2020) 原算法为随机标量化 **MEI + 简化 MOCBA**；EC Table C.2 逐一披露 `MORBO-c`（轮转域 + 固定方向 Chebyshev + 全局 LHD 重启）与 `hetGP-cParEGO`（边界加权 Woodbury 秩一启发式而非全域 IMSPE 前瞻，以及插入均值简单克里金方差） | 消除名实错配，保留已验证的强比较器价值，同时把所有外部比较结论严谨限定在明确披露的统一预算适配实现上 | `main_sec1_to_4.tex` §2.2 & Table 1；`ec_appendix_c_specs.tex` Table C.2；`generate_result_tables.py`；`generate_or_v7_figures.py` |
| **R10 (§6.6)** | VEPM 误展写为 `"variational expected Pareto-margin"`，且将 `POSLS-KG` 误归为同方差基线 | 全局更正为 **`POSLS-KG (VEPM)`**（*Variance Estimation Parametric Model*，特征分区共享方差 + 局部偏差 $\zeta_x$）；主文 §5.1.2 将“四个同方差外部基线”更正为“三个同方差 GP 基线（`1.380–1.397`）与分区式 `POSLS-KG (VEPM)`（`1.526`）”；禁用词脚本永久封禁误写 | 彻底清除技术名词幻觉与对比基线能力误述，如实承接原 Tan 稿的未知方差共享设计 | `ec_appendix_c_specs.tex` L64；`S_HetMOO_Operations_Research_Manuscript.tex` L90；`verify_or_v7_manuscript.py` L43 & L49 |
| **R11 (§6.7)** | 宣称所有基线共享“完全相同的初始设计预算” | 删除该误述，主文与 EC Table C.2 明确说明共享完全相同的**总优化评价预算 $N$** 与后验 OOS 规则，同时列明各方法各自原生初始设计规则 | 真实代码各基线初始化上限不同（17%/18%/20%/25%/30%），如实披露维护方法透明性 | `ec_appendix_c_specs.tex` L41 & Table C.2；`verify_or_v7_manuscript.py` L44 |
| **R12 (§7.1–7.4)** | 微电网反例过度概括（称 R1 三预算 CVR 均更低，忽视 $N=300$）；未区分 raw 与 Holm $p$ 值；耗时对比未标明异构集群描述性 | 严格按 `OR-v7` JSON 写明：`Microgrid N=300` `S-HetMOO` 同时在 HV（`0.00734 vs 0.00586`）和 CVR（`47.50% vs 57.28%`）优于 R1，`N=500` CVR（`30.17%`）居全场 10 方法最低，仅 `N=800` R1 以 2.59× 推荐数获得非显著更高均值 HV；全文严格并列 raw 与 Holm $p$ 值；全部运行时间明确标注“跨异构多节点集群的描述性记录” | 杜绝任何过度泛化、切换显著性口径或非受控计时因果归因 | `S_HetMOO_Operations_Research_Manuscript.tex` §5.1–5.2；`ec_appendix_c_tables.tex` |
| **R13 (§8.1–8.2)** | 将 358 单元统称独立实验单元；`verify_or_v6` 读取不存在的 `unresolved_items` 与顶层 `reused_records` 字段且缺反向自测 | 精确区分 `350` 实际配置（`7,000` 运行）+ `8` 精确别名（`160` 零成本派生）= `358` 单元（`359` 展示行）；重写 `verify_or_v7_manuscript.py` 读取真实字段 `unresolved`、`sources.reused_records` 与完整 3 层成本，新增 `--self-test` 8 项正反单元测试全部通过 | 彻底堵住检查器假阴性漏洞并确保“0 issues”具备可验证的拦截能力 | [verify_or_v7_manuscript.py](paper/or_v7_20261127/verify_or_v7_manuscript.py)（`--self-test` PASS） |
| **R14 (§10.4)** | Abstract 243 词且含多处数学公式；引言含公式(1.1)；EC 31 页长于主文 30 页；缺 OR 必备元数据 | Abstract 精炼为 **192 词纯文本零公式**；引言 **0 展示公式**；新增 `Area of review` / `Subject classifications` / `Keywords` / `Code and data availability`；主文 **32 页（不含文献 29 页 $\le 30$ 页）**，EC **29 页（$\le$ 主文不含文献页数）** | 100% 满足 INFORMS *Operations Research* 现行作者投稿指南全部硬性红线 | `S_HetMOO_Operations_Research_Manuscript.pdf`；`S_HetMOO_Electronic_Companion.pdf` |

---

## 三、11 项发表级文稿质检与形式化证明核查记录

1. **数学符号 1-对-1 严格双射（[Symbol_Formula_Acronym_Audit_ORv7_20261127.md](Symbol_Formula_Acronym_Audit_ORv7_20261127.md)）**：
   - 全文审计 **55 组核心数学符号**，0 冲突、0 重叠，首次出现就近给出本真物理/数学涵义。
   - 彻底消解全部 10 组历史符号冲突：$\xi$ 拆分为 $\xi / u_{k,i} / \Upsilon_{\mathrm{day}}$；$A,\mathcal{F}$ 拆分为 $\widehat{\mathcal{P}}$（彻底替代全表 $|A|$）$/ \mathcal{A}_{t_3} / \mathcal{F}^* / M_k / A_G$；$B,V$ 拆分为 $B_\psi / R_{\mathrm{TR}} / V_k / \mathcal{U}_{\mathrm{vis}} / \mathcal{I}_{\mathrm{vis}} / \mathcal{V}_{\mathrm{veto}}$；$\tau$ 拆分为 $\tau / \kappa_{\mathrm{SE},\nu}^2 / \varsigma_k^2 / \vartheta_{\mathrm{dom}} / \kappa_{\mathrm{epi}}$；$\gamma,\theta,\psi,\omega$ 拆分为 $\theta_k / \gamma_{\mathrm{term}} / c_{\mathrm{eBIC}} / p_{\mathrm{veto}} / \delta_{\mathrm{nc}} / \hat{s}_{\mathrm{proj},k} / \varphi_v,\varphi_\mu / \psi,\psi_1 / \omega_{k,i} / W_g^{\mathrm{GH}}$；并将工程目标符号统一为 $\mu_1(x),\mu_2(x)$。
2. **数学公式全量核查**：共 **27 条** 展示/编号公式（主文 §3–§4 共 16 条，引言 **0 条**；EC 共 11 条），无重复重叠。
3. **专业简称全量核查**：共 **52 个** 专业简称，经程序扫描确认主文首次出现 100% 精准给出全称（本轮补齐 `UK`、`HV`、`RMSE`、`CVR`、`SE`、`OOS`、`DES`、`CV`、`CDF`、`BESS`、`PV`、`EV`、`MCMC` 等首次展写）。
4. **引言结构与创新点呈现**：对齐 *Operations Research* 与原 Tan 稿组织范式，清晰分层呈现研究背景与运营意义（§1.1）、三大方法论挑战与研究空白（§1.2）、四项核心创新与贡献及全文路线图（§1.3），并在 §2 给出三大学派发展脉络归纳与 Table 1 定量定位矩阵。
5. **机械化定理证明与符号验证**：
   - **Lean 4.36.0（[S_HetMOO_Proofs.lean](paper/or_v7_20261127/S_HetMOO_Proofs.lean)）**：`exit 0`、**0 `sorry`**、仅依赖纯核心公理 `[propext, Classical.choice, Quot.sound]`，形式化证明 6 项核心恒等式与不等式（`uk_rank1_sherman_morrison_identity`、`total_sse_scaling_conservation`、`cauchy_schwarz_amgm_blend_bound`、`one_sided_hybrid_monotonicity`、`chance_margin_error_decomposition`、`convex_pooling_bounds`）。
   - **SymPy 1.14.0（[verify_symbolic_proofs.py](paper/or_v7_20261127/verify_symbolic_proofs.py) / [SYMBOLIC_PROOF_AUDIT.json](paper/or_v7_20261127/SYMBOLIC_PROOF_AUDIT.json)）**：秩一与 Total-SSE 符号残差均为 `"0"`，全 UK LOO 数值误差 `9.38e-13`、秩一误差 `5.55e-17`，50 位高精度验证 trigamma 递推、$\phi(2)/\phi(3)=2$ 与受约束最优 $r_0^\star=3$。
6. **参考文献逐篇联网核实与 4 处实质勘误（[bibliography_or_v7.tex](paper/or_v7_20261127/bibliography_or_v7.tex)）**：
   - `ChenZhou2017`：修正为 *European Journal of Operational Research*, 262(2), 575–585；
   - `Applegate2020`：修正篇名为 `"tractable approximations via SCORE"`；
   - `Hunter2019`：修正为 *ACM TOMACS*, 29(1), Article 7, 7:1–7:36；
   - 核准 `Cooper2020`、`Zheng2022`、`Zheng2019`、`Daulton2022`、`Eriksson2021`、`Wan2021` 精确篇名与 PMLR 卷页号；全稿引文与文献条目实现 **100% 双向双射**。
7. **视觉逐页目检与自动化核查**：渲染主文与 EC 关键页（含标题摘要、Table 1–4、Fig. 1–5、结论与 EC 表格）目检确认零裁切零遮挡，修正主文跨文档编号（`EC Table C.13` 与 `EC Tables C.16–C.17`）、优化 Table 1 列宽避免词中断行、理顺 EC 目录与 Algorithm A.1 首页排版；[verify_or_v7_manuscript.py](paper/or_v7_20261127/verify_or_v7_manuscript.py) 以 **0 问题** 通过。

---

## 四、集群有界重算（`1,920` 组）、归并完整性与三层成本台账

- **部署与验证**：78 文件源码包逐一 SHA-256 校验部署至 HPC NFS（`VERIFY_OK files=78`）、`gpu2`（`GPU2_VERIFY_OK files=78`）、`gpu1`（`GPU1_BASE64_VERIFY_OK files=78`）。
- **调度执行与严格划分**：Wave-0 预检 `t41875..t41878`（4/4 `SHARD_COMPLETE`）；全量 1,920 项受 Stage-3 影响的运行通过 `scheduleurm` 跨 HPC、`gpu2`、`gpu1` 三路并行完成（中间对确认无进程无文件的死启动任务 `t41892`、`t42238` 执行洁净取消与同切片补派，并在每次队列均衡后验证无重叠全覆盖 `wave1=720/720`、`wave2=800/800`、`wave3=400/400`，`missing=0, dups=0`）；`gpu1` 6 分片 12 文件流式直传 `gpu2` 并逐一 SHA-256 校验通过。
- **服务端零冲突归并（`gpu2` 任务 `t42265`，exit 0）**：
  - `expected_count = actual_count = 7,160`（358 单元），`unresolved = 0`、`corrupt_records = 0`、`orphan_records = 0`、`conflicting_duplicates = 0`、`160/160` 跨表别名误差 `0`、`60/60` OOS 方案级绘图覆盖率 `100%`。
  - **C1/C2 真实影响**：在 `1,920` 组新鲜运行中，`328` 组推荐数变化、`369` 组 HV 变化（`max_abs_hv_diff = 0.171454`）。

| 计算成本层 | 记录数 | 优化评价次数 | 独立 OOS 评价次数 | 物理总评价次数 |
|---|---:|---:|---:|---:|
| Layer 1：`OR-v7` 增量新鲜运行（`fresh_or_v7`） | 1,920 | 1,012,000 | 3,323,000 | 4,335,000 |
| Layer 2a：原样保留的未受影响 `OR-v6` 运行（`retained_or_v6`） | 5,080 | 2,708,000 | 5,129,000 | 7,837,000 |
| **Layer 2b：`OR-v7` 规范主矩阵（7,000 独立运行 + 160 零成本派生）** | **7,160** | **3,720,000** | **8,452,000** | **12,172,000** |
| Layer 3：跨版本累计（`OR-v6` 全量 12,215,000 + `OR-v7` 增量 4,335,000） | — | 4,732,000 | 11,818,000 | 16,550,000 |

---

## 五、四版本描述性纵向对照（`71b49b0 → 8410fd2 → 0acef13 → OR-v7`）

完整机器生成对照表见 [longitudinal_comparison_71b49b0_to_or_v7.md](results_or_v7_20261127/merged/publication_details/longitudinal_comparison_71b49b0_to_or_v7.md) 与 [LONGITUDINAL_COMPARISON_ORv4_to_ORv7.json](results_or_v7_20261127/merged/publication_details/LONGITUDINAL_COMPARISON_ORv4_to_ORv7.json)：

| 核心指标 | `OR-v4` (`71b49b0`) | `OR-v5` (`8410fd2`) | `OR-v6` (`0acef13`) | **`OR-v7`（本轮定稿）** | `OR-v7 − OR-v6` |
|---|---:|---:|---:|---:|---:|
| 合成 10 题 `S-HetMOO` HV ($N=500$) | 93.28% | 92.26% | 91.43% | **91.46%** | +0.03% |
| 合成 10 题 `S-HetMOO` CVR ($N=500$) | 1.68% | 1.60% | 1.90% | **1.74%** | -0.16% |
| 合成 10 题 `S-HetMOO` HV ($N=800$) | 94.62% | 94.63% | 93.60% | **93.61%** | +0.01% |
| 合成 10 题 `S-HetMOO` CVR ($N=800$) | 1.36% | 1.58% | 1.13% | **1.09%** | -0.04% |
| 合成 10 题 `Pooled-S-MOO` HV / CVR ($N=800$) | 90.94% / 5.73% | 90.45% / 4.54% | 88.60% / 4.59% | **88.57% / 4.62%** | -0.03% / +0.03% |
| `ED-Staff-24` `S-HetMOO` 严格 HV / CVR ($N=500$) | 0.5212 / 24.29% | 0.4167 / 31.99% | 0.5327 / 23.02% | **0.5327 / 23.02%** | 0.0000 / 0.00% |
| `ED-Staff-24` `S-HetMOO` 严格 HV / CVR ($N=800$) | 0.6176 / 14.84% | 0.4983 / 21.54% | 0.5707 / 25.87% | **0.5707 / 25.87%** | 0.0000 / 0.00% |
| `Microgrid-BESS-24` `S-HetMOO` 严格 HV / CVR ($N=500$) | 0.00688 / 60.63% | 0.00935 / 60.75% | 0.00502 / 53.50% | **0.00815 / 30.17%** | **+0.00313 / -23.33%** |
| `Microgrid-BESS-24` `S-HetMOO` 严格 HV / CVR ($N=800$) | 0.01228 / 21.97% | 0.01103 / 42.53% | 0.01237 / 31.37% | **0.01144 / 31.03%** | -0.00093 / -0.34% |
| `Microgrid-BESS-24` `Pooled-S-MOO` 严格 HV ($N=800$) | 0.01348 | 0.01283 | 0.01720 | **0.01496** | -0.00224 |

> **关键统计核验（`OR-v7` 同版本配对）**：合成 10 题 $N=800$ `S-HetMOO` 对 `Pooled-S-MOO` 均值领先 `+5.04 pp`（7/9 异方差题 Holm 显著胜、0 败、另 2 题 raw $p\le 0.0328$），均值 CVR `1.09%` 居全部 9 方法最低（低 `2.7×–9.9×`）；`ED-Staff-24` 与 `Microgrid-BESS-24` 严格 HV 均随预算 $N\in\{300,500,800\}$ 严格单调上升（`0.3671→0.5327→0.5707` 与 `0.00734→0.00815→0.01144`），`Microgrid-BESS-24` $N=800$ 均值严格 HV 超过全部 6 个外部基线两倍以上（5/6 外部基线 raw $p\le 0.0437$，九路 Holm $p\in[0.0953, 0.2229]$），并如实呈现下垂钳位边界条件与 OOS 审计成本权衡（较 `R1-ZeroRep` 减少 `61.4%` OOS 评价）。

---

## 六、可复算与独立核验命令索引

```powershell
# 1. 核心与基线回归测试（52 passed）
pytest -q s_hetmoo baselines engineering_cases phase0_tan_errata

# 2. Lean 4.36.0 与 SymPy 1.14.0 证明独立复验
lean paper/or_v7_20261127/S_HetMOO_Proofs.lean
python paper/or_v7_20261127/verify_symbolic_proofs.py

# 3. 论文格式、双射文献、数据一致性、禁用词与反向自测复验（0 issues）
python paper/or_v7_20261127/verify_or_v7_manuscript.py --self-test
python paper/or_v7_20261127/verify_or_v7_manuscript.py

# 4. 符号/公式/简称清单与四版本纵向对照复算
python paper/or_v7_20261127/generate_sfa_audit.py
python paper/or_v7_20261127/compare_revisions_or_v7.py
```
