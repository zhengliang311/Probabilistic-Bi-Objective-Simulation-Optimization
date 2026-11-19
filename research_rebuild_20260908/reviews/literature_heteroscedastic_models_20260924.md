# 异方差仿真建模与优化：一手文献及代码核查

核查日期：2026-09-24。只读论文、作者仓库及 CRAN 小文件；未安装依赖、运行算法、生成仿真响应或下载大型仓库。以下七项为核心文献，代码入口附在对应方法后。

结论：跨设计共享信息有成熟依据，但共享依赖均值结构、核函数或噪声场平滑性。已有异方差不等于已学习异方差；已知相对尺度、未知总体方差与未知完整方差函数是三个不同信息条件。所检方法可提供建模和分配参照，不能仅凭 GP 后验方差继承本项目要求的联合安全与质量保证。

## 七项核心文献

1. **Ankenman, Nelson & Staum (2010), Stochastic Kriging for Simulation Metamodeling**, *Operations Research* 58(2):371–382，DOI 10.1287/opre.1090.0754。[作者全文](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf)

   模型为趋势项加均值随机场及仿真噪声；均值场核协方差将一个设计的观测传播到其他设计。观测均值的噪声方差是 V(x)/n(x)，不同于单次仿真的 V(x)。第 2 节已知参数推导不是全篇的应用前提：第 3 节用重复响应的样本方差估计噪声，再估计均值场超参数。实际样本方差方案需要同点重复；已知 V 时可直接输入。论文说明忽略仿真噪声会损害预测，给出预测误差和分配分析；不是有限预算联合可行性保证。其一般式容纳共同随机数诱导的噪声协方差。本文的插入估计 MSE 不能理解为自动计入全部超参数不确定性。本次未核实可归属该论文且带许可的作者代码包。

