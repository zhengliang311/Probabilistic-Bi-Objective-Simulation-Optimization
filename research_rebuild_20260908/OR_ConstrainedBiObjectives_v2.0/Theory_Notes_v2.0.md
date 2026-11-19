# 理论附录 v2.0：已完成的基础推导与必须另证的核心目标

日期：2026-09-08。对应 `Research_Plan_v2.0.md`。

**状态约定：**T1–T8 是本文在明确条件下给出的完整基础论证，若干是标准方法的具体应用，不作为新颖性主张。N1–N3 是研究目标，不是已证定理。本文件没有证明完整拟议算法的最优样本复杂度。引用编号对应 `References_v2.0.md`。

## 记号

\(\mathcal F_t\) 为第 t 次观测后的全部历史；\(x_t\) 对 \(\mathcal F_{t-1}\) 可测；\(\mathcal X\) 为有限精确设计集。\(h(x)\in\mathbb R^M\) 是预先声明的字典。\(\alpha\) 是物理违约概率，\(\delta\) 是统计覆盖失效概率。\(p_\theta(x)\) 表示事件概率；\(f_\theta(g\mid x)\) 表示响应密度，二者不混用。\(q_{t-1}\) 是规范化的观测前预测密度。

## T1. 可逆基变换不会凭空增加预测信息

**命题。** 对 \(Y=H\beta+\epsilon\)，取可逆矩阵 A，令 \(\widetilde H=HA\)、\(\widetilde\beta=A^{-1}\beta\)。把原先验、参数约束和惩罚分别作推前／拉回变换，则两个模型的响应分布与预测分布完全相同。

**证明。** 对任意参数和设计，\(\widetilde H\widetilde\beta=H\beta\)。似然逐参数相同。变换后的先验是原参数在 \(A^{-1}\) 下的推前，因此对任意响应事件积分所得概率相同。后验由相同似然及正确变换的先验构造，预测积分也相同。惩罚形式应为 \(P(A\widetilde\beta)\)，而非机械保留 \(P(\widetilde\beta)\)。证毕。

**解释。** 正交化可以改善数值计算和表述，但若严格只是可逆变换，不改变可获得的信息。ℓ1 稀疏性不是任意旋转不变的；旋转后使用同样 ℓ1 惩罚是在改变模型偏好。近正交特征选择与响应正交投影是不同机制。

## T2. 小支持互补性的一个充分条件

