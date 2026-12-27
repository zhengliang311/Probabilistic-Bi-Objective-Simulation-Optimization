# OR近邻全文对标与英文应用稿

日期：2026-11-27；对应审阅版本cc2dd95。本文件在独立编辑稿中实际应用两篇已发表OR论文的组织原则，提供可直接替换的英文段落；原生产LaTeX、PDF和研究结果保持不变。英文为针对本项目原创，不复制标的论文句子。中文用于编辑定位，不进入投稿正文。

## 一、两篇标的及精读结论

### 1. Stochastic Kriging for Simulation Metamodeling

Ankenman, B., B. L. Nelson, and J. Staum. 2010. Operations Research 58(2):371–382. DOI：10.1287/opre.1090.0754。[期刊记录](https://pubsonline.informs.org/doi/10.1287/opre.1090.0754)；[12页正式排版全文](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf)。online-first为2009，正式卷期2010，本稿引2010正确。

全文按Introduction、The Metamodel、Parameter Estimation、Illustration、Conclusions展开。先解释随机仿真与响应面建模的困难；条件预测模型先行；随后把未知噪声和模型参数变成可估计对象，并讨论设计；数值研究再分别展示模型与估计的作用。模型内的小例子帮助读者理解机制，正式数值研究承担方法比较功能。

对本稿的直接启发是：先定义物理可行性与条件后验，再解释如何利用复测估计未知方差，最后说明这些估计如何改变采样。不要一开头同时抛出所有估计修正和实现细节。该文不是双目标机会约束优化的同题算法，借鉴组织不能迁移其假设或理论保证。

### 2. Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms

Salemi, P. L., E. Song, B. L. Nelson, and J. Staum. 2019. Operations Research 67(1):250–266. DOI：10.1287/opre.2018.1778。[期刊记录](https://pubsonline.informs.org/doi/10.1287/opre.2018.1778)；[29页开放作者全文](https://eprints.lancs.ac.uk/id/eprint/141688/1/GMRF4DOvS_final.pdf)。作者稿页数与期刊页数不混用。

全文先建立离散仿真决策、空间共享模型及条件更新，再发展采样准则、算法和推断；计算规模引出多分辨率扩展；数值部分分别检验有限预算表现、推断和规模。其高维概念例涉及15维、约十亿方案，不能把该方法与只面向可枚举集合的ranking-and-selection混为一类。

对本稿的直接启发是：每个模型或算法模块都说明它改变哪一个仿真决策；实验按待回答问题排列。我们借鉴的是这条读者路径，不借用其单目标最优性差距保证。当前双目标、物理机会约束和异方差共享仍需由自己的模型、分析与证据支撑。

### 3. 共同写作方式与Tan原稿的合理继承

两个标的的可迁移特征是段落功能清楚：动机先于定义，条件先于性质，算法紧接模型，实验回到已提出的问题。自然段通常先交代对象或判断，再给必要技术内容，最后解释用途。完整证明可以另置，但主文论证链不能断。

Tan原稿的“问题动机—文献—模型—算法—算例—结论”骨架仍可保留。新稿把交通专用问题抽象为一般离散机会约束双目标问题，再由两个运营模拟器展示，是合理提升。Tan已经包含未知异方差及VEPM共享，因此新增贡献应聚焦结构化纯误差学习、配置协调和更充分证据，不能写成从同方差到异方差的首次突破。

## 二、主文和EC的实际编排

保持六节骨架，调整段落内容，不为形式而重写正确公式。§1依次为运营决策、两类不确定性、现有方法与缺口、本方法思路、三项贡献和行文路线。§2按大离散域共享、异方差与复测、多目标和物理机会约束三条线组织，末段明确Tan继承。

§3只定义问题、评价对象、公共结构及条件模型。§4先给完整方法概览，再依次说明初始化、均值与方差学习、新点与复测选择、终端确认；性质紧邻所解释的步骤，长证明放EC。§5先列研究问题与共同评价规则，再给合成主结果、机制分析和两个运营实例。§6归纳实际贡献并用一段集中说明适用范围。

EC A保留模块化伪代码及输入输出；B逐一给出主文性质的条件和证明；C集中配置、模拟器、比较器适配和所有预算结果。算法定义需要的更新原则在主文保留，具体数值参数放EC。任务ID、版本历史和执行验收回执只在复现档案。

以下替换稿已经按这一路径写成。定量结果限定为本次评审核对的范围；没有新分析、没有改变原评价规则。合入LaTeX时保留原公式编号和交叉引用，在所示文献位置使用现有BibTeX键。

## 三、摘要替换稿

替换主文abstract环境。该稿不含公式，将核心方法与可靠证据放在前景；具体预算和显著性不由读者猜测。

Operational planning often requires balancing two expected performance measures while limiting the probability of a physical constraint violation. In a large discrete decision space, a limited simulation budget must support both learning across designs and replication under unknown, design-dependent noise. We develop a structured heteroscedastic simulation optimization method that shares information through public feature dictionaries. Replicated designs anchor sparse variance estimation, and a scale adjustment preserves aggregate within-design variation after pooling. The resulting surrogate coordinates new-design evaluations, replication, and confirmation of candidate Pareto solutions. Conditional update identities and fixed-sample properties explain these components. Across ten synthetic problems with up to fifty decision variables, the method reduces average infeasible recommendation rates at moderate and large budgets. At a budget of 800 evaluations, feasible hypervolume improves over homoscedastic pooling on seven of nine heteroscedastic problems after multiplicity adjustment. Emergency-department staffing and battery-microgrid dispatch studies further characterize the trade-offs among frontier quality, feasibility errors, and independent validation cost. The results show how structured variance learning and replication can improve finite-budget decisions while identifying the costs of confirmation and the limits of the resulting recommendations.

## 四、引言与贡献：直接替换现有密集组件段

### 1. 引言前四段

Operational planning problems frequently require a choice among discrete schedules whose consequences can only be evaluated by stochastic simulation. A hospital may trade staffing expenditure against patient delay, while an energy operator may trade operating expenditure against emissions. In both settings, a plan can also be unacceptable if a physical service or capacity limit is exceeded too frequently. The resulting problem is to approximate the Pareto frontier of two expected objectives subject to an individual-replication chance constraint. Evaluating only a small fraction of a large discrete decision space makes the allocation of simulation effort central to solution quality.

Two forms of uncertainty affect this allocation. Limited data leave uncertainty about mean responses at unvisited decisions, while intrinsic simulation variability determines the probability of a physical constraint violation. Replication improves the estimation of these quantities; it does not remove the physical variability of the system. A method that shares only mean information, or pools substantially different noise levels, can therefore rank candidate plans well while misclassifying their feasibility. Conversely, allocating too much of the budget to confirmation can leave useful regions of the trade-off surface unexplored.

Existing methods provide important parts of a solution. Stochastic kriging and heteroscedastic Gaussian processes model noisy response surfaces and support adaptive replication. Discrete simulation optimization exploits relationships among alternatives, while multi-objective Bayesian optimization searches for improving trade-offs. The setting considered here combines these requirements with structured, high-dimensional discrete decisions and a physical tail constraint. Our focus is how to use publicly specified structure and replicated observations together when the available budget supports accurate direct evaluation at only a limited number of designs.

We address this question with S-HetMOO, a sequential method that links structured variance learning to exploration and replication. An initial design combines replicated anchors with broader spatial coverage. A sparse variance model learns from within-design variation, and a scale adjustment preserves its aggregate pure-error information after pooling. The fitted state is synchronized before it is used for new-design acquisition. New-design search then competes with replication, and a terminal confirmation procedure concentrates remaining effort on the candidate Pareto set. This organization connects each use of simulation effort to the quality and feasibility of the final recommendations.

第三段分别引用Ankenman、Binois、Salemi及现有多目标BO文献。第四段的synchronized专指新点采集使用一致状态，避免暗示Stage 3每一步都重新拟合。算法简称的全称使用当前已定义的题名与宏，不额外创造缩写。

### 2. 三项贡献

Our first contribution is a structured approach to variance learning under sparse replication. Public feature dictionaries permit information sharing across designs, replicated anchors separate within-design variation from mean-model error, and an exact scale adjustment preserves aggregate pure-error sums of squares after pooling. These components address complementary estimation problems rather than treating all residual variation as simulation noise.

Our second contribution is a coordinated allocation procedure for probabilistically constrained bi-objective search. The procedure compares new-design search with replication and uses the remaining budget to confirm prediction-distinct candidate solutions. Conditional update identities and fixed-sample analyses explain the information supplied by these operations; their combination defines an implementable adaptive policy.

Our third contribution is an empirical characterization of the resulting quality–risk trade-off. Synthetic problems vary structural alignment and noise behavior, and two operational simulation studies examine staffing and dispatch decisions. Comparisons and component ablations report feasible hypervolume, feasibility errors, and evaluation effort together, distinguishing gains in frontier quality from changes in the reliability and size of the returned set.

### 3. 行文路线

Section 2 positions the method within simulation optimization, heteroscedastic metamodeling, and multi-objective search. Section 3 defines the optimization problem and the conditional prediction model. Section 4 develops the estimation and allocation procedures, and Section 5 evaluates their finite-budget behavior. Section 6 concludes. The electronic companion provides the algorithmic details, proofs, experimental specifications, and complete results.

## 五、文献综述与创新定位的定点替换

### 1. 大离散域段：替换“indispensable”的排他判断

When the simulation budget covers only a small fraction of the decision space, relationships among designs can make each observation informative beyond the sampled alternative. Spatial models for discrete simulation optimization provide one route to such sharing, including Gaussian Markov random fields coupled with sequential sampling. Our method uses publicly specified feature dictionaries to represent structure in both mean responses and design-dependent variance. The relevant distinction is the information shared and the decisions supported by the model, rather than whether an alternative can be enumerated in principle.

此段引用Salemi及相关离散共享文献；不要把其方法简单标作“Moderate / Enum.”。若保留文献定位表，按主要贡献和与本问题的关系列示，具体软件配置另放EC。

### 2. qNEHVI与qLogNEHVI句子

Noisy expected hypervolume improvement integrates uncertainty in the latent Pareto frontier, whereas logarithmic reformulations improve the numerical behavior of improvement-based acquisition functions. We use the qLogNEHVI implementation in BoTorch as one comparator.

分别对应[Daulton等2021官方全文](https://proceedings.neurips.cc/paper_files/paper/2021/file/11704817e347269b7254e744b5e22dac-Paper.pdf)和[Ament等2023官方全文](https://papers.nips.cc/paper_files/paper/2023/file/419f72cbd568ad62183f8132a3605a2a-Paper-Conference.pdf)。不要把某次实现使用的同方差代理写成整个采集函数家族的能力限制。

### 3. 物理机会约束与本研究缺口

For the problem considered here, feasibility concerns the distribution of an individual simulation response, rather than only the uncertainty in its estimated mean. Both the conditional mean and the design-dependent scale therefore influence the physical feasibility boundary. This requirement motivates joint mean and variance learning and a sampling policy that can revisit a design when additional observations are valuable for either objective prediction or feasibility assessment.

此段以本问题为中心，避免“现有方法通常只能……”式笼统贬低。非正态情况下还涉及尾形，放在随后残差校准机制中具体说明。

### 4. Tan来源在方法谱系中的放置

在相关工作最后一段或POSLS-KG比较器说明中明确：Tan既有未发表稿件／Matlab实现已包含VEPM式未知方差共享，本项目继承了哪些组件，新增了哪些结构估计与分配机制。这里不生成虚构作者、年份或发表信息。利用项目内真实Word资产的题名和作者信息形成可核对来源条目，再引用该条目；算法组合来源与其他已发表组件文献分开。

## 六、方法与理论之间的桥接段

### 1. §3到§4

The preceding model describes prediction conditional on the selected features and estimated covariance parameters. A sequential algorithm must also learn these quantities and decide where additional observations are most useful. We next describe the initialization, estimation, and allocation procedures that implement this model. Each conditional update is evaluated at the current fitted state, while the allocation policy determines how that state evolves as observations accumulate.

### 2. 方差模块的解释性主题句

The variance estimator must distinguish intrinsic simulation variation from errors in the estimated mean. Replicated observations provide direct within-design information for this purpose, while structural sharing extends that information to sparsely sampled and unvisited designs. The following adjustments address estimation at small replication counts and preserve the aggregate pure-error scale after pooling.

此段放在具体统计修正前，使读者先理解各部件共同服务的目标。现有数学定义、纯误差恒等式及假设保留，不用编辑稿替代证明。

### 3. 新点与复测模块的解释性主题句

An additional simulation run can expand the explored trade-off surface or improve inference at an existing design. The acquisition procedure evaluates these two uses of the budget using the current surrogate. Replication is valuable when reducing predictive uncertainty or improving variance information can change subsequent search or feasibility decisions; new-design evaluations are valuable when they reveal promising parts of the trade-off surface.

保留主文中实际使用的尺度、归一化和比较规则。此段不宣称采集值就是统一终端效用的精确最优控制解，也不将条件秩一公式扩大为整个策略的最优性证明。

### 4. 形式化材料的准确一句话

Selected scalar algebraic components of the analysis are additionally checked by formal and symbolic scripts supplied with the reproducibility materials; the assumptions and complete mathematical arguments are stated in the electronic companion.

如需更详细说明Rat、有限数表和数值测试，留在复现材料，主文不罗列版本、回执或“零问题”数量。

## 七、实验组织与结果解释替换稿

### 1. §5开头：研究问题先行

The numerical study examines three questions. First, does structured variance learning improve the quality and feasibility of the recommended Pareto approximation under limited simulation budgets? Second, how do replication and terminal confirmation change the balance between frontier coverage and recommendation reliability? Third, how do these effects depend on structural alignment, noise behavior, and the evaluation budget? Synthetic problems isolate these mechanisms, and two operational simulation studies examine their combined effect on staffing and dispatch decisions.

随后接原有共同协议、方法名单、预算与评价定义。合成九个总策略与工程十个总策略在此统一计数，不在摘要重复“全部几种”。解析可行性与工程独立场景评估的区别在原协议处保留。

### 2. 合成主要发现

At a budget of 800 evaluations, S-HetMOO attains a mean normalized feasible hypervolume of 93.61% and a mean infeasible recommendation rate of 1.09%, compared with 88.57% and 4.62% for homoscedastic pooling. Hypervolume improves significantly on seven of the nine heteroscedastic problems after Holm adjustment. The unreplicated variant achieves a higher mean hypervolume of 95.45%, with a higher mean infeasible recommendation rate of 1.94%. These results identify a trade-off between expanding the returned frontier and allocating observations to improve its reliability.

这些是N=800的既有汇总，不新增跨题统一显著性检验。逐题结果仍由完整表格呈现，RZDT2/5未过校正及低预算R1风险优势保留在对应讨论。

### 3. 微电网解释

At a budget of 500 evaluations, S-HetMOO has a mean strict feasible hypervolume of 0.00815 and the lowest mean infeasible recommendation rate, 30.17%, among the ten policies. Homoscedastic pooling and the unreplicated variant attain higher mean hypervolumes of 0.01171 and 0.00967, respectively. At 800 evaluations, S-HetMOO attains a mean strict feasible hypervolume of 0.01144, exceeding the means of the six external comparators, although none of these pairwise differences remains significant after the prespecified Holm adjustment. Pooling and the unreplicated variant retain better outcomes on both strict hypervolume and the mean violation metric at this budget.

The size of the returned set also affects validation effort. At 800 evaluations, S-HetMOO returns 4.85 plans on average, compared with 12.55 for the unreplicated variant. With 1,000 independent validation scenarios per plan, this reduces mean validation effort by 61.4%. The reduction accompanies a different returned frontier, so it represents a quality–coverage–cost trade-off rather than a comparison at equal frontier quality.

62.4%的跨版本改善留在修订档案；发表正文描述现行方法，不叙述旧版本修复成绩。该写法保留正面风险／成本结果，也明确N=800内部比较器优势和外部未显著结果。

### 4. 工程预算趋势与急诊限制

Mean strict feasible hypervolume increases across the three prescribed budgets in both operational studies: from 0.3671 to 0.5327 and 0.5707 for emergency-department staffing, and from 0.00734 to 0.00815 and 0.01144 for microgrid dispatch. The improvement in mean hypervolume does not imply monotone improvement in every reliability measure. In the staffing study at 800 evaluations, the mean infeasible recommendation rate remains 25.87%, and only 30% of runs return an entirely feasible set. Joint reporting of these outcomes is necessary to assess what the larger budget achieves.

原有最坏运行指标和统计比较仍在表中保留。正文可进一步用一段解释为什么模型尾部和候选确认仍有限；若当前证据不能区分原因，就把它称观察到的限制，不补写未经诊断的因果故事。

## 八、结论替换稿

This study develops a structured heteroscedastic approach to probabilistically constrained bi-objective simulation optimization over large discrete decision spaces. Its central idea is to use cross-design structure and replicated pure-error information jointly, then allocate the simulation budget between discovering trade-offs and confirming candidate solutions. The analysis explains selected estimation and update properties, and the numerical study characterizes the resulting finite-budget decisions.

The results show that structured variance learning and replication can improve the balance between feasible frontier quality and recommendation reliability. They also show why neither hypervolume nor the number of returned solutions is sufficient on its own. An unreplicated policy can cover more of the frontier, while confirmation changes both the reliability of the returned set and the cost of independent evaluation. The operational studies make these differences explicit in staffing and dispatch decisions.

The empirical scope is determined by the structures, noise distributions, and simulators examined. The adaptive method does not inherit all guarantees of its fixed-sample reference analyses, and residual feasibility errors remain in the operational studies. The reported comparisons therefore establish performance in the specified settings rather than universal dominance or exact recovery of a feasible Pareto frontier. These observations identify the circumstances in which additional variance information is most useful and where the current modeling and allocation choices remain limiting.

此处集中一次说明范围，不在每个贡献段重复免责声明。结论不承诺无边界新实验，也不以投稿或验证记录作为研究成果。

## 九、整合时的最终对应

直接替换摘要、引言和上述定点段落；保留现有正确公式、全表、图和统计标准。主文表格按OR投稿格式统一移到参考文献后，章节中的引用位置保持。EC修正等号条件、补齐真实缺失简称；证明和配置不因精简主文而删除。

本稿完成的是组织逻辑与英文段落的实际编辑应用，尚未覆盖或编译生产论文。正式整合后只需对受影响引用、数值语义、页数和排版做一次必要核对。完整科学评审与分阶段方案已分别给出，写作修改本身不触发新仿真。
