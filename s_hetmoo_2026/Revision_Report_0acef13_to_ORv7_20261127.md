# `0acef13 → OR-v7` 逐项修改记录、科学依据与全量可追溯报告（2026-11-27）

本报告完整记录在本地提交 `0acef13`（分支 `codex/shetmoo-stage3-20261124`）基础上，响应独立评审报告（`reviews/review_0acef13_20261127/Review_0acef13_20261127.md` & `Improvement_Plan_0acef13_20261127.md`）以及全部 11 项 *Operations Research* 发表级文稿质检要求，执行 Stage 0–Stage 7 有界定稿修订（**`OR-v7`**）的每一项源码改动、证据回执、实验重算、形式化证明与排版核查结果。

---

## 1. Stage 0：历史回执补证与 `SAASBO` 内存热修逐位等价验证

针对评审指出的待补回执，全部在未修改任何历史归档目录（`results_or_v4..v6/`、`paper/or_v4..v6/` 保持只读）的前提下完成原始调度记录与哈希取证，归档于 [STAGE0_RECEIPTS.json](cluster/or_v7_20261127/STAGE0_RECEIPTS.json)：

| 核查项目 | 取证来源 | 核查结论 |
|---|---|---|
| HPC 生产环境 `pytest` | `t40372`（`node002`） | `50 passed`（exit 0） |
| `OR-v6` 3 例失败分片恢复链路 | `t40404 / t41151 / t41153 → t41854..t41856` | 原始分片确认无残留后同切片洁净补跑完成，零冲突 |
| `gpu2` 50 分片去向与最终归并 | `t41790..t41839`、`t41857` | `7,160/7,160` 零损坏零冲突归并完成 |
| `SAASBO-cMOO` 内存泄漏热修等价性 | `3c8363eb488b → c25bbc3754b5` | 仅添加 `torch.no_grad()` 与 `del` / `gc.collect()` / `pyro.clear_param_store()`；配对复核确认 `recommended_x` 逐位一致且 `sig3_diff = 0.0` |

预冻结执行方案归档于 [Research_Plan_and_Pipeline_ORv7_20261127.md](Research_Plan_and_Pipeline_ORv7_20261127.md)。

---

## 2. Stage 1：两处 Stage-3 真实生产路径缺陷精确修复（`C1` & `C2`）与双端回归测试

仅修改核心优化器 [s_hetmoo/optimizer.py](s_hetmoo/optimizer.py) 的 Stage-3 逻辑，其余 6 个外部基线、基准生成器、工程仿真器与零 Stage-3 变体（`R1-ZeroRep-S-HetMOO`、`NoRep-NoOCBA`，核验 `optimizer.py:344` 确有 `n_stage3 == 0`）**零改动、逐位等价**：

1. **缺陷 `C1`（Stage-3 返回探索分支旧模型与新计数混用）**：
   - **成因**：Stage-3 若通过重复采样消耗了若干步后触发返回探索分支，此前未在返回探索前同步拟合最新累积观测，导致 `_acquire_explore` 可能使用过时的代理模型均值/方差预测搭配已更新的访问计数 `n_arr`，并可能遗漏最新确认状态翻转。
   - **修复**：引入 `s3_has_unfitted_obs` 脏标记；凡在返回探索前存在未拟合新观测，强制执行固定支撑同步拟合 `self.surrogate.fit(rescreen=False)`、清零标记、重算 `_certified_feasibility` / `_n_arr` / 超限计数，并重新检查 `all(_is_confirmed(f) for f in finalists)` 后再决定是否返回探索（同时保留唯一一次中点重筛 `s3_step + 1 == mid_rescreen_step`）。
2. **缺陷 `C2`（活跃决赛集合回填可能重复纳入同目标值副本）**：
   - **成因**：`_select_finalists()` 在 Layer-1 选优后进行 Layer-2 Pareto 筛选与低分回填时，未对 Layer-1 胜出者的目标值邻域（`tol = 1e-8`）做全局去重排除，导致在平坦/钳位前沿上可能重复塞入同目标值副本。
   - **修复**：在 `_select_finalists()` 中对低分回填施加全局 `tol = 1e-8` 目标值去重，且在进入 Layer-2 Pareto 筛选与回填前先剔除所有与 Layer-1 胜出者目标差在 `1e-8` 以内的候选点。
