# OR-v5 科学改进研究方案与分阶段执行管线（基于 `71b49b0` 独立审阅）

- **制定日期**：2026-11-26  
- **基线提交**：`71b49b066d0a92a41d05aafb23b85ed8a0ebbb00`（前代对比：`7cf4bf9`，历史基线：`b168265abf536b7ad8da95813082f87592d0c625`）  
- **审阅依据**：[Review_71b49b0_20261126.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_71b49b0_20261126/Review_71b49b0_20261126.md) 与 [Improvement_Plan_71b49b0_20261126.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_71b49b0_20261126/Improvement_Plan_71b49b0_20261126.md)  
- **工作目录隔离**：完整保留 `b168265`、`7cf4bf9`、`71b49b0` 及全部历史结果与稿件不动；本轮新增资产严格置于独立目录 `cluster/or_v5_20261126/`、`results_or_v5_20261126/`、`paper/or_v5_20261126/`。

---

## 零、铁律与停止准则（零容忍科研规范）

1. **所有代码与机制决定在查看修复后任何数值表现前预先冻结**，绝不事后比较多种实现择优。
2. **禁止新增问题族、禁止更换或筛选种子、禁止超参数调优网格、禁止事后截断返回集或更改评价口径**。
3. **不重跑代码路径逐位未变的外部基线与独立对照**（5 个外部基线 + `R1-ZeroRep-S-HetMOO` 合计 `4,320` 条记录严格复用，并通过显式轨迹不变回归测试验证 `R1-ZeroRep` 未受任何影响）。
4. **停止原则**：当且仅当两项已确认代码状态/触发缺陷修复完毕、真实路径回归测试全部通过、有界 `1,960` 运行完整无缺且零冲突归并、图形覆盖查清、理论对象与正文修辞全部收回到真实证据边界时收束；**绝不**把“胜过 R1 / 全部指标变好 / 消除所有局部反例”作为停止条件。若修复后某指标变差，如实报告。

---

## 一、阶段一：基线保存与历史证据边界澄清

### 1.1 历史记录核对与证据澄清（不补写历史、不追认先导）
1. **`71b49b0` 先导记录（`results_or_v4_pilot_20261124/pilot_gate_results.json`）**：
   - 实际内容为 **108 条记录**（`9` 问题 × `3` 方法 `S-HetMOO / Pooled-S-MOO / R1-ZeroRep-S-HetMOO` × `4` 种子 `9001–9004`；其中 7 个合成题仅跑 `N=300`，2 个工程题跑 `N=500`，未包含 `7cf4bf9` 方法臂）。
   - 该文件属于开发期轻量预检查，**不构成**原 `Review_7cf4bf9_and_OR_Breakthrough_Plan_20261124.md` 中“8 种子 + 合成 `N=300/500` + 含 `7cf4bf9` 对照”的完整蓝图门控。本轮明确更正口径，且**绝不**在事后补跑该先导以追认为先验验证。
2. **`6,440` 条归并总账的精确构成**：
   - `1,960` 条受影响方法族全新运行（计划优化评价总量 `1,032,000` 次）
   - `+ 4,320` 条逐位未受影响复用记录（计划优化评价总量 `2,304,000` 次，来自 `b168265` 合并基线档案：5 个外部基线 + `R1-ZeroRep-S-HetMOO`）
   - `+ 160` 条零新增物理仿真成本的等价派生记录（由当轮 `S-HetMOO` 与 `Pooled-S-MOO` 新结果按精确身份映射重建）
   - `= 6,440` 条归并总记录，对应 **`322` 个独立 20 种子记录单元**；展示表的 `323` 行包含 1 项跨表复显（`ED-Staff-24`, `N=500`, `γ=0.72` 同时出现于主工程表与阈值敏感性表）。
   - 独立 OOS 评价次数随推荐前沿规模动态产生，与固定优化评价预算分列核算（`71b49b0` 批次新增 OOS 评价 `5,168,000` 次，不假定 `OR-v5` 修复后仍精确等于该数值）。
