# 基于提交版本 `31a475b` 的论文项目全量修改、未修改项与科学依据完整档案

> **建档日期**：2026-11-23  
> **对照基线提交**：`31a475b75ad96acedb16da7d8a5bb46d53bb23e7`（`2026-11-19 20:36:45 +0800`，`"Save current OR research, manuscripts, dependencies and evidence summaries"`）  
> **当前工作状态**：`git diff 31a475b --stat` 完全为空；`git status --short` 唯一输出 `?? s_hetmoo_2026/`（全部新增/重构工作 100% 严格隔离于 `s_hetmoo_2026/` 内，共 153 个核心代码/数据/图表/稿件文件）  
> **目标期刊**：*Operations Research*（INFORMS，Area of Review: Simulation）

---

## 一、基线版本 `31a475b` 盘点与总体变更边界

在提交 `31a475b` 时，仓库根目录保存了前期所有历史资产，主要包括：
- Tan 原始论文 Word/PDF 稿件、`Multiobj-KG_Tan/`（18 个原始 MATLAB/测试文件）、`OldVersion_Python/`（88 个早期 Python 翻译文件）；
- `Paper submission/`（97 个历史投稿材料）与 `Final_Submission/`（独立 Git 子模块 `0dc83b5cb7`，`ingolstadt21-case-study` 分支）；
- `research_rebuild_20260908/`（7,735 个文件，2026-09 阶段重构稿件、实验代码与审计文件）；
- 根目录 `OR投稿项目深度审阅与破局研究方案_20261119.pdf`（深度审阅与破局蓝图）、`LOCAL_SNAPSHOT.md` 及 `b2k_*` / `b4_*` 补丁脚本。

**核心工程变更原则**：以 `31a475b` 为只读历史基线，**零改动任何历史文件**；在全新隔离目录 `s_hetmoo_2026/` 下，完整执行《OR投稿项目深度审阅与破局研究方案》的 Phase 0 → Phase 5、路线 A 审稿整改（P0 + P1-1/2/3）以及超高并行集群 20 种子扩展与真实数据/SOTA 补强（P1-4 + P1-5）。

---

## 二、哪些内容【完全没有修改】？以及保持不变的具体依据与理由

为了防止版本混淆、结果串用或事后窥探，以下四类内容自 `31a475b` 以来**严格保持原封不动或有意识地不予修改**：

### 2.1 `31a475b` 中的全部 7,997 个历史跟踪文件（零修改、零删除、零覆盖）

| 未修改的历史目录 / 文件 | `31a475b` 跟踪文件数 | 保持未修改的具体依据与理由 |
| :--- | :---: | :--- |
| `Multiobj-KG_Tan/` 与根目录 Tan 原始 Word/PDF 稿件 | 18 + 9 | 作为 Phase 0 勘误审计的**只读原始黄金参照物**（用于逐行核对 M1–M10 与 Appendix B 印刷错误），若原地修改将破坏勘误证据链。 |
| `OldVersion_Python/` | 88 | 保留历史翻译缺陷（P1–P6）原貌，供审阅追溯“为何旧 Python 复现长期偏离 Word Table 1”。 |
| `Final_Submission/`（子模块 `0dc83b5cb7`） | 独立子模块 | `LOCAL_SNAPSHOT.md` 明确要求保留其独立提交历史、禁止重写历史；同时其内官方 RESCO v1.0 路网用于只读 SHA-256 镜像验证。 |
| `Paper submission/` | 97 | 保留早期投稿历史档案，避免与新架构 `S-HetMOO` 稿件混放导致投稿文件错发。 |
| `research_rebuild_20260908/` | 7,735 | 保留 2026-09 重构分支全套记录与中间产物；遵守 `LOCAL_SNAPSHOT.md`“严禁将不同研究版本结果合并解释”的科研口径隔离红线。 |
| 根目录 `b2k_*` / `b4_*`、`LOCAL_SNAPSHOT.md`、`OR投稿项目深度审阅与破局研究方案_20261119.pdf` | 40+ | 保留前期问题诊断与破局蓝图原始文档，方便事后对照逐项检验本轮破局是否完全兑现蓝图承诺。 |

### 2.2 沿用自基线的核心科学基因与物理数据（未魔改、未放水）

| 继承保留项 | 保持不变的具体内容 | 科学依据与理由 |
| :--- | :--- | :--- |
| **数学问题范式** | 离散整数盒域 $\mathcal{X}=\prod_{j=1}^d \{x_{L,j},\dots,x_{U,j}\} \subset \mathbb{Z}^d$ 上的双目标机会约束随机仿真优化（$\Pr(Y_3(x,\xi)\le \tau)\ge 1-\alpha$） | 保持与团队原始研究脉络（Tan 框架）的一脉相承，确保本工作是对原问题在异方差、高维与非高斯尾部的实质性突破，而非换题重来。 |
| **经典测试基座** | Tan 原文 RZDT1 / RZDT2 / RZDT5（Phase 0 完整勘误复现，并作为 `Het-RZDT1/2/5-Smooth` 的均值骨架） | 建立“先 100% 复现前作 → 再在同基座注入异方差证明原方法失效 → 再拓展至 50 维与真实工程”的严密对照链条。 |
| **官方 RESCO v1.0 交通路网** | `ingolstadt21.net.xml` 与 `ingolstadt21.rou.xml`（SHA-256 `67b4cb8a6a346ef26b9db92253d913c6846fed4b15785694677c54b1b9b00284` 逐字节未改） | 杜绝任何“私改路网/删减路口以迎合算法”的审稿嫌疑；只读校验后直接用于诚实边界审计。 |

