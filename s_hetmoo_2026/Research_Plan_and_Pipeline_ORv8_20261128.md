# `OR-v8` 投稿前准确性收口与 *Operations Research* 全文对标精进方案与执行管线（2026-11-28）

> **基线提交**：`cc2dd95`（分支 `codex/shetmoo-stage3-20261124`；历史归档 `OR-v4..v7` 全部只读不动）  
> **评审与对标依据**：[Review_cc2dd95_20261127.md](../reviews/review_cc2dd95_20261127/Review_cc2dd95_20261127.md)、[Improvement_Plan_cc2dd95_20261127.md](../reviews/review_cc2dd95_20261127/Improvement_Plan_cc2dd95_20261127.md)、[OR_Aligned_Writing_Draft_cc2dd95_20261127.md](../reviews/review_cc2dd95_20261127/OR_Aligned_Writing_Draft_cc2dd95_20261127.md)  
> **仿真预算策略**：**新增优化仿真预算 = 0**。现有 `7,000` 真实运行 + `160` 零成本派生（`1,920` 新鲜 `OR-v7` + `5,080` 保留 `OR-v6`）及 `C1/C2` 修复总体正确，本轮不重跑优化轨迹、不换种子、不调整统计检验标准，仅在 `gpu2` 通过 `scheduleurm` 执行 1 个零新增仿真的轻量取证摘要与矢量图重制任务。

---

## 阶段 A：确定性事实、数学与取证字段修复（零新增仿真）
1. **EC B.4 混合方差上界等号条件修复（`ec_appendix_b_proofs.tex`）**：明确端点 $w\in\{0,1\}$ 自动取等号（对应 Algorithm A.4 在 $n<3$ 时 $w=0$ 可达情形）；对于 $w\in(0,1)$，等号成立当且仅当 $v_{\mu,3,i}=v_{\mathrm{emp},i}=\mathrm{Cov}(\Delta_{\mu,i},\Delta_{\mathrm{emp},i})$（当两方差严格为正时等价于等方差且相关系数为 1）。
2. **Lean 4.36.0 与 SymPy 1.14.0 核验范围精准命名**：
   - `S_HetMOO_Proofs.lean` 明确标注为有理数域 `Rat` 上 6 项**选定标量代数核心**的机器核验（非任意有序域泛型、非全 GP 矩阵或概率收敛证明），并将凸池化注释 `"strictly inside"` 修正为 `"within"`；重跑 `lean.exe` 验证 0 `sorry` 与纯核心公理。
   - `verify_symbolic_proofs.py` 清晰分离：符号标量恒等式、25 个 $8\times 8$ 随机正定矩阵数值等价、有限 $r\in\{2,\dots,10\}$ 累积量数表（全域单调与极限归于 EC B.1 积分证明）以及实际 $k^\star(n)$ 与二项 KL 界数值核验；重跑生成 `SYMBOLIC_PROOF_AUDIT.json`。
3. **取证脚本 `hv → hv_feas` 修复与 Figs 4–5 坐标轴符号统一（`gpu2` 零仿真任务）**：
   - 新增 `cluster/or_v8_20261128/recompute_forensic_and_figures_or_v8.py`：严格读取运行记录必需字段 `hv_feas`（不设默认 `0.0`），校验 `|hv_feas / true_hv - hv_ratio| < 1e-6`，从 `gpu2` 既有 `/home/erzhu419/shetmoo_or_v7_20261127/merged/` 记录重制 `SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json`；
   - 新增 `paper/generate_or_v8_figures.py`：将 Fig. 4(a) 与 Fig. 5(a) 坐标轴符号由 `$f_1(x), f_2(x)$` 统一为 `$\mu_1(x), \mu_2(x)$`，确保全图与全文符号 1-对-1 严格一致；
   - 通过 `scheduleurm` 提交单次零仿真任务至 `gpu2`，仅回拉修正后的 `SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json` 与 5 张矢量 `.pdf` 图（零原始 `.jsonl`）。
4. **基线实现与基准代码真实性复核**：逐项复核 `baselines/sota_baselines.py`、`benchmarks/synthetic_suite.py` 与 `engineering_cases/`，核验无任何偷工减料或有意弱化，并在报告中留存行号依据。

- **通过标准**：`achieved_hv == hv_feas` 且与 `true_hv`、`hv_ratio` 精确吻合；所有论文数值表格零漂移；Lean 4 与 SymPy 零错误通过；Figs 4–5 轴标签 100% 统一为 $\mu_1,\mu_2$。

---

## 阶段 B：历史回执与执行口径精准收窄
1. `SAASBO-cMOO` 内存热修：限定于已核验短案例（`Het-RZDT1, seed=4000, N=26` 终端一致）与源码静态审查（纯 `torch.no_grad()` 与内存释放），删除“证明所有 $N\in\{300,500,800\}$ 生产轨迹与随机流完全等价”的过强推论。
2. 不确定启动与恢复任务（`t40404/t41151/t41153` 与 `t41892/t42238`）：明确表述为“调度器启动确认未明；最终规范归并已验证零重复且 100% 无重叠全覆盖”，删除“绝对证明历史远端零消费”的表述。
3. 计划与实际划片及消融计数准确记载：初始 240 片（每片 8 项）经队列合并均衡后实际完成 **118 个分片文件**（`38 + 30 + 50`，覆盖完全相同的 `1,920` 项与预算）；消融配置更正为 **14 个 Stage-3 活跃配置 × 20 = 280**（另 8 配置对应 160 条派生别名）；注明 `gpu1/gpu2` 分片归集路径；三层成本中 `16,550,000` 明确限定为 `OR-v6 + OR-v7` 两批累计；`328 / 369` 变动明确标注为 `C1+C2` 联合输出差异。