3. **历史描述勘误登记**：
   - `ED-Staff-24` ($N=800$) 在 `71b49b0` 中 `GaussPlugin-S-HetMOO` 严格平均 HV 为 `0.6203`，高于 `S-HetMOO` 的 `0.6176`；旧 README 与修订说明中“三预算全场第一”表述不准确，应以实际比较集合（优于 `Pooled-S-MOO`、`R1-ZeroRep-S-HetMOO` 及全部 5 个适配外部基线）为准。
   - `test_s_hetmoo.py` 烟雾测试预算在 `71b49b0` 中由 `180` 改为 `240`（因 `m_pe` 有界核调整为 `[14, 22]`，需覆盖足够 Stage-2/3 步数），本轮明确留档。
   - 旧脚本 `audit_or_v4_manuscript.py` 仅校验硬编码 10 项参数、摘要词数/公式、引文键闭合、纵表与已有日志，不解析 `Table A.1` 或 CSV 正文数值；本轮新增真正的源码-表格-CSV-正文程序化核验脚本并输出独立回执。

### 1.2 阶段一验收标准
- 历史目录与提交原封不动；本方案文档明确记录上述所有证据边界与预冻结选择。

---

## 二、阶段二：两项已确认代码缺陷的最小精确修复与真实路径测试

### 2.1 预冻结代码修复清单（在查看任何修复后指标前锁定）
1. **修复 F1（核心生产路径缺陷）：普通 `fit(rescreen=False)` 后的均值噪声矩阵 `D` 与方差场同步**
   - **定位**：`s_hetmoo/surrogate.py` `StructuredHetSurrogate.fit()`（原 L1127–1133）。
   - **根因**：`rescreen=False` 时先调 `_fit_mean_models`、再调 `_fit_log_variances`，未随后刷新均值模型，导致 `mean_models[k].noise_diag` 滞后于更新后的 `predict_sigma2(X)`；`acquisition.py:496` 调用 `rank1_replicate_var_reduction` 时 `d_old`（旧方差）与 `d_new`（新方差）来自两个不同方差状态，违背秩一更新冻结方差的前提。
   - **最小精确修改**：保留 Pass 1 `_fit_mean_models(..., rescreen=rescreen)`（保持 `len(mm_k.y_train) == len(X)`）与 Pass 2 `_fit_log_variances(..., rescreen=rescreen)`，将 Pass 3 `self._fit_mean_models(X, n_arr, Y, rescreen=False)` 改为**无条件执行**（与 `R1ZeroRepSurrogate.fit()` L645 保持一致）。不新增特征筛选或超参数网格搜索；保留 `_fit_mean_models(..., rescreen=False)` 既有的活动组坐标排序，并在主文/EC 中准确表述为“固定均值特征列支持与核超参数 `(tau2, ls)`”。
2. **修复 F2（预冻结统一行为）：Stage-3 中点重筛在所有标准预算与返回探索分支统一触发**
   - **定位**：`s_hetmoo/optimizer.py` Stage-3 循环（原 L387–510）。
   - **根因**：`mid_rescreen_step = n_stage3 // 2`（当 `n_stage3 >= 16`）在 `N=300`（`15`）与 `N=500`（`25`）时因不是 `4` 的倍数而被外层 `if` 跳过；在返回探索分支执行 `continue` 时同样被跳过。
   - **最小精确修改**：在每步 `s3_step` 顶部统一计算 `do_mid_rescreen = (s3_step + 1 == mid_rescreen_step)`；在返回探索分支中调用 `self.surrogate.fit(rescreen=do_mid_rescreen)`；在常规确认分支外层条件加入 `do_mid_rescreen or ...`。
   - **保持不变项**：终端单例准入门槛（`min(gamma_term + 0.13, 0.85)`）与无干净候选时的联合回退 `argmin(emp_rate - 1e-3 * log_p_feas)` 保持原实现，并在 EC Appendix A 中逐项准确写明。