2. **Binois, Gramacy & Ludkovski (2018), Practical heteroskedastic Gaussian process modeling for large simulation experiments**, *JCGS* 27(4):808–821，DOI 10.1080/10618600.2018.1458625。[作者预印本](https://arxiv.org/abs/1611.05902)

   联合估计均值 GP 与潜在对数方差 GP，均值和噪声分别通过空间核共享信息。不同点的重复数可以不同，也可没有重复；不能把经典 SK 的每点样本方差要求强加给 hetGP。重复仍有助于识别信号和噪声，并以 Woodbury 恒等式把重复数据计算压缩到不同设计数 n；所述恒等变换不是近似。制造/库存及疫情仿真例显示预测和计算收益，优势取决于噪声结构与 N/n；无重复时没有压缩收益。似然点估计没有 MCMC 的完整参数后验不确定性，不能声称总是优于正确指定的低维参数模型。

3. **Binois & Gramacy (2021), hetGP: Heteroskedastic Gaussian Process Modeling and Sequential Design in R**, *JSS* 98(13):1–44，DOI 10.18637/jss.v098.i13。[论文及复现代码](https://www.jstatsoft.org/article/view/v098i13)

   官方实现包含均值/噪声拟合、预测、更新、IMSPE 与序贯设计，可以权衡新增设计和重复评价。已实际读取 [CRAN DESCRIPTION](https://cran.r-project.org/web/packages/hetGP/DESCRIPTION) 和 [vignette R 源码](https://cran.r-project.org/web/packages/hetGP/vignettes/hetGP_vignette.R)：当前标示 1.1.9、LGPL、需要编译，使用 Rcpp；示例包含 `mleHetGP`、`predict`、`IMSPE_optim`、`crit_optim(..., crit="crit_EI")`。JSS 同时提供文章对应 R 包及复现脚本。源码/测试也可从 [CRAN 的 GitHub 镜像](https://github.com/cran/hetGP) 查看；本次未核实 `mbinois/hetGP` 作者仓库地址有效，API 返回 404，因此采用官方 CRAN 入口。

4. **Griffiths et al., Achieving Robustness to Aleatoric Uncertainty with Heteroscedastic Bayesian Optimisation**，DOI 10.1088/2632-2153/ac298c。[作者论文](https://arxiv.org/abs/1910.07779)；[作者仓库](https://github.com/Ryan-Rhys/Heteroscedastic-BO)

   MLHGP 交替拟合均值和对数噪声 GP；噪声由均值后验抽样产生的残差信息学习，并非每个新点必须先取得重复样本方差。HAEI/ANPEI 显式偏好低 aleatoric noise，目标与仅优化潜在均值、物理机会约束均不相同。合成函数及科学数据实验报告收益；论文消融也明确噪声学习依赖足够初始化数据，不能把小初始预算下的均值变化可靠地全解释为噪声。已读 `BayesOpt/MLHGP/gp_fitting.py`，确认其第二 GP 更新噪声；仓库含 `tests/test_mlhgp.py`、`bayesopt_experiments` 和 FreeSolv/soil 等入口。README 推荐 Python 3.7，requirements 固定 SciPy 1.1.0、NumPy 1.16.3 等旧依赖。完整默认分支文件树及 GitHub metadata 本次未发现许可证（license=null）；公开可读不等于已确认代码移植许可。

5. **Makarova et al. (2021), Risk-averse Heteroscedastic Bayesian Optimization**, NeurIPS 2021。[正式论文](https://proceedings.neurips.cc/paper/2021/file/8f97d1d7e02158a83ceb2c14ff5372cd-Paper.pdf)；[作者仓库](https://github.com/Avidereta/risk-averse-hetero-bo)

   RAHBO 将未知均值和方差建模为 RKHS 函数，用两个 GP 学习，每次选定 x 后取 k>1 次重复。其标量目标是均值减方差惩罚，给出有条件的 regret/样本复杂度结果；不是带约束的多目标 Pareto 组合保证。合成例、SwissFEL 调参和随机森林例展示均值—方差权衡，降低方差可伴随均值下降。已核实 MIT LICENSE、`ipynbs/rahbo-illustrative.ipynb`、YAML 配置与 `runner_files/start_experiment.py`；依赖固定 BoTorch 0.4.0、GPyTorch 1.4.1、Torch 1.7.1。

6. **Rojas Gonzalez, Branke & Van Nieuwenhuyse, Bi-objective Ranking and Selection Using Stochastic Kriging**。[作者全文及算法](https://arxiv.org/html/2209.03919v3)

   方法名是 **SK-MORS**。给定候选集合，对两个有噪声目标继续分配重复，以减少 Pareto 集误纳入/误排除；采用设计空间平方指数核借用邻近设计信息、样本均值/方差及 EHVD/Posterior Distance。论文的人工问题和供应链例显示 SK 改善包括 EQUAL/MOCBA 在内的识别性能；它研究整个 Pareto 集识别，不能直接当作“确定目标、未知机会约束、容量三组合”的同任务基线。本次全文检索及定向搜索未找到可核实作者仓库/代码许可证，不能宣称现成实现已经可运行。

7. **Rojas Gonzalez, Jalali & Van Nieuwenhuyse (2020), A multiobjective stochastic simulation optimization algorithm**, *EJOR* 284(1):212–226。[出版社正文摘要](https://www.sciencedirect.com/science/article/pii/S037722171931015X)；[作者机构全文](https://documentserver.uhasselt.be/bitstream/1942/30492/2/1-EJOR.pdf)

   **SK-MOCBA** 是另一算法：SK/Modified Expected Improvement 搜索新设计，MOCBA 再向竞争设计追加重复以辨识 Pareto 集。三个解析测试函数、不同 Pareto 几何和噪声设置中，SK 改善搜索；原论文同时报告高噪声下分配阶段效果减弱，不能只引用有利部分。其公开摘要报告五次宏重复，证据规模也不等于本项目所需的独立确认。作者实现与许可证本次未核实。SK-MORS、SK-MOCBA 不应写成 MOSEK。

## 两个实际适配问题

- **RAHBO 的方差尾部假设须单独判断。** 正文 Assumption 2 要求样本方差误差为具有已知 proxy 的 sub-Gaussian。独立数学核对：若本项目重复响应为 Gaussian，νs²/σ²~χ²ν，中心化 χ² 的矩母函数只在 t<ν/(2σ²) 有限，因而并非全局 sub-Gaussian。不能直接将该定理视为当前 Gaussian 样本方差的保证；须使用合适的方差集中界。这是适用性判断，不否认双 GP 或均值—方差目标的经验价值。
- **RAHBO 公共代码的真实调用预算需修正核算。** 已读 [bo_step.py](https://github.com/Avidereta/risk-averse-hetero-bo/blob/main/rahbo/optimization/bo_step.py)：`bo_step_risk_averse` 第 131、133 行分别调用 `objective(candidate)` 计算均值和方差，普通 `bo_step` 也如此。正式 [runner](https://github.com/Avidereta/risk-averse-hetero-bo/blob/main/runner_files/start_experiment.py) 调用此路径；[sine.evaluate](https://github.com/Avidereta/risk-averse-hetero-bo/blob/main/rahbo/test_functions/sine.py) 每调用重新生成 `repeat_eval` 个噪声响应。因此该随机示例每个相应迭代实际产生 2k 个响应；论文的每轮 k、配置的迭代数与真实评价预算不能直接等同。若适配，先一次取得同组响应再算均值/方差，并按真实调用计费。

## 对后续比较的直接含义

建模比较应先固定信息条件：同样的已知尺度、同样可用的响应与重复权限。将已知噪声关系隐藏后再让 hetGP 学习，是改变统计任务；让经典 SK 使用额外重复而不计费，是改变预算。核函数共享的是对响应表面或噪声场的结构假设，不是“相关设计可以随意互借独立样本”。

对本项目宜先将 hetGP 作为未知噪声场/均值失配情形的建模参照，分别检查均值预测、单次仿真方差估计及约束风险校准，再决定采样准则。SK-MORS/SK-MOCBA 可借鉴重复分配和 Pareto 信息共享；RAHBO/ANPEI 可借鉴风险感知采样。它们的原始成功指标与联合安全质量事件不同，不能直接替代该事件。以上为静态适用性结论；代码运行兼容性和本项目性能尚未验证。