3. **新增生产路径回归测试（[s_hetmoo/test_s_hetmoo.py](s_hetmoo/test_s_hetmoo.py)）**：
   - `test_or_v7_c1_stage3_return_to_explore_syncs_before_acq`：验证 `noise_diag` 同步误差 `< 1e-13`、全 UK Sherman–Morrison 秩-1 公式匹配误差 `< 1e-12`、确认翻转正确中止返回探索以及单次中点重筛不变量。
   - `test_or_v7_c2_select_finalists_global_tie_dedup`：验证 Pareto 等价 `1e-10` 扰动平局对在 Layer-1/Layer-2 均严格去重。
4. **双端测试回执**：
   - 本机 `pytest -q s_hetmoo baselines engineering_cases phase0_tan_errata`：**`52 passed, 3 warnings`（267.04s）**。
   - HPC 生产环境 `t41874`（`node002`，归档于 [HPC_PYTEST_RECEIPT.json](cluster/or_v7_20261127/HPC_PYTEST_RECEIPT.json)）：**`52 passed, 1 warning`（285.46s）**。

---

## 3. Stage 3–5：有界 `1,920` 组全新 `OR-v7` 集群重算、零冲突 7,160 归并与深度取证审计

### 3.1 隔离部署与三路并行调度执行

- 构建 78 文件源码包并逐一 SHA-256 校验同步至三套完全隔离的集群目录：HPC NFS（`VERIFY_OK files=78`）、`gpu2`（`GPU2_VERIFY_OK files=78`）、`gpu1`（`GPU1_BASE64_VERIFY_OK files=78`）。
- 严格通过 `scheduleurm` 调度器执行 Wave-0 预检（`t41875..t41878`，4/4 `SHARD_COMPLETE`）与全量 `1,920` 项受 Stage-3 影响的独立运行（涵盖 `S-HetMOO`、`Pooled-S-MOO`、`GaussPlugin-S-HetMOO` 及除 `NoRep-NoOCBA` 外的全部消融/灵敏度配置），跨 HPC（`node002..node007`）、`gpu2` 与 `gpu1` 三路高并行执行，并经由无重叠分区校验确保 `wave1=720/720`、`wave2=800/800`、`wave3=400/400`（`missing=0, dups=0`）。
- `gpu1` 侧 6 个 `wave1` 分片（12 文件）通过内存流式管道直传至 `gpu2` 并通过逐文件 SHA-256 校验（本机零 `.jsonl` 落地）。

### 3.2 `gpu2` 服务端严格归并（`t42265`）与三层成本台账

`gpu2` 服务端任务 **`t42265`**（`collect_analyze_or_v7.sh`）退出码 0，生成 [MERGE_SUMMARY.json](results_or_v7_20261127/merged/MERGE_SUMMARY.json)、[SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json](results_or_v7_20261127/merged/SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json)、[figure_coverage_audit.json](results_or_v7_20261127/merged/publication_details/figure_coverage_audit.json) 及全套 10 份 LaTeX 表格与 5 张矢量图：

- **完整性不变量**：`expected_count = actual_count = 7,160`（358 个独立 20-seed 单元），`unresolved = 0`、`corrupt_records = 0`、`orphan_records = 0`、`conflicting_duplicates = 0`、`160/160` 跨表精确别名零误差（`mismatches = 0`）、`60/60` 方案级 OOS 绘图覆盖完整（`total_missing_point_arrays = 0`、`omitted_cells = []`）。
- **三层计算成本透明台账**：

| 成本层 | 记录数 | 优化评价次数 | 独立 OOS 评价次数 | 物理总评价次数 |
|---|---:|---:|---:|---:|
| Layer 1：`OR-v7` 增量全新运行（`fresh_or_v7`） | 1,920 | 1,012,000 | 3,323,000 | 4,335,000 |
| Layer 2a：原样保留的未受影响 `OR-v6` 运行（`retained_or_v6`） | 5,080 | 2,708,000 | 5,129,000 | 7,837,000 |
| **Layer 2b：`OR-v7` 规范主矩阵（7,000 独立运行 + 160 零成本派生）** | **7,160** | **3,720,000** | **8,452,000** | **12,172,000** |
| Layer 3：跨版本累计（`OR-v6` 全量 12,215,000 + `OR-v7` 增量 4,335,000） | — | 4,732,000 | 11,818,000 | 16,550,000 |

### 3.3 两项深度取证审计与 C1/C2 真实运行影响