### 2.2 真实生产路径回归测试（`s_hetmoo/test_s_hetmoo.py`）
新增/重构 7 项针对性测试，每一项直接捕获对应真实失效：
1. `test_or_v5_fit_nonrescreen_synchronizes_noise_diag`：验证实际方差更新后的 `fit(rescreen=False)` 结束时，全部 3 个输出通道 `mean_models[k].noise_diag == max(predict_sigma2(X)[:, k] / n_arr, _MEAN_NOISE_FLOOR)`（绝对误差 `< 1e-14`）。
2. `test_or_v5_production_rank1_matches_explicit_refit`：沿真实 `fit(rescreen=False) -> predict_all -> rank1_replicate_var_reduction` 生产调用链验证：对所有已观测点 `delta_d <= 0`，且秩一缩减量与冻结当前 `(support, Z_train, tau2, ls, sigma2_cur)` 下直接 Cholesky 重求逆的差值 `< 1e-11`。
3. `test_or_v5_stage3_midpoint_triggers_all_budgets_and_branches`：拦截 `surrogate.fit`，确定性验证 `N=300`（步 15）、`N=500`（步 25）以及强制命中返回探索分支的中点步均确实以 `rescreen=True` 执行恰好 1 次中点重筛，且末步固定以 `rescreen=False` 结束。
4. `test_or_v5_post_pooling_sse_nontrivial_and_zero_sse_floor`：明确断言进入非平凡池化分支（`0 < shrinkage_rho < 1`）且未触及数值截断，检验总 SSE 守恒相对误差 `< 1e-10`；单独测试全零 SSE 确定性通道，验证其平滑落入正数值 floor、无 NaN/Inf。
5. `test_or_v5_s_only_input_isolation_fixed_arrays`：先固定完整 `(X_s, Y_s, X_r, Y_r)` 数组，再仅对 `Y_r` 施加扰动（不消耗额外随机数改变坐标），验证 `_singleton_only_var_directions` 输出逐位一致。
6. `test_or_v5_certified_feasibility_production_variance_and_safeguard`：拦截 `opt._certified_feasibility(tau_e)` 内部对 `surrogate.predict_log_chance_feasibility` 的真实入参 `(mu3_hyb, var_mu3_hyb, eta3_hyb)`，直接断言其等于 Cauchy–Schwarz 工作方差 `(1-w)*v_mu + w*(s2_mod/n)` 与单边 `max` 修正（若改回 `(1-w)^2` 必定失败）。
7. `test_or_v5_r1_zero_rep_bitwise_invariance`：验证 `R1ZeroRepSurrogate` 未调用 `StructuredHetSurrogate.fit()`，且在固定种子下 `noise_diag` 同步与推荐轨迹完全独立、不受 OR-v5 改动影响。

### 2.3 阶段二验收标准
- 本地与 HPC 生产 Python 环境（经 `scheduleurm` 执行）全套 `pytest` **100% 通过**，保存命令、环境与短回执。

---

## 三、阶段三：理论对象、数学边界与学术用语全面校准

逐项落实 `Review_71b49b0_20261126.md` 第 5、7、8、10、11 节全部意见：
1. **精确分层理论主张**：
   - *精确代数/条件恒等式*：后池化总 SSE 恒等式（注明总 SSE > 0 且未触截断）、冻结工作参数下的全 UK LOO 与秩一更新、`_singleton_only_var_directions` 函数级输入隔离、单边 `max` 修正的逐点不等式。
   - *固定样本参考命题*：固定计数高斯纯误差矩与 CGF、预设独立 $\mathcal{S}/\mathcal{R}$ 方向斜率零均值性质、固定权重线性组合的 Cauchy–Schwarz 参考方差界、固定 $n$ 二项否决 Chernoff 界、条件 HV 损失分解。彻底删除“在自适应软件中恒等成立”类夸大表述，并在 `Remark 1` 集中清晰界定固定样本分析与自适应执行之间的边界。