### 2.3 `S-HetMOO v2.3` 冻结后在 20 种子扩量阶段【未再改动】的算法核心与理论骨架

| 冻结未改部分 | 具体范围 | 依据与理由 |
| :--- | :--- | :--- |
| **算法主体与默认超参** | `s_hetmoo/skeleton.py`、`acquisition.py`、`surrogate.py`、`optimizer.py`（自 `v2.3` 冻结起，$r_0^*=3$、阶段预算比 19/69/12、$\gamma_{\mathrm{term}}=0.72$、审计门控、Bonferroni 收缩、尺度不变尾校准均未针对 20 种子或 CAISO 2024 数据做任何二次微调） | **严防事后数据窥探（data snooping）与过拟合**：全部 6,320 组 20 种子集群实验与真实 CAISO 2024 CSV 实验均在冻结版 `v2.3` 上一次性独立跑出，所有性能提升与边界暴露均真实可信。 |
| **主稿 Sections 2–5 & EC Sections 1–4 数学内容** | 文献综述、问题公式、Algorithm 1、Assumptions 1.1–1.5、Propositions 1–2、Lemmas 1–4、Theorems 1–3、Remark 1 与 Phase 0 勘误表在 P1-4/P1-5 数据回填期间**一字未改** | 确保理论推导先于大规模 20 种子验证独立成立，杜绝“看实验结果反推改定理”的学术不端风险。 |
| **负面与边界实证结果（特意保留未删改）** | (1) 45D 稠密 `ingolstadt21` 中 `Tan-Fixed` 优于 `S-HetMOO`（Section 7.3）；<br>(2) `ED-Staff-24` 在大预算 `N=800` 时无压缩 `hetGP`/`SAASBO` 追平反超（Section 7.1）；<br>(3) 真实 2024 全年 CAISO `Microgrid-BESS-24` 中外生跨季偏度（`+1.11`）导致内部同方差骨架 `Pooled-S-MOO` 反超 `S-HetMOO`（Section 7.2） | 严格遵循 *Operations Research* 审稿人对**科学诚实与理论边界验证**的要求：三项现象恰好逐一印证 Assumption (A2)/(A4) 压缩前提、Theorem 1 样本复杂度拐点以及 Lemma 2 高斯 $\log\chi^2$ 去偏边界条件，使论文更具顶刊说服力。 |

### 2.4 唯一尚未修改的外部投稿模板项（`P0-2b`）

| 尚未修改项 | 当前状态 | 未修改的客观依据与后续操作 |
| :--- | :--- | :--- |
| **INFORMS 官方 `informs3.cls` / `informs2014.bst` 样式壳** | 当前使用标准 `article.cls`（1.5 倍行距 + `natbib` Author–Year，主稿 27 页 / 附件 13 页，双遍编译 0 报错 0 Overfull） | 本地 MiKTeX 未预装 INFORMS 官网专有版权类文件 `informs3.cls`；所有内容硬指标（摘要 197 词无公式、无表脚注、`natbib` Author–Year 引文、Subject Classifications、Area of Review）均已提前按 *OR* 规范对齐，作者从 INFORMS 官网下载 `informs3.cls` 放入 `paper/` 后仅需替换导言区约 10 行并填入作者信息与 Cover Letter 即可直投。 |

---

## 三、相对 `31a475b` 的系统性重构全景对照