1. **5,400 次合成单跑最大 `hv_ratio` 全量审计**：全部 10 个测试题、5,400 次独立运行中 **`0` 例超过 `100.00%`**（全局单跑最大 `1.000000`；`HD-Spectral-30` 最大 `0.985091`、`HD-Spectral-30-Permuted` 最大 `0.953082`）。
2. **`BoTorch-qLogNEHVI` 回退率全量审计**：全部 720 次运行（600 合成 + 60 急诊 + 60 微电网）共记录 `349,540` 次原生 `qLogNEHVI` 采集优化调用，解析回退次数为 **`0`（回退率 `0.0000%`）**。
3. **C1/C2 修复的真实生产影响**：在 1,920 组全新运行中，与 `OR-v6` 逐运行对比共有 **`328` 组推荐数变化、`369` 组 HV 变化**（`max_abs_hv_diff = 0.171454`）。影响最显著的是存在下垂钳位平局与按需返回探索的 **`Microgrid-BESS-24`**：`N=500` 严格 HV 由 `0.00502` 跃升至 **`0.00815`（`+62.4%`）**、$\mathrm{CVR}_{5\%}$ 由 `53.50%` 骤降至 **`30.17%`（全场 10 方法最低）**，使微电网三预算严格 HV 实现严格单调增长（`0.00734 → 0.00815 → 0.01144`）！

---

## 4. 四版本纵向结果对照（描述性演变，`71b49b0 → OR-v5 → OR-v6 → OR-v7`）

数据由 [compare_revisions_or_v7.py](paper/or_v7_20261127/compare_revisions_or_v7.py) 直接从磁盘各版本 `merged/` 汇总动态计算（不含任何手工录入）：

| 指标 | `OR-v4` (`71b49b0`) | `OR-v5` (`8410fd2`) | `OR-v6` (`0acef13`) | **`OR-v7`（本轮定稿）** |
|---|---:|---:|---:|---:|
| 合成 10 题 `S-HetMOO` HV ($N=500$) | 93.28% | 92.26% | 91.43% | **91.46%** |
| 合成 10 题 `S-HetMOO` CVR ($N=500$) | 1.68% | 1.60% | 1.90% | **1.74%** |
| 合成 10 题 `S-HetMOO` HV ($N=800$) | 94.62% | 94.63% | 93.60% | **93.61%** |
| 合成 10 题 `S-HetMOO` CVR ($N=800$) | 1.36% | 1.58% | 1.13% | **1.09%** |
| 合成 10 题 `S-HetMOO` $\log\sigma_3^2$ RMSE ($N=800$) | 0.600 | 0.615 | 0.605 | **0.605** |
| 合成 10 题 `Pooled-S-MOO` HV / CVR ($N=800$) | 90.94% / 5.73% | 90.45% / 4.54% | 88.60% / 4.59% | **88.57% / 4.62%** |
| `ED-Staff-24` `S-HetMOO` 严格 HV / CVR ($N=500$) | 0.5212 / 24.29% | 0.4167 / 31.99% | 0.5327 / 23.02% | **0.5327 / 23.02%** |
| `ED-Staff-24` `S-HetMOO` 严格 HV / CVR ($N=800$) | 0.6176 / 14.84% | 0.4983 / 21.54% | 0.5707 / 25.87% | **0.5707 / 25.87%** |
| `ED-Staff-24` `Pooled-S-MOO` 严格 HV ($N=800$) | 0.6007 | 0.6094 | 0.4746 | **0.4746** |
| `Microgrid-BESS-24` `S-HetMOO` 严格 HV / CVR ($N=500$) | 0.00688 / 60.63% | 0.00935 / 60.75% | 0.00502 / 53.50% | **0.00815 / 30.17%** |
| `Microgrid-BESS-24` `S-HetMOO` 严格 HV / CVR ($N=800$) | 0.01228 / 21.97% | 0.01103 / 42.53% | 0.01237 / 31.37% | **0.01144 / 31.03%** |
| `Microgrid-BESS-24` `Pooled-S-MOO` 严格 HV ($N=800$) | 0.01348 | 0.01283 | 0.01720 | **0.01496** |

> 注：上述四版本因各轮修复范围与外部基线升级不同，仅作描述性纵向轨迹追溯；所有科学结论与统计检验均严格以 `OR-v7` 同一版本内的配对数据为准（例如 `OR-v7` 合成 $N=800$ 对 `Pooled-S-MOO` 为 7/9 异方差题 Holm 显著胜、0 败、另 2 题 raw $p\le 0.0328$；`Microgrid-BESS-24` $N=800$ 对 5/6 外部基线 raw $p\le 0.0437$，九路 Holm 调整后 $p\in[0.0953, 0.2229]$，文中已严格区分 raw 与 Holm $p$ 值，无任何过度泛化）。

