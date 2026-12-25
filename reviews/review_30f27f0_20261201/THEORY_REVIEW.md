# OR-v12 理论、实现与符号差分审阅

审阅对象：`30f27f0`，相对 `9be3b7c` 及上轮独立审阅副本。日期：2026-12-01。

## 判断

本轮 M1–M7 的实质修改正确，补全了实际算法描述并降低了统计措辞的歧义。新增尾校准公式与生产程序一致；第 4 个信赖域的正常回退分支、复制评分的强池化条件、纯误差锚点的作用以及 `r0=3` 的固定样本参考定位均已准确表达。本次没有发现由这些修改引起的数学错误、算法实现错误或需要重新运行优化实验的证据。

尚需修正的是小范围文档问题：常数表新引入的四个一次性记号未纳入语义登记；新增四项尾形状条件仍挤在一个长行内；修改报告中两处源码定位不准确。这些不影响实验结果，应在排版与档案整理时一次处理。

## 审阅依据与边界

本次逐项对比 `paper/or_v11_20261201/`、`paper/review_revision_9be3b7c_20261201/` 与 `paper/or_v12_20261201/` 的相关源文件，并读取 `s_hetmoo/surrogate.py` 和 `s_hetmoo/acquisition.py` 中对应实现。理论复核集中于真实变动：尾校准定义、常数、信赖域分支、复制评分条件及相关解释。对于本轮未改动的概率证明、UK 恒等式和形式化证明，沿用已完成的上轮逐项审阅，不再次运行 Lean、SymPy、pytest 或数值试验。

因此，本文所说“未发现新增数学错误”有具体范围；不是把原有成功回执冒充本次全流程证明。以下所有文件位置均相对于项目子目录 `s_hetmoo_2026/`。

## 正确且应保留的修改

### 1. 新增尾校准定义准确对应生产规则

`paper/or_v12_20261201/ec_appendix_a_algorithms.tex:179–194` 与 `s_hetmoo/surrogate.py:1276–1325` 的对应关系完整：

- 仅使用单次评价设计，避免对复制均值进行分布形状估计；筛选条件为 LOO 总预测方差扣除内在方差后不超过内在方差，内在方差下界为 `1e-8`。
- 保留样本少于 25 时使用 Gaussian 参考；其余残差先除以 LOO 标准差，再中心化并除以分母为 `m-1` 的样本标准差加 `1e-12`。
- 上分位水平确为 `min((m+1)(1-alpha)/m, 0.985)`，不是普通的 `1-alpha` 样本分位水平；线性插值的次序位置 `1+(m-1)p` 与实现的分位数定义一致。
- 第三矩大于 `0.35`、上下分位和大于 `0.25`、上下尾跨度比大于 `1.75`，以及上分位大于 Gaussian 参考，这四个条件与代码一致。
- 权重 `m/(m+25)`、Gaussian 起点及 `+0.38` 的上界与代码一致；未满足条件时返回 Gaussian 参考。

主文 `main_sec1_to_4.tex:298` 的 “sample-size-adjusted empirical upper quantile” 因而比原来的 “empirical (1-alpha)-quantile” 更准确。这是对已执行方法的完整披露，不是新增校准算法，不要求重算数据。

这些条件说明算法何时启用一个右尾形状修正。它们不构成对真实右偏分布的统计检验，也不能替代独立同分布经验分位数的概率保证。当前正文没有把它们提升为这种保证；EC B:209 集中说明插值分位数与独立样本广义逆分位数参考的区别，位置合理，无需到各段重复限制语句。

### 2. 第 4 个信赖域的回退条件补足正确

`ec_appendix_a_algorithms.tex:104` 现在说明，前三个区域使用标量化；至少三个已访问设计的预测可行概率达到 `0.55` 时，第 4 个区域采用多样性选择，否则使用其标量化方向。

这与 `acquisition.py:149–183` 一致。在默认四区域配置下，进入第 4 个区域之前已有前三个区域的中心，因此源码中的 `chosen_centers` 条件自然成立。源码还对多样性候选使用 `0.45` 概率阈值，并以目标排序减去距离奖励选择中心；本次补写没有错误地将多样性区域说成始终存在，也没有改变这些参数。现稿该句的目的在于交代正常回退条件，达到了目的。

### 3. “强池化”替代“证实同方差”是必要且准确的修正

`main_sec1_to_4.tex:271`、`ec_appendix_a_algorithms.tex:175` 与 `acquisition.py:513–526` 一致：当约束方差模型的收缩权重不超过 `0.1`，且复制锚点不少于 20 个，方差信息权重设为零、复制得分乘以 `0.35`。这是拟合状态与分配规则，不能据此声称真实响应已经被证明同方差。

“The constraint-variance fit has strong pooling” 保留了抑制不必要复测的机制，又不把工作规则写成检验结论。源代码仍有历史注释和局部变量名 `hom_confirmed`，但执行条件没有歧义；无需为了注释再修改受保护的求解器或重新验证实验。

### 4. 纯误差锚点与初始化复制数的理论定位正确

主文 `main_sec1_to_4.tex:186` 把“学习异方差一般必须使用纯误差锚点”改为“纯误差锚点分离设计内变异与均值模型拟合误差”，直接表达所采用构造的作用，避免把一种方法写成一般必要条件。

同一段将 `r0=3` 的理由限定为固定计数、覆盖约束下的方差效率比较。Proposition 1 仍明确约束 `3m_min <= B_pe < 4m_min`，比较的是固定高斯锚点的平均校正 log-variance 目标，而不是完整自适应优化的全局最优配置。正文实验段也改称 empirical sensitivity comparison。因此理论与实验各自支持的层次已分开，不应再扩展为更强最优性命题。