- **通过标准**：修订报告与执行摘要中所有证据陈述与归档记录 100% 匹配，无超证据外推。

---

## 阶段 C：文献准确度、Tan 脉络、符号简称与统计表述校准
1. **文献准确度修复**：区分 `qNEHVI`（噪声期望超体积改进，Daulton et al. 2021）与 `qLogNEHVI`（对数空间数值形式，Ament et al. 2023）；Table 1 中将 GMRF-DOvS（Salemi et al. 2019，可处理大规模离散结构空间）与枚举式 R&S（Rojas Gonzalez et al. 2025）分列，不将整个 Noisy MOBO 领域简单贴标为同方差/均值约束；删除 `"global metamodels are indispensable"` 排他表述；6 个外部方法统一称为 **"six literature-based comparator implementations"**；明确区分未发表前序工作稿中的 VEPM 特征分区共享与 Negoescu (2011) / Zheng et al. (2022) 已发表组件（匿名化投稿合规、不虚构发表条目）。
2. **符号/公式/简称清单诚实重命名与首次展写补全**：将 `generate_sfa_audit.py` 输出明确定位为 **人工策划注册清单与公式/简称自动扫描目录**（删除无条件“自动零冲突”宣言，并新增实际首现展写扫描逻辑）；在主文与 EC 首次出现处补全 `ARD`、`RBF`、`NUTS`、`QMC`、`MLE`、`LHD`、`IGD`、`SD`、`MEI`、`IMSPE`、`SK`、`VEPM` 完整英文全称。
3. **数值与统计口径**：修正摘要中 `"among all nine comparators"` 为精确策略数（或省略冗余计数）；将两项工程案例的“单调提升”明确限定为 **三预算下的严格可行 HV 均值**（不暗示逐种子或 CVR 单调）；主文仅陈述现行算法表现与权衡（跨版本 `62.4%` 变化仅留修订报告）。

- **通过标准**：所有文献论断与原文一致，首次展写扫描 0 缺失，主文/EC/表格/摘要数字与分母 100% 统一。

---

## 阶段 D：全面对标两篇 *Operations Research* 标杆与原 Tan 稿重构主文与 EC
以 **Ankenman, Nelson, & Staum (2010, *OR* 58(2):371–382)**（条件模型 → 未知参数估计 → 设计与实验机制）与 **Salemi, Song, Nelson, & Staum (2019, *OR* 67(1):250–266)**（离散决策空间 → 空间信息共享 → 序贯采样准则 → 研究问题驱动实验）为全文组织标的，沿用 Tan 原稿“动机—文献—模型—算法—实验—结论”骨架，直接整合并润色 [OR_Aligned_Writing_Draft_cc2dd95_20261127.md](../reviews/review_cc2dd95_20261127/OR_Aligned_Writing_Draft_cc2dd95_20261127.md) 的精炼非防御性英文段落：
- **摘要**：纯文本零公式、$\le 200$ 词、前景突出核心方法与稳健结论；
- **§1 引言**：四段式清晰递进（运营问题 → 两类不确定性 → 现有文献与决策缺口 → `S-HetMOO` 思路）+ 三项凝练贡献 + 行文路线（0 公式）；
- **§2 相关工作**：三条清晰发展主线 + Tan VEPM 合理承接 + 精准 Table 1；
- **§3–§4**：加入条件模型到序贯估计的桥接段、方差模块与探索/复测模块解释性主题句、一句克制的形式化/符号核验说明（完整保留全部精确公式、引理、命题与定理）；
- **§5 实验**：以三大研究问题开篇，每段遵循“研究问题 → 有界发现 → 关键证据 → 机制解释”，避免逐行朗读表格与冗余防御；
- **§6 结论**：三段式自信收束，将适用边界集中置于末段，不反复自我削弱；
- **OR 官方投稿版式合规**：`Subject classifications` 精简为 **3 类**（1–3 类规范）；主文全部表格（Tables 1–4）按 OR 投稿指南统一置于 **References 之后**（图保留于正文讨论附近）；确保主文不含参考文献与文末表格 $\le 30$ 页、EC 页数 $\le$ 主文页数。

---

## 阶段 E：编译、双端核验、逐页视觉巡检、可追溯报告与本地 Commit
1. 在独立目录 `paper/or_v8_20261128/` 下 3 遍 `pdflatex` 编译主文与 EC PDF；
2. 运行 `lean.exe`、`verify_symbolic_proofs.py`、`verify_or_v8_manuscript.py --self-test`、`verify_or_v8_manuscript.py`、`generate_sfa_audit.py`（全部退出 0）；
3. 渲染主文与 EC 关键页（含文末表格页与 Figs 4–5 新轴标签页）至 `scratch/` PNG 并逐页目检确认无裁切、无重叠、无错号；
4. 生成详尽可追溯修订报告 `Revision_Report_cc2dd95_to_ORv8_20261128.md` 并更新 `README.md`；
5. 本地单次干净 `git commit`（零原始 `.jsonl`、零 `.tar.gz`、零临时编译文件，不执行 `git push`）。

**停止条件**：全部 5 阶段通过标准满足即收束定稿，不因局部指标波动或无限追证开启新一轮仿真。
