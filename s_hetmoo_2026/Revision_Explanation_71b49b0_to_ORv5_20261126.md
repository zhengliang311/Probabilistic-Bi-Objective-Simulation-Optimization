# `71b49b0` → `OR-v5` 逐项修改记录、科学依据与三版本全量对照报告

- **修订日期**：2026-11-26  
- **审阅基线**：`71b49b066d0a92a41d05aafb23b85ed8a0ebbb00`（前代对比：`7cf4bf9`，历史基线：`b168265abf536b7ad8da95813082f87592d0c625`）  
- **独立审阅与分阶段方案依据**：[Review_71b49b0_20261126.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_71b49b0_20261126/Review_71b49b0_20261126.md)、[Improvement_Plan_71b49b0_20261126.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_71b49b0_20261126/Improvement_Plan_71b49b0_20261126.md) 与本轮预冻结执行计划 [Research_Plan_and_Pipeline_ORv5_20261126.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/Research_Plan_and_Pipeline_ORv5_20261126.md)  
- **全量合并验收凭证**：[MERGE_SUMMARY.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v5_20261126/merged/MERGE_SUMMARY.json)（**6,440 / 6,440 条记录完整闭环**：`1,960` 条 OR-v5 全新运行 + `4,320` 条逐位未受影响基线/`R1-ZeroRep` 复用 + `160` 条等价派生；`0` 损坏、`0` 孤儿、`0` 冲突、`322` 个独立 20 种子单元）  
- **最新定稿交付物**：
  - 主文 PDF（29 页）：[S_HetMOO_Operations_Research_Manuscript.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v5_20261126/S_HetMOO_Operations_Research_Manuscript.pdf)
  - 电子补充材料 PDF（28 页）：[S_HetMOO_Electronic_Companion.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v5_20261126/S_HetMOO_Electronic_Companion.pdf)
  - 程序化核验回执：[verification_receipt.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v5_20261126/verification_receipt.json)（**0 issues**，`10/10` 实解析 `Table A.1` 与源码一致、`35/35` 直接 CSV-正文逐数核对、`57/57` 引文闭合、`0` 违禁夸大词）

---

## 一、阶段一：历史记录澄清与证据边界更正（不补写历史、不追认先导）

按独立审阅意见，完整保留 `b168265`、`7cf4bf9`、`71b49b0` 及其历史目录原状，并澄清以下 5 项证据边界：
1. **`71b49b0` 先导记录边界**：`results_or_v4_pilot_20261124/pilot_gate_results.json` 实际为 `108` 条开发期预检查（`9` 问题 × `3` 方法 × `4` 种子 `9001–9004`，合成仅 `N=300`、工程 `N=500`、不含 `7cf4bf9` 对照），不等价于原蓝图 8 种子全标准门控；本轮明确降级记录，**未**事后补跑追认。
2. **`6,440` 条归并账目精确拆分**：`1,960` 条 OR-v5 全新运行（优化评价 `1,032,000` 次 + 实测 OOS 评价 `4,346,000` 次 = `5,378,000` 次物理响应）+ `4,320` 条源自 `b168265` 档案的未改动基线/`R1-ZeroRep` 复用记录（优化 `2,304,000` 次 + OOS `5,405,000` 次）+ `160` 条零新增仿真成本的等价派生记录 = `6,440` 条总记录，对应 **`322` 个独立 20 种子记录单元**（展示表 `323` 行为 `ED-Staff-24`, `N=500`, `γ=0.72` 跨主表与阈值表复显）。
3. **历史口径勘误**：`71b49b0` 中 `ED-Staff-24` ($N=800$) `GaussPlugin-S-HetMOO` 严格均值 HV（`0.6203`）高于 `S-HetMOO`（`0.6176`），已更正旧文档“全场第一”表述；`test_s_hetmoo.py` 烟雾预算由 `180` 调至 `240` 已留档；明确同种子修正重跑不等于全新独立外部确认集。
4. **图形覆盖核查范围**：通过零新增仿真脚本 [audit_figure_coverage.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/or_v5_20261126/audit_figure_coverage.py) 输出精确覆盖表 [figure_coverage_audit.csv](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v5_20261126/merged/publication_details/figure_coverage_audit.csv)（详见第四节）。
5. **程序化验证透明化**：新建 [verify_or_v5_manuscript.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v5_20261126/verify_or_v5_manuscript.py)，直接解析 `ec_appendix_a_algorithms.tex` 的 `Table A.1` 并直接读取合并 CSV/JSON 核对正文全部 35 项核心数值，明确限定其检查边界（不宣称脚本自动证明理论正确性）。