---

## 5. 形式化证明校验、文献逐篇勘误与 11 项发表级文稿质检

1. **Lean 4.36.0 机械化定理证明（[S_HetMOO_Proofs.lean](paper/or_v7_20261127/S_HetMOO_Proofs.lean)）**：零 `sorry`、仅依赖核心公理 `[propext, Classical.choice, Quot.sound]`，通过编译并证明 6 项核心代数/不等式命题（全 UK 秩-1 Sherman–Morrison 恒等式、Post-Pooling Total-SSE 精确守恒、Cauchy–Schwarz/AM-GM 混合方差上界、单边保守防线单调性、机会裕度误差分解、凸池化有界性）。
2. **SymPy 1.14.0 符号与高精度数值校验（[verify_symbolic_proofs.py](paper/or_v7_20261127/verify_symbolic_proofs.py) / [SYMBOLIC_PROOF_AUDIT.json](paper/or_v7_20261127/SYMBOLIC_PROOF_AUDIT.json)）**：符号残差均为 `"0"`，全 UK LOO 矩阵误差 `9.38e-13`、秩-1 矩阵误差 `5.55e-17`，50 位高精度验证 trigamma 递推、`phi(2)/phi(3) = 2` 与受约束最优 `r_0^* = 3`。
3. **参考文献逐篇联网核实与 4 处实质勘误（[bibliography_or_v7.tex](paper/or_v7_20261127/bibliography_or_v7.tex)）**：
   - `ChenZhou2017`：修正为 *European Journal of Operational Research*, 262(2), 575–585；
   - `Applegate2020`：修正标题为 `"tractable approximations via SCORE"`；
   - `Hunter2019`：修正为 *ACM TOMACS*, 29(1), Article 7, 7:1–7:36；
   - 同步精确核准 `Cooper2020`、`Zheng2022`、`Zheng2019`、`Daulton2022`、`Eriksson2021`、`Wan2021` 完整篇名与 PMLR 卷号；全部引文与参考文献目录实现 100% 双向双射（0 漏引、0 悬空）。
4. **对比算法保真与诚实命名更正（EC Table C.2）**：
   - 更正 VEPM 展写为 *Variance Estimation Parametric Model*；
   - 将原 `SK-MOO-MOCBA` 更名为准确反映实现的 **`SK-EHVI-Rep`**，将 `POSLS-KG (Fixed)` 更名为 **`POSLS-KG (VEPM)`**；
   - 如实披露各基线核函数（BoTorch 默认 ARD RBF vs Matérn-5/2）、各自原生初始设计规则（删除“相同初始设计预算”的不准确表述）、`hetGP-cParEGO` 边界加权 Woodbury 启发式（非 IMSPE 前瞻）、`HD-Spectral-30` 公共确定性近似参考前沿以及跨异构集群节点的描述性运行时间口径。
5. **11 项文稿质检与 *Operations Research* 规范达标**：
   - **符号 1-对-1 严格双射、公式与简称全量清单**：[Symbol_Formula_Acronym_Audit_ORv7_20261127.md](Symbol_Formula_Acronym_Audit_ORv7_20261127.md) 登记 55 组核心符号（0 冲突，彻底清除 $\xi, A, \mathcal{F}, B, V, \tau, \gamma, \theta, \psi, \omega$ 历史冲突并将全表 $|A|$ 统一为 $|\widehat{\mathcal{P}}|$）、27 条展示公式（引言 0 公式）、52 个专业简称（主文首次出现 100% 精准给出全称）。
   - **OR 格式硬红线**：主文 Abstract 仅 **192 词**（$\le 200$ 词、纯文本零公式）、引言 **0 公式**、补充 `Area of review` / `Subject classifications` / `Keywords` / `Code and data availability`；主文 **32 页（不含参考文献 29 页 $\le 30$ 页）**，电子补充材料 **29 页（$\le$ 主文不含参考文献页数）**。
   - **自动化与反向自测审计**：[verify_or_v7_manuscript.py](paper/or_v7_20261127/verify_or_v7_manuscript.py)（含 `--self-test` 8 项正反测试）以 **0 问题** 通过（0 内部工程词/版本标签、0 未定义引用/引文、0 超过 10pt 的 Overfull hbox），且主文与 EC 关键页已渲染 PNG 并逐页目检确认版式清晰无遮挡、跨文档表格编号（EC Table A.1 / C.1 / C.2 / C.13 / C.16–C.17）100% 精确对齐。