设 H 的每列经验二范数为 \(\sqrt n\)，令 \(G=H'H/n\)、\(\mu=\max_{j\ne k}|G_{jk}|\)。对任意列集 S，\(|S|=s\)，有

\[
1-(s-1)\mu\le\lambda_{\min}(G_{SS})
\le\lambda_{\max}(G_{SS})\le1+(s-1)\mu.
\]

**证明。** G_SS 的对角均为 1，每行非对角绝对值之和不超过 (s−1)mu。Gershgorin 圆盘定理将其全部特征值包含在上述区间。证毕。

**边界。** 这是便于理解的充分条件，可能很保守；不是必要条件。单一选中支持的正定性也不等于 Lasso 误差锥上的 RE。M>n 时全 Gram 必奇异，但小支持仍可能良态。抽样几个支持只能作诊断，不证明所有支持满足该条件。

**反例。** 在均匀 \(\{-1,1\}^d\) 上，h1=x1、h2=x2 正交；只在 x1=x2 的不同精确设计上采样，二者完全共线。完整键从未重复仍不能防止特征信息退化。

## T3. 可预测噪声下的条件稀疏均值误差

### T3a. 确定性基本界

设 \(Y=H\beta^*+u\)，\(\beta^*\) 的支持 S 大小不超过 s；定义

\[
\widehat\beta\in\arg\min_\beta
\frac1{2n}\|Y-H\beta\|_2^2+\lambda\|\beta\|_1.
\]

本命题为简化记号对所有坐标惩罚；实际非惩罚截距需在其条件子空间另行处理。假设

\[
\|H'u/n\|_\infty\le\lambda/2,
\]

并且对锥 \(\mathcal K(S)=\{v:\|v_{S^c}\|_1\le3\|v_S\|_1\}\)，

\[
\|Hv\|_2/\sqrt n\ge\kappa\|v_S\|_2\quad(\kappa>0).
\]

则

\[
\|H(\widehat\beta-\beta^*)\|_2^2/n
\le9s\lambda^2/\kappa^2,
\qquad
\|\widehat\beta-\beta^*\|_1\le12s\lambda/\kappa^2.
\]

**证明。** 记 v=beta_hat−beta*，用最优性与 score 条件，

\[
\tfrac1{2n}\|Hv\|_2^2
\le\tfrac\lambda2\|v\|_1+
\lambda(\|\beta^*\|_1-\|\beta^*+v\|_1)
\le\tfrac{3\lambda}{2}\|v_S\|_1-
\tfrac\lambda2\|v_{S^c}\|_1.
\]

左侧非负，得到锥约束。设 a=\|Hv\|/sqrt n，则
\(a^2\le3\lambda\sqrt s\|v_S\|_2\le3\lambda\sqrt s\,a/\kappa\)。
若 a=0，RE 与锥推出 v=0；否则除以 a，得到预测界。
再由 \(\|v\|_1\le4\sqrt s\|v_S\|_2\le4\sqrt s\,a/\kappa\) 得 ℓ1 界。证毕。

### T3b. 固定预算下的概率事件

若 \(u_t=r(x_t)+\epsilon_t\)，\(|h_j(x)|\le K\)，且

\[
\mathbb E[e^{a\epsilon_t}\mid\mathcal F_{t-1}]
\le e^{a^2\bar\sigma^2/2}\quad\text{对所有 }a\in\mathbb R,
\]

则固定 n 时，以至少 1−delta 的概率，

\[
\|H'\epsilon/n\|_\infty
\le\bar\sigma K\sqrt{2\log(2M/\delta)/n}.
\]

**证明。** 对固定 j，h_j(x_t) 可预测，条件矩母函数给出增量 h_j(x_t)epsilon_t 的次高斯尺度不超过 bar_sigma K。迭代条件期望和 Chernoff 界得到两侧尾界 \(2\exp[-na^2/(2\bar\sigma^2K^2)]\)。对 M 列联合界即可。选择 x_t 可以依赖过去响应，无须条件化于完整自适应设计矩阵。证毕。

若已知 \(\|H'r/n\|_\infty\le b_r\)，可取

\[
\lambda=2\bar\sigma K\sqrt{2\log(2M/\delta)/n}+2b_r.
\]

若 b_r 未知，不可把估计的残差误差当成已知上界。要保证所有预算时刻，需用预声明 delta_n 的可求和分配或时间一致边界，不把固定 n 结论直接搬过去。[C03,C19]

### T3c. 从预测误差到全域误差没有免费的一步

在参考函数 \(\mu(x)=h(x)'\beta^*+r(x)\)、\(\sup_x|r(x)|\le b_\infty\) 下，

\[
\sup_x|h(x)'\widehat\beta-\mu(x)|
\le K\|\widehat\beta-\beta^*\|_1+b_\infty
\le12Ks\lambda/\kappa^2+b_\infty.
\]

因此统一误差的这个简单上界是 s*lambda 量级，不是经验 L2 误差的 sqrt(s)*lambda 量级。希望更紧必须引入决策方向杠杆、局部覆盖或其他条件。机会约束不能只用平均预测率替代全域／推荐区域保证。

**不能直接移植的对象：**方差回归的平方残差噪声、联合非凸位置—尺度拟合、选后模型置信区间、任意重尾响应。它们需要新的集中与识别论证。

## T4. 高斯位置—尺度 Fisher 正交与均值污染可以同时存在

设单个 G 在给定 x 下为 \(N(\phi'\beta,e^{\psi'\gamma})\)，sigma²=e^{psi'gamma}，Z=(G−mu)/sigma。其得分为

\[
s_\beta=\phi Z/\sigma,\qquad
s_\gamma=\tfrac12\psi(Z^2-1).
\]

因为 E Z²=1、E(Z²−1)²=2、E[Z(Z²−1)]=0，Fisher 信息为

\[
I(x)=\begin{pmatrix}
\phi\phi'/\sigma^2&0\\
0&\psi\psi'/2
\end{pmatrix}.
\]

**证明。** Fisher 为得分外积的期望，逐块代入上述标准正态矩即可。证毕。

这只是模型正确下的期望局部参数正交。若使用预测均值 m，仍有

\[
\mathbb E[(G-m)^2\mid x]=\sigma^2(x)+(\mu(x)-m(x))^2.
\]

因此 Fisher 交叉块为零不等于有限样本中残差自动无污染。采用联合似然是处理问题的模型路线，而不是消灭信息需求的代数捷径。[C15]

对 Bernoulli logistic 模型，得分为 psi(B−p)，Fisher 为 \(p(1-p)\psi\psi'\)。p 接近 1 时权重变小；特征列几何正交不能替代事件信息。此式的参数尺度与高斯模型不同，不能直接用两个矩阵常数比较模型优劣。

## T5. 可预测密度可以自适应，认证集合不能偷偷选后缩小

### 条件

1. 完整模型族 Theta 在目标响应前声明，真参数 theta* 属于其中；
2. 对每轮给定历史和 x_t，真实约束响应条件密度为 f_theta*(·|x_t)；
3. q_{t−1}(·|x_t) 是非负、积分为 1、在 G_t 前确定的密度；
4. 密度相对于共同测度定义。若 q 在真分布支持外有质量，下述过程是超鞅；共同充分正支持下是鞅；
5. x_t 可预测且不重复。理论有效性不依赖重复与否，但信息效率依赖。

定义

\[
E_t(\theta)=\prod_{s=1}^{t}
\frac{q_{s-1}(G_s\mid x_s)}{f_\theta(G_s\mid x_s)},\quad E_0=1.
\]

则

\[
\Pr_{\theta^*}\{\exists t\le N:E_t(\theta^*)\ge1/\delta\}\le\delta.
\]

**证明。** 在真实模型下，给定过去历史，当前比值的期望为

\[
\int_{\{f_{\theta^*}>0\}}q_{t-1}(g\mid x_t)\,dg\le1.
\]

故 E_t(theta*) 是从 1 出发的非负超鞅。令 T 为首次达到 1/delta 的时刻，用有界停止时 T∧N，或直接应用 Ville 最大不等式，得到 \(1\ge\mathbb E[E_{T\wedge N}]\ge\Pr(T\le N)/\delta\)。证毕。

令

\[
\mathcal C_t=\{\theta\in\Theta:\max_{s\le t}E_s(\theta)<1/\delta\}.
\]

若定义和优化满足通常可测性要求，则以至少 1−delta 的概率，真参数同时属于所有 C_t。若 p_L,t(x)=inf_{theta∈C_t}p_theta(x)，对任意数据依赖的 S_t，只要所有 x∈S_t 满足 p_L,t(x)≥1−alpha，就有

\[
\Pr\{\forall t\le N,\forall x\in S_t:p_{\theta^*}(x)\ge1-\alpha\}
\ge1-\delta.
\]

**证明。** 在同时覆盖事件上，对任意 x，p_L,t(x)≤p_theta*(x)；阈值关系立得。证毕。

### 实用含义及边界

预测 q 可由大库的稀疏拟合、proper mixture 或其他过去数据训练的规范密度提供；不要求它是真实后验，也不要求 q 正确。q 的质量影响检验力量与置信集收缩，不影响上述条件有效性。[C18,C19]

但是：分母中的 Theta 必须仍覆盖真实可能模型。仅保留选中的支持再计算 C_t，会改变命题条件。压缩性但非精确稀疏的真模型若不在 Theta 中，不能援引本定理；必须增加明确的失配容差族或放弃认证主张。

数值若得到外包 \(\widetilde C_t\supseteq C_t\)，并得到其最小事件概率的**下界** L，则 L≤p_L,t 可安全认证。若只得到内近似、局部极小值或有限粒子最小值，该不等式方向可能相反。优化未收敛时不认证。空集触发故障／失配，不视为所有点安全。

单个约束只需要其正确边际条件密度，不要求同轨迹其他输出独立。需要多个约束同时保证时使用联合族或显式分配 delta，不能机械相乘边际。

## T6. 风险误差传递与阈值信息损失

### T6a. 高斯机会裕度

\(c(x)=\mu(x)-\tau+z\sigma(x)\)，z=Phi^{-1}(1−alpha)>0。若

\[
|\widehat\mu-\mu|\le a,\quad
|\widehat\eta-\eta|\le b,\quad
\eta=\log\sigma^2,\quad\sigma\le\bar\sigma,
\]

则

\[
|\widehat c-c|\le a+z\bar\sigma(e^{b/2}-1).
\]

**证明。** \(\widehat\sigma=\sigma e^{(\widehat\eta-\eta)/2}\)。对指数差取上下界有 \(|\widehat\sigma-\sigma|\le\sigma(e^{b/2}-1)\)，再用三角不等式。证毕。

只在 \(\widehat c+a+z\bar\sigma(e^{b/2}-1)\le0\) 时认证，才在上游误差事件上保证可行。a、b 若只是拟合标准差或经验 RMSE，不具备该含义。

### T6b. 非高斯的分布误差

对任何分布，若 \(\sup_g|\widehat F_x(g)-F_x(g)|\le e_F(x)\)，则
\(|\widehat p(x)-p(x)|\le e_F(x)\)。证明是取 g=tau。阈值判定 \(\widehat p-e_F\ge1-\alpha\) 即可。只知道均值和方差误差不能推出此条件。

### T6c. 二值化不会增加同一响应的区分信息

对两个响应分布 P、Q 及 B=1{G≤tau}，

\[
D_{KL}(P_B\Vert Q_B)\le D_{KL}(P\Vert Q).
\]

**证明。** 按 B=0,1 分解联合密度。KL 链式法则给出右端=左端+E_{P_B}KL(P_{G|B}||Q_{G|B})，后一项非负。证毕。

这不证明有限样本拟合连续模型一定更好，因为连续模型可能失配、复杂度更高。它证明同一真实响应的事件标签不包含额外独立信息，B 与 G 的伪独立似然相乘是不合法的增加样本量。

## T7. 终端 q 组合损失必须保留认证与候选遗漏项

将目标通过预先声明尺度落在 [0,1]²，参考点为 (1,1)；超出范围的评价需重新给出界而不是无记录截断。固定同一设计集合上的两个目标向量，每点每坐标误差≤epsilon。

### T7a. 固定组合的超体积误差

任意 |S|≤q，有

\[
|HV(\widehat f(S))-HV(f(S))|\le2q\epsilon.
\]

**证明。** 每个点定义一个轴对齐支配矩形 [f1,1]×[f2,1]。两个对应矩形的对称差面积不超过 |Delta f1|+|Delta f2|≤2epsilon。两个矩形并集的对称差包含于逐矩形对称差的并集，面积至多求和。面积差不超过对称差面积，结论成立。证毕。

### T7b. 组合质量分解

在一个同时有效事件上，令 F 为真可行集、C⊆F 为认证可行集、D⊆C 为实际进入终端优化的支持。定义

\[
V(A)=\max_{S\subseteq A,\ |S|\le q}HV(f(S)),
\quad\Delta_{cert}=V(F)-V(C),
\quad\Delta_{support}=V(C)-V(D).
\]

设算法在 D 上对预测 HV 达到 additive epsilon_opt 最优，且其目标预测统一误差≤epsilon，则

\[
V(F)-HV(f(\widehat S))
\le\Delta_{cert}+\Delta_{support}+4q\epsilon+\epsilon_{opt}.
\]

**证明。** 在 D 上取真实最优 S*。两次应用 T7a，并用预测目标的近似最优性，得到
\(HV(f(S^*))-HV(f(\widehat S))\le4q\epsilon+\epsilon_{opt}\)。再加上 F→C 与 C→D 的最优值差即得。证毕。

**意义。** 即使预测精度好，保守认证或候选裁剪也能成为主要瓶颈；完全弃权可能使 Delta_cert 很大。只证明模型误差下降，不足以证明终端损失下降。下一步理论需控制这些遗漏项，不能把它们设为零。

## T8. 单次容量约束下的区分必要条件

取两个参数世界 theta、theta'，其可接受正确答案集合不相交。假设算法在有限停止时 T≤N≤|X| 必须返回答案，不使用无约束弃权逃避识别，并在两种世界各自错误概率≤delta<1/2。观测符合声明条件分布，随机策略在给定历史下采用同一规则，似然绝对连续。

则

\[
\sum_{x\in\mathcal X}\mathbb E_\theta[N_x]
D_{KL}(P_{\theta,x}\Vert P_{\theta',x})
\ge\operatorname{kl}(1-\delta,\delta),\qquad N_x\in\{0,1\}.
\]

**证明。** 两个世界的历史分布 KL 由链式法则展开。相同历史下动作选择条件分布相同，其 KL 项为零；观测项为实际选定 x_t 的条件 KL。对随机停止使用停止指示和塔式期望，得到左端。令 A 为“返回 theta 的可接受答案”，则 P_theta(A)≥1−delta、P_theta'(A)≤delta。历史到 A 的数据处理不等式给出 KL(history)≥kl(P_theta(A),P_theta'(A))≥kl(1−delta,delta)。证毕。

**限定。** 允许固定预算弃权时，应另设弃权概率并重写二元事件概率；否则全弃权算法反驳无条件识别下界。多目标中必须明确定义正确答案集合，不是任取两个参数不同就成为替代世界。[C11–C14]

容量条件是 x 的使用上限。w_x≤1 的连续资源配置只是必要条件或松弛，不自动给出可实施最优策略。固定有限设计空间不能同时假定所有点最终无限重复。

## N1–N3. 真正待完成的研究

### N1：连续稀疏异方差族的有效、非空洞外包

需要处理：模型族覆盖、支持选择、非凸 likelihood、参数边界、有限信息、数值全局界和逼近误差。目标是得到小于直接穷举成本、同时不比真实 C_t 更小的可计算集合或概率下界。当前文档没有该算法及复杂度证明。

### N2：决策相关信息策略的有限预算界

需保留：字典复杂度与支持尾项、实际 RE／局部信息、均值—方差耦合、灰区或概率间隔、可用设计的单次容量、候选与认证遗漏、局部信息近似误差。只证明 Fisher 宽度单步下降，不足以得到终端性能界。

### N3：恢复不必要参数的代价是否可以避免

定义决策等价参数类，比较全函数恢复与推荐任务的最小信息量。可能取得实例相关改进，但不存在未加条件的“决策总比恢复容易”定理。与 HARMONICA、blocking bandits、结构化 Pareto 识别和异方差设计作直接比较。[C08,C11–C14]

## 反例库与数值核查边界

配套脚本只核查有限代数和显式概率树，包括：全域正交但采样共线；纯交互漏检；主频不等于低频；非线性变换产生额外频率；二值化 KL；序贯密度比的精确路径期望；置信内近似错误；机会裕度界；超体积误差界。

有限数值测试不是证明，也不是拟议优化器的性能结果。上面的证明依赖各条明示假设，而不是测试通过。