2. **修正证明漏洞与辅助分析边界**：
   - 删除 EC Prop. B.4 中未证明的 `max` 修正收敛性句子；
   - 将稀疏对数方差浓度定理明确标注为**辅助参考分析**，改用独立符号 $\hat\gamma^{\mathrm{Lasso}}$，补齐全域字典一致有界条件 $\sup_{x\in\mathcal{X}}\|h(x)\|_\infty\le B$，并与实际执行的加权 eBIC + Bayesian ridge、Kish $n_{\mathrm{eff}}$、$F$-检地板 `0.70` 清楚区分；
   - 明确 $r_0^\star=3$ 依赖于最小锚点覆盖约束（条件性结论）。
3. **术语全面去夸大、名实相符**：
   - `distribution-free / conformal` → `empirical standardized-residual tail calibration`（准确说明与 Lei et al. 2018 的联系与差异）；
   - `right-censored observations` → `low-weight neutral-scale treatment of zero within-design variation ties`；
   - `certified safe / caps worst-case risk` → `screened recommendations` / `observed worst-run maximum exceedance probability`；
   - 明确**因子分解工作后验（factorized working posterior）**与**7 点 Gauss–Hermite 数值求积**；
   - 明确正方差分析适用于随机通道，急诊工资目标为确定性通道（$\sigma_1^2=0$，采用数值正则 floor）；采用广义分位数兼容物理钳位原子分布；
   - 如实描述外部基线为统一预算下的适配实现、急诊为文献启发非平稳排队仿真、微电网为 **CAISO 2024 数据驱动仿真**（区分原始量、派生碳强度、插值、合成储能/EV 设定与 183 留出日重抽样扰动生成的 1,000 OOS 情景）。

---

## 四、阶段四：冻结影响范围与超高并行 `scheduleurm` 有界重算（`or_v5_20261126`）

### 4.1 精确受影响运行清单（零遗漏、零冗余）
- **全新重跑（1,960 运行，计划优化预算 `1,032,000` 次）**：
  - `wave1_eng_and_abl`：`760` 运行（`ED-Staff-24` `180` + `Microgrid-BESS-24` `180` + `ed24_gamma` `80` + 全部 `320` 条非派生消融/敏感性，含 `NoRep-NoOCBA`）
  - `wave2_synth_n300_n500`：`800` 运行（10 合成题 × `N∈{300,500}` × `{S-HetMOO, Pooled-S-MOO, GaussPlugin-S-HetMOO}` + 其余受影响项 = `800`）
  - `wave3_synth_n800`：`400` 运行（10 合成题 × `N=800` × 受影响方法族）
- **严格复用（4,320 记录）**：5 个外部适配基线 + `R1-ZeroRep-S-HetMOO`（来自 `b168265` 合并基线档案）。
- **等价派生（160 记录）**：由全新 `OR-v5` 的 `S-HetMOO` 与 `Pooled-S-MOO` 结果在 `gpu2` 归并时重建。

### 4.2 超高并行分片与节点准备策略
- **精细分片**：每片 `4` 运行、`4` worker、`4` CPU、`8,192 MB` RAM，数值库严格单线程（`OMP/MKL/OPENBLAS/NUMEXPR=1`），总计 **`490` 个超细并行分片**（`wave1`: `190` 片、`wave2`: `200` 片、`wave3`: `100` 片），消除长尾拖延并在 `node001..node007`（共享 NFS `/home/zhengliang01`）实现最高吞吐负载均衡。
- **派发前节点与环境核对**：
  1. 打包干净源码 `cluster/or_v5_20261126/source_bundle_or_v5.tar.gz` 与 `SOURCE_MANIFEST_SHA256.json`，同步部署至 HPC NFS `/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v5_20261126/source` 及 `gpu2` `/home/erzhu419/shetmoo_or_v5_20261126/source`；
  2. 核验 `CAISO` 数据文件、Python 虚拟环境依赖版本与可写结果目录 `/home/zhengliang01/shetmoo_or_v5_20261126_results`；
  3. 经 `scheduleurm` 在 HPC 运行完整 `pytest` 回归并保存短回执。
- **正式前序检查（Wave 0 = 4 片 / 16 项正式任务）**：从冻结清单直接选取覆盖 `S-HetMOO / Pooled / GaussPlugin`、两工程仿真器及合成 `N=300/500` 的 4 片先跑，仅检查退出码 `0`、预算精确、有限数值与身份完整（**不以性能指标作门控**），通过后直接计入正式 490 片结果，随即全面放行剩余 `486` 片。