---

## 二、阶段二：两项已确认代码缺陷修复与真实生产路径回归测试

两项修复均在查看任何修复后实验结果之前预先冻结：

| 编号 | 源码定位 | `71b49b0` 确认缺陷 | `OR-v5` 最小精确修复 | 真实路径验证证据 |
|---|---|---|---|---|
| **F1** | [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L1126-L1139) | `fit(rescreen=False)` 先调 `_fit_mean_models`、再调 `_fit_log_variances`，未随后刷新均值模型 `noise_diag`，导致 `acquisition.py:496` 的秩一复制评分两端（`d_old` vs `d_new`）混用更新前后的两套方差状态。 | 保留 Pass 1 长度同步与 Pass 2 方差更新，将 Pass 3 `self._fit_mean_models(X, n_arr, Y, rescreen=False)` 改为**无条件执行**（固定均值列支持与 `(tau2, ls)`，仅刷新 GLS/Cholesky/`noise_diag`；与 `R1ZeroRepSurrogate` L645 一致）。 | `test_or_v5_fit_nonrescreen_synchronizes_noise_diag_and_rank1` 验证真实方差变化后三通道 `noise_diag` 误差 `< 1e-14`，生产秩一缩减量与冻结参数直接 Cholesky 重求逆误差 `< 1e-13`。 |
| **F2** | [optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L388-L515) | `mid_rescreen_step = n_stage3 // 2` 被嵌套在 `(s3_step + 1) % 4 == 0` 内部且在返回探索分支被 `continue` 跳过，导致 `N=300`（步 15）、`N=500`（步 25）及返回探索命中中点时跳过重筛。 | 在 `s3_step` 顶部统一计算 `do_mid_rescreen = (s3_step + 1 == mid_rescreen_step)`，并在返回探索分支与常规确认分支外层条件中均无条件触发；末步仍固定 `rescreen=False`。 | `test_or_v5_stage3_midpoint_triggers_all_budgets_and_branches` 确定性拦截 `fit()`，验证 `N=300`（步 15）、`N=500`（步 25）与强制返回探索分支均精确触发 1 次中点重筛且末步为 `False`。 |

