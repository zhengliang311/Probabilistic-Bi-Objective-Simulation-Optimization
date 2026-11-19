# 联合似然区域导出的安全性与超体积质量判据

2026-09-23。内部理论与可计算性说明；风险双侧界已实现并完成一条保存统计的计算，未读取响应或真值，尚未证明判据具有足够通过概率。

## 同一覆盖事件上的质量发布命题

设有限设计域为 \(\mathcal X\)，目标向量已知且确定，参考点固定，容量为 \(k\ge1\)，\(0<\rho\le1\)。真风险为 \(r_\theta(x)\)，真可行集 \(F_\theta=\{x:r_\theta(x)\le0\}\)，容量 \(k\) 下真实最优超体积 \(H_\theta^*>0\)。空组合的超体积定义为零。假设对每个允许参数 \(\theta\)，同一全域置信带满足

\[
\Pr_\theta(E_\theta)\ge1-\delta,\qquad
E_\theta=\{L_D(x)\le r_\theta(x)\le U_D(x),\ \forall x\in\mathcal X\}.
\]

定义 \(F_D^-=\{U_D\le0\}\)、\(F_D^+=\{L_D\le0\}\)，分别精确优化容量 \(k\) 的超体积，得到 \(H_D^-\)、\(H_D^+\)；令 \(P_D^-\) 是内集的一个最优组合。仅在

\[
A_D=\{H_D^+>0,\ H_D^-\ge\rho H_D^+\}
\]

成立时，发布“非空、全部可行且达到 \(\rho\) 质量”的结论。则

\[
\Pr_\theta\!\left(A_D\cap
\{P_D^-=\varnothing\ \text{或}\ P_D^-\not\subseteq F_\theta
\ \text{或}\ HV(P_D^-)<\rho H_\theta^*\}\right)\le\delta.
\]

证明：在 \(E_\theta\) 上，\(F_D^-\subseteq F_\theta\subseteq F_D^+\)，故 \(H_D^-\le H_\theta^*\le H_D^+\)。同时满足 \(A_D\) 时，\(HV(P_D^-)=H_D^-\ge\rho H_D^+\ge\rho H_\theta^*>0\)，并且 \(P_D^-\subseteq F_\theta\)。错误发布事件因而包含于 \(E_\theta^c\)。安全与质量共享一个事件，不需要再次划分 \(\delta\)。这控制无条件错误发布概率，不保证条件于发布后的错误率仍不超过 \(\delta\)；未通过判据只表示未获得质量证明。

## 与现有联合 Gaussian 似然区域的对应

实际模型为 \(Y_x=o_x+\phi_x^\top\beta+\sqrt v\,s_x Z\)，\(\phi=(1,a,r,b,d,h)^\top\)，已知 \(s_x>0\)，当前所有 \(o_x=0\)。公开范围为 \(\beta_0\in[l,u]=[-.7,-.2]\)、其余五个系数属于 \(\mathbb R^5\)、\(v\in[v_-,v_+]=[.5,1.6]\)。设计固定、响应独立 Gaussian，\(M=\sum\phi_x\phi_x^\top/s_x^2\succ0\)，\(C=M^{-1}\)，WLS 系数为 \(\widehat\beta\)，残差平方和为 \(W>0\)。当前全数据 \(N=3125\)、残差自由度 \(N-6=3119\)。

`regression_lr_information.lr_radius` 与 `full_domain_lr_information` 使用不受公开范围约束的 MLE \((\widehat\beta,W/N)\) 作似然比分母，其区域为

\[
\mathcal C_D=\left\{(\beta,v)\text{ 属于公开范围}:\quad
N\log\frac{Nv}{W}+\frac{W+(\beta-\widehat\beta)^\top M(\beta-\widehat\beta)}v-N\le c\right\}.
\]

`full_domain_lr_calibration` 以独立 \(U\sim\chi_6^2\)、\(Q\sim\chi_{N-6}^2\) 的 \(U+Q-N-N\log(Q/N)\) 可靠校准 \(c\)，使真参数落入该区域的概率至少为 \(.95\)。与事先正确的公共范围相交不消耗额外错误概率。这里 \(W/N\) 是似然分母的方差 MLE，不能替换为无偏残差方差 \(W/(N-6)\)。

令 \(z=\Phi^{-1}(.9)\)，实际已核实的有理包围为 \(z_-=1.281551565544<z<z_+=1.281551565545\)。物理风险是 \(r_x=o_x+\phi_x^\top\beta+zs_x\sqrt v\)。对非空 \(\mathcal C_D\)，以下方向足以得到同一事件上的全域带：

\[
L_x\le\inf_{(\beta,v)\in\mathcal C_D}
 [o_x+\phi_x^\top\beta+z_-s_x\sqrt v],\qquad
U_x\ge\sup_{(\beta,v)\in\mathcal C_D}
 [o_x+\phi_x^\top\beta+z_+s_x\sqrt v].
\]

现有上界核提供右侧的可靠上包围；其 `lower_risk_grid` 是**该上确界的数值下包围**，不能用作这里的 \(L_x\)。已证区域为空时停止质量发布；SSE 区间触及零的数值弃权也不能转为质量证明。

## 风险下确界的一维约化与可靠下界

固定 \(v\) 时，系数切片的平方 Mahalanobis 半径为

\[
R(v)=v\{c+N-N\log(Nv/W)\}-W.
\]

记 \(d=C_{00}\)、\(h=\phi^\top C\phi>0\)、\(w=(C\phi)_0\)、\(h_\perp=h-w^2/d\ge0\)。切片非空当且仅当 \(R(v)\ge\operatorname{dist}(\widehat\beta_0,[l,u])^2/d\)。在非空切片上，令