| 维度 | `31a475b` 历史状态（2026-11-19 前） | 当前终版 `s_hetmoo_2026/`（2026-11-23） | 重构核心理由 |
| :--- | :--- | :--- | :--- |
| **核心方法** | Tan 同方差 GPR-KG + VEPM（存在 M1–M10 / P1–P6 缺陷，无法处理未知空间异方差与高维离散空间） | **`S-HetMOO v2.3`**：三阶段结构正交骨架 + Christoffel $r_0^*=3$ 纯误差锚点 + 纯误差审计混合稀疏对数方差（含 Bonferroni 零假设保护）+ 压缩活跃子空间残差 GP + 无下溢 7 点 Gauss–Hermite 对数可行概率 + 尺度不变 LOO 形态尾校准 + $O(1)$ Woodbury 秩一探索/重复离散多信赖域 + Stage-3 异方差 OCBA | 突破 *OR* Simulation Area 面临的四大核心痛点：异方差边界误判、高维无压缩 GP 退化、$r=1$ 残差方差污染下界、非高斯右偏与概率下溢崩溃。 |
| **理论体系** | 缺乏针对异方差、高维自适应设计与非高斯尾校准的闭合非渐近收敛理论 | **完整端到端非渐近 + 渐近理论（主稿 Section 5 + 13 页 EC 全程逐行证明）**：Propositions 1–2、Lemmas 1–4、Theorems 1(A)(A')(B)–3、Remark 1（彻底消除黑盒占位符 $\Delta_{\mathrm{TR\text{-}search}}$，推导 $r_0^*=3$，对齐代码前向 EBIC 与可选 $\epsilon$-全局探索） | 满足 *Operations Research* 顶刊对理论严密性、算法–理论 1-to-1 对齐以及无漏洞证明的硬门槛。 |
| **合成基准与实验规模** | 低维同方差 RZDT1/2/5（3 题，111 次评估） | **10 个离散异方差基准**（$d=5 \to 50$，$|\mathcal{X}| \le 1.2\times 10^{52}$，方差比达 $198\times$，含非线性拐点、非 DC 谱模态、坐标乱序反证、右偏指数尾、严格同方差零控制）× **3 预算 $N \in \{300,500,800\}$** × **8 方法** × **20 配对种子** = **4,800 组** + **480 组**组件消融与敏感性 | 全面检验高维压缩、纯误差抗污染、谱先验因果性、右偏尾校准、防过拟合以及预算跃迁规律，消除小样本统计偶然性。 |
| **外部 SOTA 基线** | 缺乏现代 BoTorch / `hetGP` / 稀疏高维 BO 正规对比 | **5 个正规外部 SOTA + 2 个机制对照**：`BoTorch-qLogNEHVI`、**真实 BoTorch/Pyro NUTS `SAASBO-cMOO`**（Eriksson & Jankowiak 2021）、`hetGP-cParEGO`、`MORBO-c`、勘误修复版 `Tan-GPR-KG-Fixed`，以及 `Pooled-S-MOO`、`R1-ZeroRep` | 消除“只和旧方法比”的审稿拒稿风险；正面检验结构异方差相对强高维稀疏同方差 SOTA（`SAASBO`）在安全、方差精度与 4.5×–7.9× 速度上的决定性优势。 |
| **工程案例与 OOS 严谨度** | 45D `ingolstadt21`（原指标高度共线、全局缩放淹没信号、20 场景 OOS、无真实第三方公开 CSV 数据） | **双 24D 离散事件工程案例（20 种子 × 3 预算 × 8 方法 × 1,000 天逐点配对 CRN OOS = 1,040 组）**：(1) 急诊科周期排班 `ED-Staff-24`（精确整点增员唤醒，Green et al. 2006/2007 曲线 + $\gamma_{\mathrm{term}}$ 风险前沿）；(2) **真实 2024 全年 CAISO 366 天逐小时 CSV 驱动**的微电网 `Microgrid-BESS-24`（183 训练日 vs 183 零重叠 OOS 日）；外加 45D `ingolstadt21` 诚实边界审计 | 彻底补齐真实公开数据驱动（零 OOS 泄漏）、精确物理机制、低噪音 1,000 天 CRN 检验（标准误 `0.69%`）以及诚实边界界定。 |
| **计算与复现基础设施** | 本地脚本散落、缺少跨节点分片核验与一键复现体系 | 完整 `scheduleurm` 三波次 **192 分片超高并行调度**（7 台物理节点 `node001..node007`，累计 `374.33` 核时，纯开机 `2.04` 小时）、跳板机 `gpu2` 零冲突合并审计证书（`missing=0, dups=0, corrupt=0`，`160/160` 跨表一致，6/6 SHA-256 核验）、15 项自动化单测、`run_replication.py` 与 `3.84 MB` 自包含集群包 | 确保从原始数据、6,320 组实验到全部 5 张表、4 张矢量图、2 份 PDF 100% 可复现、可审计。 |

---

## 四、当前主文（`paper/S_HetMOO_Operations_Research_Manuscript.tex` → `.pdf`，27 页）逐节修改说明与依据

> **文件位置**：`s_hetmoo_2026/paper/S_HetMOO_Operations_Research_Manuscript.tex`（745 行）→ 成品 `S_HetMOO_Operations_Research_Manuscript.pdf`（**27 页**，双遍 `pdflatex` 退出码 `0`，**0 报错、0 未定义引用、0 Overfull**）。

| 章节 / 位置 | 具体修改与迭代演化内容 | 科学依据与修改理由 |
| :--- | :--- | :--- |
| **导言区 & 文献表**（L1–L45, L645–L745） | 全面采用 `\usepackage[authoryear,round]{natbib}` 与标准 `\citep`/`\citet`/`\citealp`，规范编排 32 篇权威参考文献（含 `Eriksson2021` `SAASBO`、`GreenSoares2006`、`GreenKolesarWhitt2007`、`Binois2018`/`2019`、`Daulton2021`/`2022`、`Ament2023`、`Ankenman2010`、`AbbasiYadkori2011`、`Vakili2021` 等）；首页完整写入 `Key words`、`Subject classifications` 与 `Area of review: Simulation`。 | 严格遵守 INFORMS *Operations Research* Author–Year 引文体系与投稿分类格式标准，消除前期数字编号引文的格式硬伤。 |
| **Abstract**（L49–L59） | 从初稿 340 词含大量行内公式迭代精炼为 **197 词、0 数学公式**的纯文本摘要，并同步更新至 4,800 组合成实验、480 组消融、真实 2024 全年 CAISO 数据集、高维稀疏 BO（`SAASBO`）对比、3×–8× 运行速度优势以及稠密网络/多季偏度两项边界条件。 | 严格满足 *Operations Research* 初审对摘要“$\le 200$ 词、零数学公式”的硬性限制（Python 自动校验 `197 words, has_math=False`）。 |
| **Section 1（Introduction）**（L62–L92） | 明确提炼四类现有方法失效机理（补充 `SAASBO` 等高维同方差稀疏 BO 在异方差边界的 2.9×–6.4× 高违约率与 4.5×–14.7× MCMC 耗时代价）；更新 4 项核心贡献至 20 种子全量战绩（**95–0 非乱序 Holm 不败**、`104–6` 总战绩、`2.72% / 1.60%` CVR、真实 2024 CAISO CSV 隔日划分与双边界审计）。 | 开篇即精准锚定 *OR* 审稿人视角：问题重要、文献缺口明确、核心量化贡献与边界条件一目了然。 |
| **Section 2–3（Literature & Problem）**（L94–L140） | 系统梳理 MOSO、异方差随机克里金、高维结构代理/信赖域/稀疏 BO 及自归一化 RKHS 集中不等式四条文献脉络；形式化定义未知异方差与非高斯机会约束边界 $c(x)=\mu_3(x)+q_{1-\alpha}\sigma_3(x)-\tau\le 0$ 及三大可识别性障碍。 | 为后文方法设计与非渐近理论构建严密的问题语境，且在 20 种子扩量阶段保持冻结未改。 |
| **Section 4（`S-HetMOO` Methodology）**（L141–L241） | 完整呈现三阶段算法框架与 Algorithm 1，并精准固化 `v2.1 → v2.2 → v2.3` 三次核心算法升级：<br>• **v2.1**：修复图拉普拉斯信赖域下标偏移、单点前沿边际 HV 屏蔽重复、未复核单次幸运点劫持终选；<br>• **v2.2**：以 `logsumexp(norm.logcdf + log w)` 替换线性概率截断，彻底消除窄可行域 `float64` 概率下溢；<br>• **v2.3**：将单点 LOO 尾校准修正为零均值单位方差形态标准化 $\tilde{z}_i = (z_{\mathrm{res},i}-\bar{z}_{\mathrm{res}})/\mathrm{sd}(z_{\mathrm{res}})$，剥离 GP 均值欠拟合导致的尺度双计。 | 每一项升级均源自实测法医诊断与数学一致性推导：v2.2 解决极端可行域失锁，v2.3 根除残差尺度双计过冲（确保 Eq. 3.1 中 $q_{1-\alpha}$ 严格定义在单位方差形态噪声 $\varepsilon_3$ 上）。 |
| **Section 5（Non-Asymptotic & Convergence Theory）**（L242–L328） | 全面补强并闭合理论体系：<br>• 新增 **Proposition 1**（解析三伽马优化证明 Stage-1 最优微重复 $r_0^*=3$）；<br>• 新增 **Lemma 4**（Beta-Min 信号分离下的活跃子空间确筛选一致性）；<br>• 扩展 **Theorem 1(A')**（Stage-2 纯误差审计融合的 Fisher 增益 + 一致抗均值误设界 + Bonferroni 零假设保护）；<br>• 扩展 **Theorem 2**（尺度不变 LOO 形态分位误差界）；<br>• 升级 **Theorem 3**（用显式活跃子空间覆盖半径 $h_N(\hat{\mathcal{S}})=\tilde{O}(N^{-1/d_{\mathrm{act}}})$ 彻底替换原黑盒占位符 $\Delta_{\mathrm{TR\text{-}search}}$，并补齐扩展 Borel–Cantelli 几乎必然收敛）；<br>• 新增 **Remark 1**（透明说明前向 EBIC 与 $\ell_1$-WLS 对应关系及 `global_explore_prob` 渐近探索开关）。 | 逐一封堵顶刊理论审稿人的核心质疑：证明 $r_0^*=3$ 非拍脑袋魔数、打通 Stage-1 稀疏理论与 Stage-2 审计融合代码的断层、消除未定界占位符并实现算法–理论透明 1-to-1 对齐。 |
| **Section 6.1–6.2（Tables 1–2, Figs 1–3）**（L330–L451） | 从旧版 10 种子 7 方法（1,260 组，且仅 4 题跑 `N=300/800`）升级为 **20 种子 × 8 方法（新增正规 Pyro NUTS `SAASBO-cMOO`）× 10 基准 × 3 预算（4,800 组）**：<br>• **Table 1（`N=500`, 1,600 组）**：新增 `SAASBO` 列，更新全部单元格（`S-HetMOO` 8-Het **`94.91%`** / 10-Bench **`94.16%`** 双料第 1、最低 CVR **`2.72%`**、最低 MaxViol **`0.0067`**、最低 $\log\sigma_3^2$ RMSE **`0.5947`**、快于 `BoTorch` 2.8× / `SAASBO` 7.9×，非乱序 `34–0` Holm 胜）；<br>• **Table 2（`N ∈ {300, 500, 800}`）**：补齐全部 4 个旗舰题的 `SAASBO` 行及 10 题 `N=800` 总均行（`S-HetMOO` **`94.93%` / `1.60%` CVR / `0.0049` MaxViol / `0.4657` RMSE**，三项安全精度全面反超 `R1-ZeroRep`），明确注明 `HD-Spectral-30` 达 `100.14%` 系 $11^{30}$ 离散前沿经固定 MC 近似所致；<br>• 正面透明分析 `R1-ZeroRep` 的权衡与 `HD-Nonlin-20` 污染证伪（`0.46 vs 1.00`）及 `N=300` 在 $d=50$ 触碰样本复杂度门槛；<br>• 同步更新 **Figures 1–3** 及其图注。 | 实现全部 10 个合成基准在 `N ∈ {300, 500, 800}` 的完全对称 20 种子覆盖，并正面检验与高维稀疏 BO 标杆 `SAASBO` 的差距；删除所有历史脚注与旧版本不一致隐患。 |
| **Section 6.3（Table 3 消融与敏感性）**（L452–L506） | 扩展为 **20 种子 480 组**（严格复用与 Tables 1–2 完全相同的配对种子 `4000..4019`，自动化核验 **`160/160` 逐行精确一致**），涵盖 4 项组件消融及 $r_0 \in \{2,3,4\}$、阶段比例、$\gamma_{\mathrm{term}} \in \{0.65, 0.72, 0.80\}$ 敏感性扫描（`HD-Sparse-50` 上 $r_0=2\to 3$ 令 MaxViol 骤降 `18.4×`，`HD-Skewed-20` 学得 $\hat{q}_{0.95}=1.992$ 紧贴真值 `1.996`，$\gamma_{\mathrm{term}}$ 区间 HV 极差仅 `0.04%`）。 | 直接回击“多模块拼装/魔数调参”质疑，为 Proposition 1 ($r_0^*=3$) 与超参稳健性提供高置信度 20 种子实证。 |
| **Section 7.1（Table 4 `ED-Staff-24`）**（L514–L567） | 升级为 **20 种子 × 3 预算 `N ∈ {300, 500, 800}` × 8 方法（含 `SAASBO`）× 1,000 天逐点配对 CRN OOS**（480 主实验 + 80 组 $\gamma_{\mathrm{term}}$ 风险前沿 = 560 组）：<br>• `N=500` 按 5% 临床 SLA 达标分组——**5 个外部基线全部违背 5% SLA**，而 `S-HetMOO` 在所有达标方法中双料第一（`OOS HV 0.5599 / 0.5770`，`Strict 5% HV 0.5467 / 0.5641`，较 `SAASBO` 快 `11.2×`，较 `BoTorch` 快 `3.1×`，20/20 Holm $p=10^{-5}$ 胜 `MORBO-c`）；<br>• 补齐 `N=800`（`S-HetMOO` 升至 `0.6362`，超 `Pooled` +10.2%）并诚实剖析大样本下无压缩 `hetGP`/`SAASBO` 追平反超的交叉点。 | 消除前期缺 `N=300/800` 与 200 天 OOS 噪音问题，同时以 20 种子 $\gamma_{\mathrm{term}}$ 风险前沿清晰展示安全–效率可控性。 |
| **Section 7.2（Table 5 `Microgrid-BESS-24`）**（L569–L628） | 彻底将仿真驱动由“参数化典型曲线”重构为 **真实 2024 全年 366 天 CAISO 官方逐小时 CSV**（`caiso_2024_hourly_sp15.csv`，SHA-256 `880475b4...`，严格 183 偶数训练日 vs 183 奇数零重叠 OOS 日，4 序列均值偏差 `<0.6%`，站址缩放仅由训练集锚定）× **20 种子 × 3 预算 × 8 方法 × 1,000 天 CRN**（480 组）：<br>• `S-HetMOO` 在全三预算**横扫全部 5 个外部 SOTA**（`N=800` 较 `BoTorch` 高 +66.6% 且快 `3.6×`，较 `SAASBO` 高 +137.7% 且快 `6.2×` [在 `N=300` 快 `29.1×`]，Holm 显著胜 `hetGP`/`MORBO-c`/`Tan`）；<br>• 诚实报告全年四季混合外生偏度（`+1.11`）主导方差（跨方案方差比仅 `4.5×`）时触发 Lemma 2 高斯 $\log\chi^2$ 有限样本偏倚，使同骨架同方差消融 `Pooled-S-MOO` 达 `0.01965` 的边界条件，并给出清晰的工程选型准则。 | 彻底消除“无真实第三方公开历史数据”的潜在拒稿理由；以零泄漏隔日真实数据 + 诚实边界归因极大提升管理科学/运筹学实践洞察深度。 |
| **Section 7.3 & 8（`ingolstadt21` 边界审计与 Conclusion）**（L630–L643） | 保留 45D 官方 RESCO v1.0 `ingolstadt21` 三轮 SUMO 实测边界审计（明确归因于 21 路口均匀稠密加和与 0.86–0.96 高度共线）；更新 Conclusion 汇总 6,320 组 20 种子同构集群实验 + 80 组 Phase 0 审计，并展望偏度修正非参数对数方差去偏与稠密岭回归插值。 | 做到“知其所长，亦明其所限”，完整呼应前文所有理论假设与实验证据。 |

---

## 五、当前补充材料（`paper/S_HetMOO_Electronic_Companion.tex` → `.pdf`，13 页）逐节修改说明与依据

> **文件位置**：`s_hetmoo_2026/paper/S_HetMOO_Electronic_Companion.tex`（425 行）→ 成品 `S_HetMOO_Electronic_Companion.pdf`（由早期 8 页 → 12 页 → **13 页**，双遍 `pdflatex` 退出码 `0`，**0 报错、0 未定义引用、0 Overfull**）。

| EC 章节 | 具体修改与新增内容 | 数学 / 数据严谨性依据 |
| :--- | :--- | :--- |
| **EC Section 1（符号与假设）**（L34–L88） | 显式写入 Assumption 1.2 的活跃子空间 Lipschitz 常数 $(L_f, L_c)$ 与非活跃尾界 $\epsilon_{\mathrm{tail}}$；完善 Assumption 1.4 的均值 RE 条件 $\mathrm{RE}(s_\mu, 3)$；新增 Assumption 1.5（Beta-Min 信号分离条件）。 | 为后续所有定理与引理提供闭合、无隐藏前提的数学公理基础。 |
| **EC Section 2（辅助引理与 Stage-1 最优设计）**（L89–L180） | • 补齐 **Proposition 2.1（$r_0^*=3$）完整证明**：用三伽马精确值 $\psi_1(1/2)=\pi^2/2$、$\psi_1(1)=\pi^2/6$ 与递推 $\psi_1(z+1)=\psi_1(z)-z^{-2}$ 严格证明 $\phi(r)=r\psi_1(\frac{r-1}{2})$ 严格单调递减且 $\Delta(2)=1/2$ 为唯一全局最大边际收益点；<br>• 强化 **Lemma 2.2(iii)**：用 Hoeffding 不等式给出纯误差审计门控触发概率的显式指数下界 $1-\exp(-0.0089 m_a)$；<br>• 新增 **Lemma 2.4**：由 Stage-1 稀疏 $\ell_2$ 误差界推导出 $\ell_\infty$ 确筛选一致性 $\Pr(\hat{\mathcal{S}}\supseteq\mathcal{S}^*)\ge 1-6\delta$。 | 全程采用经典初等无跳跃不等式，无循环论证或隐式假设。 |
| **EC Section 3（主定理与命题证明）**（L181–L313） | • 新增 **Theorem 3.1(A') 证明**：Loewner 序 $I_{\mathrm{hyb}}\succeq I_{\mathrm{pe}}$ 证得无偏 Fisher 增益、紧致有界函数证得一致抗误设上界、Bonferroni 并集界证得零假设误报率 $\le \alpha_{\mathrm{Bonf}}$；<br>• 扩展 **Theorem 3.2(ii)(a) 证明**：齐次性严格证明 $\tilde{z}_i$ 的残差尺度不变性；<br>• 升级 **Theorem 3.3 证明**：在 $[0,1]^{d_{\mathrm{act}}}$ 构造 $r$-网并做两次 2D HV Lipschitz 望远镜伸缩，消去黑盒占位符，并用有限离散空间扩展 Borel–Cantelli 证得几乎必然最优性；<br>• 保留 **Proposition 3.4**（Woodbury 秩一 $O(1)$ 恒等式，单测精度 $<10^{-8}$）并新增 **Remark 3.1**（前向 EBIC 与 `global_explore_prob` 对应说明）。 | 彻底消除理论推导与实际代码之间的任何语义落差。 |
| **EC Section 4（Phase 0 勘误复现，EC Table 1）**（L314–L339） | 归档 M1–M10 与 P1–P6 勘误后的 10 种子严格 111 评估复现总表（RZDT1/2/5 全面达到或大幅优于 Tan Word Table 1，同时附 RZDT5 Appendix B 印刷错误诊断行）。 | 奠定“历史代码全面纠偏”的客观实证基础。 |
| **EC Section 5（基准规格、真实数据溯源与 EC Table 3）**（L341–L425） | • 精确核对并修正 **EC Table 2** 中 `Het-RZDT1/2` 基数（$101^5$）、`Het-RZDT5-Smooth` 基数（$31\times 6^4=40{,}176$）及 10 基准实测 98%/2% 方差比；<br>• 详尽记录 **真实 2024 CAISO CSV 完整溯源**（官方 Today's Outlook 与 OASIS SP15 URL、SHA-256 `880475b4...`、插补缺失小时数 `16/0/0/1`、183/183 隔日划分 `<0.6%` 均值一致性、防泄漏训练集缩放）、**`SAASBO-cMOO` Pyro NUTS 参数**以及 **192 分片同构 HPC 集群审计**；<br>• **新增 EC Table 3**：完整刊出 10 个合成基准 × 8 方法 × 20 种子在 **`N=300`（1,600 组）与 `N=800`（1,600 组）**的逐题 HV% 与安全/精度/耗时总榜，并解释 `HD-Spectral-30` `100.14%` 源于 $11^{30}$ MC 参考前沿。 | 使主稿全部结论均可逐单元格回溯至完整的 3 预算 20 种子原始统计数据与外部数据来源。 |

---

## 六、全部依赖代码、仿真器、数据集、实验与集群文件修改明细与依据

所有新增/修改文件均严格位于 `s_hetmoo_2026/` 下：

| 模块与核心文件 | 具体实现 / 修改内容 | 科学 / 工程依据与验证证据 |
| :--- | :--- | :--- |
| **1. Phase 0 勘误复现**<br>`phase0_tan_errata/{problems.py, tan_gpr_kg.py, run_phase0_repro.py, test_phase0_errata.py}` | 逐项修复原 MATLAB/Word 与旧 Python 的 16 项偏差（M1–M10, P1–P6），分离 Word Eq.12/13、恢复 RZDT5 Fig.1(c) 真前沿、消除 oracle $\sigma_3$ 泄漏接入 VEPM 自身方差估计。 | 7/7 单元测试通过；严格 111 评估 10 种子复现超越 Word Table 1（RZDT1 IGD `0.0305` vs `0.055`，RZDT2 `0.0146` vs `0.103`，RZDT5 `0.0003` vs `0.005`）。 |
| **2. 核心算法 `S-HetMOO v2.3`**<br>`s_hetmoo/{skeleton.py, surrogate.py, acquisition.py, optimizer.py, test_s_hetmoo.py}` | 实现完整三阶段 `S-HetMOO` 并完成三次关键修复：<br>• `v2`：纯误差审计混合对数方差 + 15× Cholesky 缓存；<br>• `v2.1`：修复 Graph 信赖域下标偏移 `+k_g`、单点前沿屏蔽重复、单次幸运点劫持终选；<br>• `v2.2`：`predict_log_chance_feasibility` 防下溢对数可行概率；<br>• `v2.3`：`surrogate.py` LOO 残差零均值单位方差形态标准化 `z_std` + `optimizer.py` 可选 `global_explore_prob` 开关；<br>• `test_s_hetmoo.py` 扩至 8 项数学/物理/CAISO/`SAASBO` 单测。 | 本地、`gpu1`/`gpu2` 与 HPC `node002` **15/15 单元测试全通过**（含离散正交性、精确 2D EHVI vs MC、7 点 GH vs MC、Woodbury 精度 `<1e-8`、尺度不变尾校准、CAISO CSV 零泄漏、`SAASBO` NUTS 烟测）。 |
| **3. 10 题合成基准**<br>`benchmarks/synthetic_suite.py` | 构建涵盖 $d \in \{5, 20, 30, 50\}$、$|\mathcal{X}| \le 1.2\times 10^{52}$、方差比 $1\times\text{–}198\times$ 的 10 个异方差基准（含 `HD-Nonlin-20` 拥堵拐点、非 DC `HD-Spectral-30`、坐标乱序反证 `Permuted`、右偏 `HD-Skewed-20` 与恒方差 `Homo-Null-20`）。 | 每个基准直击一个理论机制或审稿假说，构建严谨的因果消融矩阵。 |
| **4. 外部 SOTA 基线**<br>`baselines/sota_baselines.py` | 集成 `BoTorch-qLogNEHVI`、`hetGP-cParEGO`、`MORBO-c`、`Tan-GPR-KG-Fixed`、`Pooled-S-MOO`、`R1-ZeroRep`，并新增 **正规 BoTorch/Pyro NUTS `SAASBOCMOOBaseline`**（L1095–L1354：`SaasFullyBayesianSingleTaskGP` + `fit_fully_bayesian_model_nuts` + 全量数据 `load_mcmc_samples` 精确条件后验 + 混合 GP 2D EHVI + 逆长度尺度引导离散变异）。 | 与最新顶会/顶刊高维稀疏 BO 及多目标 BO SOTA 同场配对公平较量（同预算、同种子、同评价口径）。 |
| **5. 真实 2024 CAISO 数据集**<br>`data/{download_caiso_2024.py, caiso_2024/caiso_2024_hourly_sp15.csv, caiso_2024/PROVENANCE_AND_CHECKSUMS.json}` | 编写实时抓取器（针对 OASIS SingleZip 31 天限制拆分为 15×25 天分块），拉取并归档 2024 全年 366 天（8,784 小时）官方需求、光伏、碳排与 SP15 DAM LMP，生成 SHA-256（`880475b4...`）与隔日划分校验元数据。 | 彻底以权威第三方公开市场与排放历史 CSV 取代合成曲线，满足顶级期刊真实数据与可追溯性要求。 |
| **6. 工程案例仿真器**<br>`engineering_cases/{ed_staffing_24.py, microgrid_bess_24.py, ingolstadt21_v2.py, ingolstadt21_v3.py, run_ed24_full.py, run_microgrid24_full.py}` | • `ed_staffing_24.py`：重写多服务台最小堆循环精确捕捉整点增员唤醒 + 1,000 天逐点配对 CRN OOS；<br>• `microgrid_bess_24.py`：接入真实 2024 CAISO CSV 183 训练日 / 183 奇数 OOS 日 + `1.50 MW / 4.5 MWh` 商用 LFP 逆变器上限截断 + 1,000 天 CRN；<br>• `run_ed24_full.py` / `run_microgrid24_full.py`：动态接入 `SAASBO-cMOO` 与全三预算 `N ∈ {300, 500, 800}` + $\gamma_{\mathrm{term}}$ 扫描；<br>• `ingolstadt21_v2/v3.py`：保留只读官方 RESCO v1.0 SHA-256 校验与三轮边界审计。 | 消除仿真物理近似瑕疵、将 OOS 标准误压降至 `0.69%`、防止任何 OOS 信息泄漏。 |
| **7. 实验与超高并行集群调度**<br>`experiments/{run_phase4_main.py, run_ablations_sensitivity.py, run_p0_p1_closure.py}`<br>`cluster/{build_p1_manifests.py, shard_worker.py, submit_shetmoo_waves.py, verify_and_merge_shards.py, pack_cluster_bundle.py, MERGE_AUDIT_CERTIFICATE_20SEEDS.json}` | 构建确定性清单元数据（3 波次 192 分片 = 6,320 组）、LPT 负载均衡断点续跑分片器（独立 `.jsonl` + `.done.json` + `SCHEDULEURM_PROGRESS`）、`scheduleurm` 集群派发脚本，以及在跳板机 `gpu2` 执行的零冲突合并审计与 SHA-256 证书生成器；同步在 `gpu1`/`gpu2`/HPC NFS 配齐同构 Python 3.11.15 + `botorch==0.17.2` 环境（规避 `botorch 0.18.1` JAX/NumPyro 破坏性变更）。 | 7 台节点实际消耗 `374.33` 核时、纯集群开机 `2.04` 小时完成全部 6,320 组实验（加速约 `183×`），彻底杜绝多路回收合并时的重复、丢行或损坏。 |
| **8. 出版图表与复现文档**<br>`paper/generate_figures.py`、`run_replication.py`、`REPRODUCE.md`、`README.md`、`DEV_LOG_AND_EVIDENCE_20261120.md`、`ROUTE_A_REVISION_CHANGELOG_20261122.md` | 图表生成器零硬编码直读 20 种子归档重绘全部 4 张 300-DPI 矢量图（支持 `SAASBO-cMOO`、三预算与 $\text{SE}=\text{std}/\sqrt{20}$）；同步更新一键复验脚本、全部技术文档与 `3.84 MB` 自包含集群包 `cluster/s_hetmoo_2026_cluster_bundle.tar.gz`。 | 保证代码、数据、图表、主稿、补充材料、复现说明六者 100% 同步一致。 |

---

## 七、端到端客观核验铁证清单（均可随时独立复检）

1. **Git 严格零污染隔离**：根目录 `git diff 31a475b --stat` 输出为空；`git status --short` 唯一输出 `?? s_hetmoo_2026/`。
2. **15/15 自动化单元测试全过**：本地 Windows、`gpu1`/`gpu2` 与 HPC 计算节点 `node002`（`t35003`）均 15/15 通过。
3. **真实集群调度与算力账本**：`scheduleurm` 账本（`queue.json`）独立记录 `t35003`–`t35203` 共 193 个 `done` 任务（`rc=0`）分布在 `node001..node007` 全部 7 台节点上，累计 `374.33` CPU 核时（纯集群计算壁钟 `2.04` 小时）。
4. **跳板机零冲突合并审计与本地 6/6 SHA-256 复核**：`cluster/MERGE_AUDIT_CERTIFICATE_20SEEDS.json` 证实 `6,320/6,320` 完整（`missing=0, dups=0, orphans=0, corrupt=0`），Phase 4 与 Table 3 在 seeds `4000..4019` 上 **`160/160` 逐行精确一致（`mismatches=0`）**；5 份规范 JSONL 与 `caiso_2024_hourly_sp15.csv` 本地 SHA-256 6/6 全部精确匹配：
   - `phase4_runs.jsonl`（4,800 组）：`fddea9305f068f0e9a889a69c8ba38c890ec37b5660a68b53799856f357f2179`
   - `ablations_sensitivity_runs.jsonl`（480 组）：`80fcda542a97cd4329958f03881fd8c2654ef6655a1a13393c059ea4e4807497`
   - `ed24_runs.jsonl`（480 组）：`96181d9e7814df0b6f207a2dabfa49053d9312bffbe4e7381f9305ec1174d2f8`
   - `ed24_gamma_sweep.jsonl`（80 组）：`45deb7cc563513a4e2693f6dd33147d404d29cae95247af35529cd1855185f5f`
   - `microgrid24_runs.jsonl`（480 组）：`867e6328256845f241acb74e88dd991ca799af7762689219a0aacb53a0005db4`
   - `caiso_2024_hourly_sp15.csv`（8,784 小时）：`880475b4b17eb6e5263aee887885e8084865a96890f4f82529c0d9dbb9e8d618`
5. **双 PDF 零报错零溢出终审**：
   - `paper/S_HetMOO_Operations_Research_Manuscript.pdf`：**27 页，0 报错、0 未定义引用、0 Overfull**，摘要 **197 词 / 0 数学公式**，**0 旧 10 种子数字残留**，全部 5 张主表与 4 张 300-DPI 矢量图经 PyMuPDF 逐页视觉验收通过；
   - `paper/S_HetMOO_Electronic_Companion.pdf`：**13 页，0 报错、0 未定义引用、0 Overfull**，**0 旧数字残留**，逐页视觉验收通过。
