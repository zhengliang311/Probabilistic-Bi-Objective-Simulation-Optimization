# 固定组合的联合验证：下一项方法诊断

2026-09-23，内部研究说明；本文件不执行校准或功效抽样。研究对象仍为既定九个真实安全、达到 90% HV 质量且风险裕度至少 0.04 的组合。既有固定验证功效较低，只说明这些组合在当前规则下容易损失质量，不能据此上界所有组合的最佳表现。

设固定组合 \(P\) 含至多三个点，\(h_i=\phi_i^\top C_V\phi_i>0\)，
\(\lambda_i=z_+s_i/\sqrt{h_i}\)。在 Gaussian 回归模型中，
\(Z_i=\phi_i^\top(\hat\beta_V-\beta)/(\sigma\sqrt{h_i})\) 联合标准正态，相关系数为
\(\phi_i^\top C_V\phi_j/\sqrt{h_i h_j}\)；它们与
\(R=\hat\sigma_V/\sigma=\sqrt{Q/2337}\)、\(Q\sim\chi^2_{2337}\) 独立。定义

\[
T_P=\max_{i\in P}\left\{\frac{-Z_i+\lambda_i}{R}-\lambda_i\right\},\qquad
U_i=\hat\mu_V(i)+\hat\sigma_V\left(z_+s_i+c_P\sqrt{h_i}\right).
\]

事件 \(T_P\le c_P\) 等价于所有 \(i\in P\) 满足
\(U_i\ge\mu_\theta(i)+\sigma z_+s_i\)，因而覆盖真实物理风险
\(\mu_\theta(i)+\sigma z s_i\)，其中 \(z\le z_+\)。只保留 \(U_i\le0\) 的点即得到联合安全保证；公开 offset 包含在 \(\mu\) 中。若 \(P\) 仅由独立选择数据确定，此推导可条件于选择数据使用。九个真值组合仅用于诊断，不成为学习器输入。

**固定、可复用的数值校准方案。** 每组合独立取 \(M=131072\) 个公共枢轴样本，九项总校准误差设为 \(0.001\)，每项 \(\delta_P=1/9000\)。令

\[
q=\frac{0.95}{1-\delta_P}=\frac{8550}{8999},\quad
\epsilon=\sqrt{\frac{\log(1/\delta_P)}{2M}},\quad
r=\lceil M(q+\epsilon)\rceil=125305.
\]

以向外算术计算 \(\epsilon\)，取可靠样本上端的第 \(r\) 个顺序统计量为 \(c_P\)。这里有意采用 [Hoeffding（1963）的标准尾界](https://www.tandfonline.com/doi/abs/10.1080/01621459.1963.10500830) 给出的可靠固定秩充分条件，可能比可靠二项尾计算所得的秩保守；并不声称得到最紧共同临界值或最佳功效。固定秩尾界给出
\(\Pr_{\rm cal}\{F_P(c_P)<q\}\le\delta_P\)；因此每个固定组合对独立未来验证数据的覆盖，在包含校准随机性时至少为 \(q(1-\delta_P)=0.95\)。九个内容保证同时成立的概率至少为 0.999，不等于九次未来推荐同时安全的概率为 0.95；也不把运行后一个已实现临界值的条件覆盖直接称为确定的 95%。九个固定组合的校准不能直接用于任意新组合，或用于根据校准结果挑选组合后的单项保证。

可复用 [directional_pivot_numeric.py](../research_v3/directional_pivot_numeric.py) 的六维正态表示，只传入该组合的特征、尺度及验证信息矩阵，并显式调用 `pivot_bounds(..., degrees=2337)`；不能沿用默认的 3119。六维表示同时避免三点相关矩阵可能奇异时另行作 Cholesky 分解。每组正态与卡方变量独立，校准流与后续功效流分离；按已定方案使用 PCG64、`SeedSequence([20260923,33,model_index,stage])`，stage 0 校准、stage 1 功效，各阶段先抽 Q 再抽六维正态。保存固定秩、常数及数值包含诊断。浮点包含控制以机器产生的随机变量为条件，统计概率陈述仍基于理想独立抽样模型。

接口应直接按以下方式连接，所传公开几何均保留精确有理数：

```python
geometry = prepare_geometry(C_V, [phi[i] for i in P],
                            [h_V[i] for i in P], [s[i] for i in P], z_plus)
t_lower, t_upper = pivot_bounds(E_batch, Q_batch, geometry, degrees=2337)
bound = select_order_bound(t_lower, t_upper, rank=125305)
c_P = Fraction(bound['critical_upper_exact'])
margin_i = Interval.point(z_plus*s[i]) + c_P*Interval.point(h_V[i]).sqrt()
```

这里 `E_batch` 为独立六维标准正态母变量，不能传已相关的三个 \(Z_i\)。`prepare_geometry` 用 \(C_V=LL^\top\) 得到带误差包含的 \(d_i=L^\top\phi_i/\sqrt{h_i}\) 和 \(k_i=\lambda_i\)；`pivot_bounds` 已返回 \(\max_i[-d_i^\top E+k_i(1-R)]/R=T_P\) 的上下包围，无须再次除以 \(R\)、乘 \(\sqrt h\) 或加减 \(\lambda\)。顺序统计使用 `t_upper`，最终因子用精确 `c_P` 与区间平方根构造，不能使用 `geometry.k` 的浮点近似拼成证明端点。

**比较与后续决策。** 原规则的逐点因子为 \(z_+s_i+c_{{\rm bin},i}\sqrt{h_i}\)，新规则为 \(z_+s_i+c_P\sqrt{h_i}\)。共同临界值并不保证三个点的因子均减小，必须逐点保留比较，不能根据结果回退或混选两套界。既有子集几何表明九个组合删去任一点均不足 90% 质量，因此这些固定组合的质量保留事件恰等于全点保留；组内相关性存在正负差别，不能只根据相关系数断言功效改善。下一项先完成九个固定组合的联合校准，再在独立且两规则共享的功效样本上比较质量保留概率；不新增系统响应。若功效明显改善，才值得研究可由选择数据生成组合的实现；若仍低，则这些见证下的主要损失不只是 Bonferroni 多重性。结论限于验证机制与固定组合功效，不构成新理论或算法性能确认。临界值随 \(P\) 变化时，通过集合也依赖 \(P\)，原固定通过集合下的次模性及 greedy 的 19/27 保证不能直接移用。