### 5. 平方和校准改名和证明说明一致

主文、Algorithm 1、Proposition 2、EC B.3 及证明标题现在统一为 weighted within-design sum-of-squares calibration / identity。该术语准确描述后收缩对数平移保留观测聚合纯误差规模的作用，数学内容不变。EC B 相对上版仅改这两个标题；没有以改名掩盖证明前提变更。

`S_HetMOO_Proofs.lean` 相对上版无内容变动。忽略换行风格后，`verify_symbolic_proofs.py` 只将说明改成 “closed-form derivative with a continuous zero-distance extension”。这一表述比原先“在零距离处完成奇点消除验证”精确，因为其符号求导在正距离变量域展开，封闭式在零距离具有连续延拓。无需为说明文字再次执行矩阵抽样或形式化证明。

## 需要完成的有限修订

### T1：常数表的四个新记号与“388 对象”口径

`ec_appendix_a_algorithms.tex:290` 新增参数行引入 `m_{tail,min}`、`u_max`、`kappa`、`Delta q_max`，但 `SCOPED_SYMBOL_REGISTER.md` 的新增区只有 M217–M223，未登记这四个常数。M218 表示实际保留样本数，并不等于最小样本数；其余三个新记号也没有对应对象行。

这不导致公式算错，但“所有数学符号均完整统计”目前不能只由 388 行登记表推出。最简改法是避免给仅在总参数表出现一次的常数再造记号：把该行的符号单元格改为普通英文 `Tail-rule constants`，并在解释单元格按顺序写明 minimum sample size、quantile-level cap、asymmetry thresholds、blend pseudocount、maximum correction。正文已经逐项给出了这些数值与作用，无需增加四个公式或新记号。若保留这些记号，则需要补四行登记并同步计数；两种方案择一即可。

建议英文说明：

> The retained-sample threshold and blend pseudocount are both 25. The upper quantile level is capped at 0.985, and the upward correction is capped at 0.38 above the Gaussian reference. The asymmetry conditions are specified immediately before Eq. (A.7).

### T2：四项形状条件适合逐行显示

`ec_appendix_a_algorithms.tex:188` 的四项条件全部正确，但第三项包含分式与 `max`，挤在一个连续段落中，仍不符合用户要求的“一条公式一行”与机制解释优先。

建议保留当前数学内容，将四个不等式放入一个无编号 `aligned` 显示块，每行一个条件；前后用连续英文解释。这是版式与可读性改进，不能改阈值、称其为分布检验，或为追求整数公式数而保留拥挤排版。

建议前导与承接句：

> An upward correction requires all four conditions below. Together they identify positive third-moment asymmetry, a larger upper-tail displacement, and an upper quantile above the Gaussian reference.

> When these conditions hold, the empirical upper quantile receives weight proportional to the number of retained residuals. The cap limits its effect on the physical-risk estimate.

若新增一个显示块，登记总数相应从 78 变为 79；这是排版块数变化，不是新增定理或新算法。

### T3：修改报告的两处源码定位勘误

`Revision_Report_9be3b7c_to_ORv12_20261201.md:31` 将函数写成 `_calibrate_constraint_quantile`，实际函数是 `surrogate.py::_calibrate_tail_quantile`，定义在第 1276 行。

同报告第 33 行将第 4 个区域分支归给 `optimizer.py`。优化器调用该机制，但直接实现位于 `acquisition.py::DiscreteTrustRegionBank.update_centers_and_radii`，相关代码为第 149–183 行。修改为直接实现定位即可；不需要新报告、新哈希或重新审计求解器。

## 数量记录的准确含义

本次对当前文件作了静态计数：语义登记表确有 388 行；自动目录有 37 个记号组、53 个登记简称；七个指定 TeX 源文件中的显示数学环境共 78 个，其中主文 21 个，EC A 22 个、B 28 个、C specs 3 个、C tables 4 个。

这三个量分别是“人工登记的语义对象族”“按既定正则识别的显示数学块”“人工选定、按阅读顺序扫描的技术简称”。78 不是所有行内数学表达式的数量；53 不是脱离人工名单的全文自动发现数；37 更不是独立符号总数。当前自动目录已经注明这些范围，措辞正确，应保留。T1 反映的是新增表格与人工登记的小范围不同步，而非任何数学恒等式失效。

删除已不再展示的比较器后移除 M216 的专用局部偏离记号、以及 POSLS-KG/VEPM 两个简称，就现有展示文本而言没有产生悬空公式或缺失推导。是否应在论文保留方法谱系归因，是独立的学术披露判断，不能由“禁词扫描为零”回答；应交由总审阅结合原始稿件与投稿政策判定。

## 理论贡献与收口建议

这篇论文应把贡献放在纯误差锚定的结构化方差共享、响应通道各自的均值子空间、以及有限预算下探索—复测—确认的联合设计。UK 条件恒等式、固定样本方差比较、稀疏估计参考界及可行超体积误差分解共同解释其机制。无需把已知统计工具分别包装成新的理论发明，也无需因为它们不是全流程渐近收敛定理而反复自我否定。

完成 T1–T3 后，本轮理论差分即可收口。没有增加 `N=1000`、修改分配策略、补一轮算法试验或重做已有证明审查的理由。论文改进的下一步应集中在总审阅发现的统计披露、方法谱系、图表与叙事问题，而不是继续扩展理论验证。
