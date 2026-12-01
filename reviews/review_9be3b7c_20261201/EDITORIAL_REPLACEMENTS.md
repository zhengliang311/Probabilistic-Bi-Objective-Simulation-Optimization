# OR-v11 文献定位与投稿信的可直接应用修订

审阅基线：`9be3b7c`；日期：2026-12-01。以下只改学术表述与投稿信，不改算法、实验数据或评价标准。原成稿保持不动，供本轮独立修订副本应用。

## 1. 投稿信替换稿

> 作者署名、通讯作者联系方式、是否同时在其他期刊审理、作者同意、利益关系和代码公开时间均须由作者提供事实。以下方括号是未完成的投稿信息，不是已核实声明。投稿信给编辑，可写真实作者信息；盲审主文继续遵守匿名规则。

Dear Area Editor,

Please consider our manuscript, “Structured Heteroscedastic Multi-Objective Simulation Optimization with Chance Constraints over High-Dimensional Discrete Spaces,” for publication in the Simulation area of *Operations Research*.

The paper studies how to use a limited simulation budget to approximate a feasible Pareto frontier when decisions are discrete, response means and variances are unknown, and feasibility is defined by the probability of a physical exceedance. We develop S-HetMOO, which connects structured variance learning, response-specific mean prediction, and sequential allocation between new designs and replications. Replicated observations anchor the intrinsic variance estimates; the resulting uncertainty models guide both search and terminal confirmation. Conditional kriging identities and fixed-sample results explain the component mechanisms, while numerical experiments evaluate the complete adaptive procedure.

The empirical study covers ten synthetic problems and two operational simulators with common evaluation budgets and paired random seeds. It examines feasible hypervolume, distances to reference frontiers, recommendation reliability, and validation cost. The results identify benefits of variance sharing on heteroscedastic problems and quantify the coverage–reliability trade-off with unreplicated search. Constant-variance and permuted-structure controls, together with an operational case involving point-mass responses, delineate the conditions under which these mechanisms are useful.

We disclose the direct relationship to an unpublished working manuscript, cited anonymously in the review manuscript. That precursor already studied probabilistically constrained bi-objective simulation optimization and introduced the linear-belief and variance estimation parametric model (VEPM) approach. The present work develops a substantially different statistical and allocation procedure: pure-error-anchored structured variance learning, response-specific anisotropic universal kriging, explicit competition between exploration and replication, and demand-driven terminal confirmation. The experimental study extends the earlier RZDT problem lineage and adds high-dimensional structural tests and two operational simulators. An adapted implementation of the precursor is retained as the POSLS-KG (VEPM) comparator. We can provide the unpublished precursor and a detailed relationship statement to the editor.

[Insert the authors’ confirmed statement concerning prior publication and concurrent submission.]

[Insert the authors’ confirmed financial interests and other relevant competing interests, or their confirmed absence.]

[Insert the authors’ confirmed submission approval and the intended availability of code, processed data, and supporting materials.]

Thank you for considering our manuscript.

Sincerely,

[Corresponding author, affiliations, and contact details]

## 2. 主文可直接替换的五处表述

文件：`main_sec1_to_4.tex`。下面属于保持事实含义的组织精简，不改变数学假设或真实限制。

### 2.1 引言的第二项贡献：删去解释自己为什么分层的辩解句

将从 `The allocation contribution is ...` 起的整段替换为：

```latex
The allocation contribution is a fully specified exploration--replication--confirmation procedure. The replication rule combines conditional mean-uncertainty reduction, local variance uncertainty, and frontier relevance. Terminal confirmation combines a one-sided empirical-surrogate safeguard, a working log-variance precision update, and empirical exceedance evidence. Conditional universal-kriging identities and fixed-sample results characterize the component mechanisms; the experiments evaluate their combined effect on the quality and reliability of the returned Pareto approximation.
```

保留“条件恒等式、固定样本结果、完整自适应程序经验评价”的区别，但不再单独说 `This separation makes clear ...`。详细适用条件仍在对应公式和理论结果处。

### 2.2 综述第一小节：删除重复的软件防御句

删除：

> These software resources support experimentation, while the convergence statements belong to the individual algorithms and their assumptions.

前句已经把 Cooper 的算法结果与 PyMOSO/SimOpt 软件作用分别归属，该句不再增加内容。保留此前带引用的两句话。

### 2.3 综述第二小节：用实际连接取代“哪些不是新的”

将末句替换为：

```latex
Together, these choices connect sparse variance estimation and response-specific mean prediction to the allocation of a common simulation budget.
```

替换的是 `The contribution lies in ... neither anisotropic kernels nor replication identities alone are new.`。已有文献段已明确工具来源，无需在每个贡献段再次否定其新颖性。

### 2.4 综述第三小节：减少提前重复理论限制

将 Massart 句替换为：

```latex
The independent-sample quantile result of \citet{Massart1990} provides a reference for the residual-quantile construction developed in Section~\ref{sec:methodology}.
```

仅在方法/定理处保留“自适应残差使用是工作规则，不能直接获得独立样本定理保证”的必要数学区别；如果方法/EC没有就地说明，则不得单独删掉原限制句。

### 2.5 Tan 谱系：与投稿信同一口径

将末段中 `The comparison also retains ...` 至其段尾替换为：

```latex
The direct unpublished precursor studies probabilistically constrained bi-objective simulation optimization with linear beliefs and a variance estimation parametric model (VEPM) \citep{Anonymous2023Working}. We retain an adapted implementation as a comparator, using the descriptive label \emph{parametric-output-surface linear-belief knowledge-gradient policy}, abbreviated \texttt{POSLS-KG (VEPM)}. The EC specifies its adaptations. Our method develops structured variance sharing, response-specific mean prediction, and explicit exploration--replication--confirmation allocation within this problem setting.
```

依据：Tan 原 Word 的引言式(1)已经定义双目标期望最小化与响应超限概率约束；其摘要已经讨论未知异方差，数值节已有 RZDT1/2/5 与 IGD 轨迹。新贡献应集中在当前统计和配置方法以及扩展证据，而非重新声称这些问题要素首次出现。

## 3. 修订报告的一个精确措辞

将“59条已核实 DOI + 12条正式无 DOI”改为“71条题录中59条列入已核实 DOI；其余12条保留已核实的正式题录或未发表来源说明，不补写未经核实的 DOI”。没有列 DOI 不等于已经证明出版记录不存在 DOI。不要为这个措辞问题重启71篇元数据核查。

## 4. 不应改动的合理内容

- 保留 Gelbart 的二项成功概率建模先例；不恢复“此前概率约束只是均值约束”的错误对比。
- 保留 Cooper 的局部有效集、R&S 的枚举备选、GMRF 的大离散域及 hetGP 的复制配置之间的实质区别。
- 保留常方差、结构置换和微电网的反例，但集中于结果解释/讨论，不在每个机制段重复。
- 保留图中样本数、裁切、不可计算 GD/IGD、诊断成本的准确信息；它们属于图表解释，不是可删的内部工程日志。
- 原两篇 OR 标的中采用的段落逻辑、问题导向和统计图示原则可借鉴，不能复制其原句、图形或把其定理移植到本方法。