同时重构并新增全部 7 项生产路径测试于 [test_s_hetmoo.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/test_s_hetmoo.py#L385-L742)：
- 非平凡池化分支（显式断言 `0 < shrinkage_rho < 1` 且未触及截断）的总 SSE 守恒 + 零 SSE 确定性通道正 floor 单独验证；
- 固定 `(X_r, Y_r, X_s, Y_s)` 数组后仅扰动 `Y_r` 的函数级输入隔离测试；
- 真实拦截 `opt._certified_feasibility(tau_e)` 传入 `predict_log_chance_feasibility` 的工作方差与单边 `max` 修正测试（若改回 `(1-w)^2` 必定失败）；
- `R1-ZeroRep-S-HetMOO` 零调用 `StructuredHetSurrogate.fit()` 与逐位可复现回归测试。
- **双环境实测回执**：本机 Python 3.13 **`42 passed in 203.55s`**；HPC 生产环境（`scheduleurm` 任务 `t39137` 于 `node007`）**`42 passed in 174.73s`**。

---

## 三、阶段三与阶段六：理论精确化、术语校准与对标 Tan/OR 顶刊重构

1. **三层理论边界清晰分层**（[main_sec1_to_4.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v5_20261126/main_sec1_to_4.tex) 与 [ec_appendix_b_proofs.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v5_20261126/ec_appendix_b_proofs.tex) Section B.5）：
   - 精确区分**精确代数/条件恒等式**（注明总 SSE > 0 与未截断前提）、**固定样本与辅助参考分析**（删除 EC Prop. B.4 未证明的 `max` 收敛断言；将稀疏对数方差浓度定理明确标注为辅助 Lasso 参考，采用独立符号 $\hat\gamma^{\mathrm{Lasso}}$ 并补齐 $\sup_{x\in\Xcal}\|h(x)\|_\infty\le B$；明确 $r_0^\star=3$ 依赖最小锚点覆盖约束）以及**自适应有限预算工作规则**；彻底删除“软件测试证明理论”与“在软件中恒等成立”表述。
2. **模型与术语严格名实相符**：
   - 撤回 `distribution-free / conformal` → `empirical standardized-residual tail calibration`；撤回 `right-censored` → `low-weight neutral-scale treatment of zero-variation ties`；撤回 `caps worst-case risk` / `certified safe` → `observed worst-run maximum` / `screened recommendations`；明确 GP 与 stochastic kriging 属于同一高斯随机场体系；明确因子分解工作后验与 7 点 Gauss–Hermite 数值求积；正方差理论限定至随机通道（急诊工资 $\sigma_1(x)\equiv 0$ 单独注明数值正则 floor）；广义分位数兼容物理钳位原子；
   - 如实描述外部基线为统一有限预算适配实现、急诊为文献启发非平稳排队仿真、微电网为 CAISO 2024 数据驱动仿真（区分原始量、派生碳强度、插值、合成储能/EV/终端 SOC 代理与 183 留出日重抽样扰动生成的 1,000 OOS 情景）；
   - 将 `Phase-0 Historical Audit` 移出投稿版电子补充材料 EC Appendix C，保持 EC C 纯粹承载科学规格与完整实验表（`Tables C.1–C.16`）；Algorithm A.4 补全统一中点重筛、单例准入与精确联合回退公式 `argmin((k_i/n_i) - 1e-3 * log P_hyb)`。
3. **对标 Tan Word 原稿与近邻 OR 顶刊结构**：遵循 Tan `Draft_1017-Bao.docx` 的清晰六节主线与克制学术用词，将第 1.2 节精炼为 3 项核心贡献，借鉴 Ankenman et al. (2010) 先已知参数后未知参数估计的递进结构、Salemi et al. (2019) 与 Osorio & Bierlaire (2013) 的有限预算实证叙事。

---

## 四、阶段四与阶段五：490 超细并行分片复算、图形覆盖核查与三版本全量对照

### 4.1 HPC 超高并行执行与零冲突 `gpu2` 归并
- **集群执行**：将 `1,960` 受影响运行拆分为 **`490` 个超细并行分片**（每片 `4` 项、`4` worker、`4` CPU、数值库单线程，项目 `S-HetMOO-ORv5-20261126`），先跑 4 片正式前序（Wave 0 技术门控 4/4 通过）再释放其余 486 片，跨 `node001..node007` 全部 7 节点最高并行 `564` CPU worker 完结；唯一因瞬时 SSH 波动未启动的 `t39296`（`launch_ack_uncertain: true`、0 磁盘文件、0 进程）经核查取消并按原身份重交为 `t39672` 完成。最终 **`490/490` 片 0 故障**。
- **`gpu2` 归并（`t39703`）**：精确验证 `6,440/6,440` 记录（`0` 损坏、`0` 孤儿、`0` 冲突）、`160/160` 派生跨表一致，仅拉取 `1.79 MB` 紧凑汇总包至本机（`0` 个原始 `.jsonl`）。
- **零新增仿真图形覆盖核查（[figure_coverage_audit.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v5_20261126/merged/publication_details/figure_coverage_audit.json)）**：
  - `ED-Staff-24`：全部 9 方法 × 3 预算 **0 缺失、0 省略**（`Fig. 4` 为 100% 全覆盖 + 方案级可靠性 CDF）。
  - `Microgrid-BESS-24`：复用档案中 `hetGP-cParEGO` 与 `POSLS-KG (Fixed)` 共 120 条缺少逐点数组，经 `oos_f12_feas` 恢复 16 条，在 `N=800`（`Fig. 5`）上 `S-HetMOO / Pooled / GaussPlugin / R1 / BoTorch / SAASBO / MORBO-c` 均为 **100% 完整覆盖**，仅 `POSLS-KG`（`4/5` 可行运行，缺 seed `7016`）与 `hetGP`（`1/4` 可行运行，缺 seeds `7006,7011,7016`）存在部分省略；已在 `Fig. 5` 图例、图内注释框与图注中精确标注，且 Panel (b) 明确标为 20 次宏重复的 `Run-Mean Holdout Reliability CDF`。

### 4.2 三版本全量纵向对照（`7cf4bf9` vs. `71b49b0` vs. `OR-v5`，客观全量呈现）

#### （a）十个合成基准三预算均值（`S-HetMOO`，20 配对种子）

| 预算 | `7cf4bf9` (HV / CVR / RMSE) | `71b49b0` (HV / CVR / RMSE) | **`OR-v5` (HV / CVR / RMSE)** | `OR-v5` 8 方法中 CVR 排名 |
|---|---:|---:|---:|---|
| $N=300$ | 92.23% / 5.46% / 0.896 | 90.42% / 2.73% / 0.959 | **91.01% / 2.48% / 0.903** | **第 1 最低**（优于 `R1` 2.97%） |
| $N=500$ | 94.33% / 3.80% / 0.685 | 93.28% / 1.68% / 0.729 | **92.26% / 1.60% / 0.697** | **第 1 最低**（优于 `R1` 3.69%） |
| $N=800$ | 95.89% / 2.55% / 0.600 | 94.62% / 1.36% / 0.600 | **94.62% / 1.58% / 0.615** | **第 1 最低**（较 `BoTorch`/`SAASBO` 低 **6.0×**） |

> 在 $N=800$，**`OR-v5` 对 `Pooled-S-MOO` 的 Holm 显著胜项由 `71b49b0` 的 7/9 提升至 8/9（0 败项）**，十题均值 HV 领先 `+4.17 pp`（`94.62%` vs. `90.45%`），`Homo-Null-20` 20 次运行实测 CVR 为 **`0.00%`**（RMSE `0.083`，Holm $p=0.6976$）；对 `BoTorch` 为 4 胜 1 负（仅负于置乱对照）、对 `SAASBO` 为 3 胜 2 负 5 不显著；对 `R1-ZeroRep` 为 0 胜 5 负（HV `94.62%` vs. `95.93%`）但全三预算 CVR 更低。

#### （b）两个 24 维运营仿真器三版本对照（`S-HetMOO`，严格 5% OOS 口径）

| 运营案例（预算） | `7cf4bf9` (Strict HV / CVR5 / AllF / mMax / wMax / $|A|$) | `71b49b0` | **`OR-v5`（修复 F1+F2 后真实结果）** | 客观解读 |
|---|---|---|---|---|
| **ED-Staff-24 ($N=300$)** | 0.3451±0.2476 / 45.18% / 10.0% / 9.70% / 35.60% / 5.15 | 0.3862±0.2120 / 36.19% / 30.0% / 7.90% / 15.10% / 8.00 | **0.3949±0.2002 / 34.68% / 30.0% / 7.44% / 13.80% / 7.90** | 全部 9 方法中严格 HV 最高、观测最坏违约最低 |
| **ED-Staff-24 ($N=500$)** | 0.5409±0.1343 / 27.77% / 15.0% / 8.09% / 20.00% / 7.15 | 0.5212±0.1837 / 24.29% / 35.0% / 6.11% / 12.00% / 9.60 | **0.4167±0.2311 / 31.99% / 25.0% / 6.14% / 12.50% / 6.65** | 如实披露：修复后 HV 低于 `Pooled` (`0.4918`, $p=1.0$) 与 `R1` (`0.4975`, $p=1.0$)，仍胜全部 5 外部适配基线 |
| **ED-Staff-24 ($N=800$)** | 0.6000±0.1800 / 24.93% / 20.0% / 9.07% / 38.30% / 11.50 | 0.6176±0.1060 / 14.84% / 55.0% / 4.94% / 10.30% / 10.10 | **0.4983±0.2268 / 21.54% / 35.0% / 5.93% / 11.90% / 9.05** | 如实披露：修复后 HV 下降（`Pooled 0.6094` $p=0.115$、`R1 0.6060` $p=0.537$、`SAASBO 0.5582` $p=1.0$ 均不显著），但 `mMax 5.93%` 优于全部主对照、`wMax 11.90%` 比 `R1` (`33.70%`) 低 **2.8×**、OOS 审计比 `R1` 省 **50.9%**、比 `Pooled` 省 **57.1%** |
| **Microgrid-BESS-24 ($N=300$)** | 0.00207±0.00478 / 76.67% / 20.0% / 11.03% / 21.70% / 1.45 | 0.00800±0.00989 / 49.43% / 45.0% / 9.01% / 23.50% / 5.05 | **0.00846±0.00862 / 35.00% / 60.0% / 6.03% / 18.70% / 4.25** | 全部 9 方法中 `mMax` 与 `wMax` 最低，胜全部 5 外部适配基线 |
| **Microgrid-BESS-24 ($N=500$)** | 0.00880±0.00919 / 43.33% / 55.0% / 6.79% / 18.80% / 1.45 | 0.00688±0.01012 / 60.63% / 30.0% / 9.85% / 20.00% / 14.90 | **0.00935±0.01111 / 60.75% / 25.0% / 10.99% / 21.40% / 4.25** | 恢复单调 HV 增长（超越 `Pooled 0.00884` 与全部 5 外部基线），如实披露高 `CVR5 60.75%` |
| **Microgrid-BESS-24 ($N=800$)** | 0.01329±0.01045 / 22.50% / 70.0% / 3.28% / 8.80% / 1.45 | 0.01228±0.01215 / 21.97% / 70.0% / 5.11% / 20.80% / 22.30 | **0.01103±0.01112 / 42.53% / 45.0% / 8.78% / 20.80% / 16.50** | 胜全部 5 外部基线（显著胜 `hetGP` $p=0.019$、`POSLS-KG` $p=0.033$）与 `GaussPlugin` (`+34%`)；如实披露下垂钳位下 `R1` (`0.01604`, $p=0.865$) 与 `Pooled` (`0.01283`, $p=1.0$) HV/CVR 更佳但 OOS 审计高 **1.7×–2.2×** |

#### （c）机制消融三版本对照（$N=500$，HV / CVR / $\log\sigma_3^2$ RMSE）

| 基准 | 变体 | `7cf4bf9` | `71b49b0` | **`OR-v5`** |
|---|---|---:|---:|---:|
| `HD-Nonlin-20` | `Full S-HetMOO` | 95.87% / 1.76% / 0.726 | 94.90% / 3.38% / 0.848 | **94.41% / 2.66% / 0.823** |
| `HD-Nonlin-20` | `NoHet (Pooled)` | 91.55% / 2.56% / 1.492 | 91.37% / 2.82% / 1.477 | **91.54% / 2.16% / 1.447** |
| `HD-Nonlin-20` | `NoRep-NoOCBA` | 92.97% / 0.47% / 1.084 | 93.27% / 16.57% / 1.335 | **92.98% / 19.77% / 1.444** |
| `HD-Skewed-20` | `Full S-HetMOO` | 91.65% / 13.10% / 0.967 | 92.03% / 2.28% / 1.046 | **92.34% / 0.72% / 0.820** |
| `HD-Skewed-20` | `NoHet (Pooled)` | 86.00% / 5.77% / 1.361 | 84.23% / 2.23% / 1.423 | **85.70% / 1.99% / 1.402** |
| `HD-Skewed-20` | `NoRep-NoOCBA` | 90.36% / 0.00% / 1.081 | 91.66% / 12.97% / 1.213 | **90.96% / 21.96% / 1.406** |
| `HD-Skewed-20` | `NoTailCal (Gauss)` | 92.27% / 15.64% / 1.033 | 91.30% / 4.22% / 0.983 | **92.99% / 3.10% / 0.968** |
| `HD-Spectral-30` | `Full S-HetMOO` | 97.25% / 1.15% / 0.832 | 98.33% / 0.51% / 1.028 | **97.79% / 1.15% / 0.902** |
| `HD-Spectral-30` | `NoHet (Pooled)` | 93.82% / 8.74% / 1.502 | 92.42% / 6.08% / 1.700 | **93.65% / 5.35% / 1.585** |
| `HD-Spectral-30` | `NoSpectralPrior (Box)` | 82.59% / 5.38% / 1.236 | 81.00% / 4.90% / 1.412 | **81.36% / 6.01% / 1.346** |

> 完整三版本原始对比表亦保存于 [longitudinal_comparison_3revs.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v5_20261126/merged/publication_details/longitudinal_comparison_3revs.md)。

---

## 五、端到端完整复现命令

```bash
# 1. 运行全部 42 项单元测试（含 7 项 OR-v5 真实路径回归）
pytest -v s_hetmoo/test_s_hetmoo.py s_hetmoo/test_mean_gp_conditioning.py \
          engineering_cases/test_ed_queue.py baselines/test_output_coordinates.py \
          phase0_tan_errata/test_phase0_errata.py

# 2. 生成冻结 OR-v5 清单（490 超细并行分片 / 1,960 新运行）与源码包 SHA-256
python -u -m cluster.or_v5_20261126.build_or_v5_manifests
python -u -m cluster.or_v5_20261126.submit_or_v5_hpc
python -u -m cluster.or_v5_20261126.pack_and_deploy

# 3. 集群 490/490 分片完成后，在 gpu2 执行零冲突归并、覆盖核查、制表与 5 图绘制
bash cluster/or_v5_20261126/collect_analyze_or_v5.sh

# 4. 本地生成三版本纵向对照、编译双 PDF 并执行程序化核验
python paper/or_v5_20261126/compare_three_revisions.py
cd paper/or_v5_20261126
for doc in S_HetMOO_Operations_Research_Manuscript S_HetMOO_Electronic_Companion; do
    pdflatex -interaction=nonstopmode -halt-on-error "$doc.tex"
    pdflatex -interaction=nonstopmode -halt-on-error "$doc.tex"
    pdflatex -interaction=nonstopmode -halt-on-error "$doc.tex"
done
python verify_or_v5_manuscript.py
```