---

## 五、阶段五：`gpu2` 零冲突归并、图形覆盖核查与客观统计分析

1. 全部 490/490 片在 HPC 磁盘确认 `.jsonl` 与 `.done.json` 完整无缺后，在 `gpu2` 经 `scheduleurm` 执行 `cluster/or_v5_20261126/collect_analyze_or_v5.sh`：
   - 严格校验 `6,440 / 6,440` 身份唯一性、来源修订、预算、种子完备与 160 条派生一致性（`0` 损坏、`0` 孤儿、`0` 冲突）；
   - 从验证日志核算真实 OOS 评价总次数与单方法审计成本。
2. **零新增仿真图形覆盖审计（`audit_figure_coverage.py`）**：
   - 精确统计全部工程记录中每个 `(case, method, budget)` 单元的 `n_runs`、含 `oos_f12/oos_viol_probs` 数量、经 `oos_f12_feas` 恢复数量、以及在 pooled Pareto 图中被省略的运行数；
   - 在 Fig. 4/5 及其图注中如实标明精确覆盖分母（或展示共同完整比较范围并保留全部 20 种子主表），明确标示 `pooled across runs` 及 CDF 纵轴为 `run-mean` 还是 `plan-level` 风险。
3. **三版本纵向对照（`7cf4bf9` vs. `71b49b0` vs. `OR-v5`）与横向配对统计**：
   - 全量 Wilcoxon-Holm 检验（明确标注不显著项，绝不将不显著称为“胜出”或“等效”）；
   - 仅向本地同步紧凑汇总 CSV/JSON、覆盖审计表、LaTeX 表格与 5 张矢量图（绝不下载原始逐运行 `.jsonl`）。

---

## 六、阶段六：对标 Tan 原稿与近邻 OR 顶刊的论文精修、真实核验与本地 Commit

1. **深度对标 Tan Word 文稿（`Draft_1017-Bao.docx`、`Section3and4(20221021)-Tan.docx`、`Section5and6(20221021)-Tan.docx`）与近邻 OR 顶刊**：
   - 借鉴 Tan 的成熟六节结构与克制专业表达（`1.1 Background and motivation`, `1.2 Method overview and contributions`, `2 Literature review`, `3 Problem Formulation and Structured Heteroscedastic GP Modeling`, `4 The S-HetMOO Sampling Algorithm and Conditional Analysis`, `5 Numerical Experiments`, `6 Conclusion`），把第 1.2 节精炼为 3 项核心研究贡献，剥离细碎实现参数至第 4 节与 `EC A`；
   - 借鉴 Ankenman et al. (2010) 清晰区分已知工作参数与未知参数估计、Salemi et al. (2019) 区分固定模型理论与有限预算实证、Osorio & Bierlaire (2013) 清晰定位结构化代理价值、Binois et al. (2019) 准确界定新点-复制分配的先驱关系；
   - 彻底清理所有版本/审计/门控开发语言，将 `Phase-0 Historical Audit` 移出 `EC C` 至内部可复现说明文档；
   - 全面替换夸大修辞，客观呈现横向方法比较、纵向修复变化、所有不显著项及局部反例。
2. **真实程序化核验脚本（`paper/or_v5_20261126/verify_or_v5_manuscript.py`）**：
   - 直接解析 `ec_appendix_a_algorithms.tex` 的 `Table A.1` 并与 `SHetMOOConfig` 及源码常量逐项比对；
   - 直接读取 `results_or_v5_20261126/merged/` CSV/JSON，对主文与 EC 中的全部核心声明数值执行自动化逐数核对并保存 `verification_receipt.json`；
   - 3 遍 `pdflatex` 零错误/零未定义引用/零超宽溢出编译，逐页视觉审阅双 PDF 关键页与全部 5 张高清图。
3. **最终交付**：生成可追溯的 `Revision_Explanation_71b49b0_to_ORv5_20261126.md`，更新 `README.md`，执行干净的本地 `git commit`。