\[
t_-(v)=\operatorname{clip}_{[l,u]}\!\left(\widehat\beta_0-w\sqrt{R(v)/h}\right).
\]

固定截距的椭球截面公式给出均值下确界，因而带 \(z_-\) 的风险下确界等于在全部可行 \(v\in[v_-,v_+]\) 上最小化

\[
\ell_x(v)=o_x+\phi_x^\top\widehat\beta+
\frac wd(t_--\widehat\beta_0)
-\sqrt{h_\perp\left[R(v)-\frac{(t_--\widehat\beta_0)^2}{d}\right]}
+z_-s_x\sqrt v.
\]

这是一维全局问题；局部最小值只能提供最小值的上界，不能证明 \(L_x\)。不必立即设计新的解析求根器，以下方差分箱可直接给出可靠全局下界。

1. 用有理闭区间 \(I=[a,b]\) 覆盖整个 \([v_-,v_+]\)。调用现有 `_radius_upper(W_interval,c,N,(a,b))` 得到共同半径上界 \(R_I\ge\sup_{v\in I}R(v)\)。
2. 若 \(R_I<d_{\min}^2/d\)，可排除该箱；其中 \(d_{\min}=\inf_{m\in\widehat\beta_{0,\rm interval}}\operatorname{dist}(m,[l,u])\)，由现有 `_distance_range` 提供。不能使用截距估计中点的距离排除。未排除箱的 \(R_I\ge0\)。
3. 反射全部系数：\(\beta'=-\beta\)、\(\widehat\beta'=-\widehat\beta\)，截距范围变为 \([-u,-l]\)。\(M,C,\phi,h,w,h_\perp\) 均保持不变。用现有 `_slab_support` 在半径 \(R_I\) 的反射椭球与反射截距范围上求可靠支持上界 \(S_{x,I}\)。它上界该箱所有真实可行系数的 \(-\phi_x^\top\beta\)。
4. 以向下运算取 \(L_{x,I}\le o_x-S_{x,I}+z_-s_x\sqrt a\)，再令 \(L_x=\min_I L_{x,I}\)，其中包含所有未排除箱。每个真实可行参数都位于某个保留箱，所以该 \(L_x\) 是全局下界。若所有箱都被可靠排除，则区域已证为空，不能发布质量结论。

上述运算须共同覆盖保存的系数与 SSE 区间，而不是用其中点替代。可按需要细分方差箱，资源耗尽时保留当前有效下界；多个有效下界可取较大者。根式、乘加减与最终取端均按既有 `Interval` 向外规则计算。集合确定后，当前二维目标、容量三的 \(H^-\)、\(H^+\) 可直接复用 `budget_hypervolume.optimal_hypervolume`。

## 核复用边界与尚未完成的工作

反射参数后调用均值支持核是合法复用。不能仅把 \(\phi\) 改成负值传入 `_slab_support`：其后备公式使用了 \(\phi_0=1\)。也不能给旧完整风险上界核传入负尺度后取负：反射目标为支持函数减去 \(z_-s\sqrt v\)，其凹性不由旧证明保证，旧全局切线上界不能直接沿用。方差分箱方法不需要这一凹性。

纯数值核心 `research_v3/joint_lr_quality_bounds.py:risk_enclosures` 已实现上述分箱及反射方法，同时返回各请求设计的物理风险上下界。调用方负责提供同一固定设计下已可靠校准的 \(c\)。三个针对性测试通过：反射截距支持、方差箱对区间统计下高精度切片极值的包含、以及区间中心可行性与空集/数值弃权的区别。测试只使用32设计的人工统计量，没有处理现存3125设计的风险或读取旧响应。

本命题是置信区域投影与集合单调性的标准推论。其范围是正确指定的固定设计 Gaussian 秩六族，不能将只对最多三个独立预选点有效的验证界用于全域 \(F^\pm\)。高质量安全裕度、预算与判据通过概率之间的关系仍需另外研究。

## 单快照结果与同一区域的精度限制

g0_s0/rep00的32个方差箱计算完成，复用同一区域原有更紧的风险上界后，\(H^-=0.3752\)、\(H^+=0.50615\)，比例约0.74128，未通过0.9判据。[保存结果](../outputs/joint_lr_quality_feasibility/summary.json)同时给出不依赖分箱细化的限制。

该条WLS系数估计的截距与方差MLE均被证明位于公开范围内，所以MLE属于同一置信区域。其区间计算确认的可行设计集具有HV至少\(H_{\mathrm{MLE}}=0.43485\)，因此理想外集的HV至少为此值。

设旧数值下界为\(\ell_x\le\sup_{\mathcal C_D}r_+(x)\)。由于\(r_+(x)-r(x)\le(z_+-z_-)s_x\sqrt{v_+}\)，若

\[
\ell_x-(z_+-z_-)s_x\sqrt{v_+}>0,
\]

则\(\sup_{\mathcal C_D}r(x)>0\)，该设计不属于理想内集。未被此式排除的设计给理想内集的一个超集，其容量三HV为\(H_{\mathrm{ceiling}}=0.3752\)。这里仍把旧下界用作上确界的数值下包围，未把它当成物理风险下置信界。故同一区域的理想内外HV比值满足

\[
\frac{H^-_{\mathrm{ideal}}}{H^+_{\mathrm{ideal}}}
\le\frac{H_{\mathrm{ceiling}}}{H_{\mathrm{MLE}}}
=\frac{7504}{8697}\approx0.86283<0.9.
\]

因此只提高这条数据、同一置信区域的风险极值计算精度，不能通过0.9判据。该结论不是实际推荐质量的评价，不限制其他置信区域、数据或推断方法。此项未读取真值或原始响应。
