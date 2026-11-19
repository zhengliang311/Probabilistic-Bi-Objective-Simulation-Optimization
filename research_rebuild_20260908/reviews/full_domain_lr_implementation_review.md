# N=960/3125 联合似然推断适配实施检查

## 已完成范围

仅新增 `research_v3/full_domain_lr_calibration.py`、`research_v3/full_domain_lr_information.py` 和两个同名测试文件。旧数值库、旧校准、旧推断以及旧研究输出均未修改。本次没有执行真实 N=3125 的临界值搜索、正式响应生成、研究面板、重新拟合或已有响应读取。

对外接口为：

- `full_domain_lr_calibration.critical_values(sample_size, reused_record=None)`：仅支持 N=960/3125。N=960 默认委托旧校准，也允许验证并深拷贝调用者已认证的原记录；N=3125 使用新半整数计算。
- `joint_cdf_interval(critical, sample_size)` 与 `cdf_record(critical, sample_size)`：固定有理数临界参数下的可靠枢轴分布包络与完整记录。
- `full_domain_lr_information.recommend_from_snapshot(public, snapshot, design, calibration, *, optimization_tolerance=1e-8, max_evaluations_per_design=12, quantum=1e-12)`：同旧充分统计量与推荐字段。`recommend` 仅是已有 `RegressionStatistics.snapshot` 的包装。

## 数学实现和适用条件

N=3125、秩六时残差自由度为 3119，Gamma 形状为 3119/2，不能使用旧偶数自由度的整数形状递推。设 k=1559、u=q/2，奇数卡方分布从 `2 Phi(sqrt(q))-1` 中减去 k 个正项：初项 `2 sqrt(u/pi) exp(-u)`，其后乘以 `u/(j+3/2)`。q 为区间时只计算两端，并利用单调性包围整段。

联合似然枢轴的修正系数为 `K=exp(-a) a^m/Gamma(m)`，a=N/2、m=(N-6)/2。新计算从 `exp(-a) sqrt(a/pi)` 开始，依次乘 k 个 `a/(j+1/2)`。这与奇数卡方递推中的分母索引不同，分别实现与检验。正项区间运算、已审核 π/正态分布包络及既有 80 位定向舍入保持不变。

旧 88 步有理根外包和 `x^-4` 反导数直接复用。正态条件分布仍对应独立的 `U~chi-square(6)`；N 的奇偶变化不改变这一反导数的幂次。卡方质量与 Erlang 修正各自包围后相减，保留根误差；结果仅与已知概率范围 [0,1] 相交。临界值初始区间 [0,64]、临界宽度 1e-5、CDF 宽度 1e-8 保持不变；未定比较引发异常，不猜测移动方向。

N=960 直接调用旧推荐入口，输出逐字段保持一致。N=3125 的推荐编排与旧 `recommend_from_snapshot` 在只归一函数名后的 AST 完全一致。所有半径、提议、截距平板支持、共同可行点、导数、共同仿射上界及其全局最大值函数均为旧函数本身；只有校准适用样本量验证新增 N=3125。没有替换函数全局变量或使用隐式补丁。

推断仍依赖：固定且与响应无关的满秩设计、理想高斯响应、已知相对标准差、未知六维均值系数及方差倍率、公开截距与方差范围。每个规定 N 的联合覆盖误差为 .05；不因此取得不同预算、不同采样顺序或多个运行同时成立的概率保证。返回的二进制浮点响应及其充分统计量的可靠区间，不构成理想高斯随机数生成器的证明。未知校准来源或统计来源也不能仅通过一个 JSON 中的 `verified` 字段获得认证，来源绑定由执行入口和独立审查负责。

## 成本和失败记录

校准记录保留旧字段 `cdf_evaluations` 的搜索请求语义，同时明确新增 `search_cdf_requests`、`endpoint_record_requests`、`total_cdf_requests`、`distinct_cdf_arguments`、`kernel_cache_hits_during_calibration`、`kernel_cache_misses_during_calibration`。最终两个端点记录通常复用已算搜索节点，不能同时计作两次新数值求值。已知的括号、精度、未定比较及最终验证失败会附上 `ArithmeticError.calibration_progress`，其中保留已完成轨迹、当前区间、最后尝试与请求计数；执行层仍需保存所有异常及原始来源。

全设计风险上端保持全局可靠性，浮点数只提出点评价位置。每点最多 12 次可靠评价，未达绝对误差 1e-8 时仍保存有效上界及未收敛标记；共同可行下界不能证明时保留 null。SSE 区间包含零时标为数值弃权，不能冒充已证参数集合为空。1e-12 整数量化只将风险上端向上取整。量化后的上、下格间隔可比未量化误差多不足 2e-12。

## 实际测试证据

运行命令：`D:/miniconda3/python.exe -B -X utf8 -m pytest research_v3/tests/test_full_domain_lr_calibration.py research_v3/tests/test_full_domain_lr_information.py -q -s -p no:cacheprovider`。

实际结果 **58 passed in 7.74s**，执行输出块 `3a6e26`。包括：

- 39 项校准测试：奇数自由度 1、3、11、3119 的固定卡方概率与 120 位不完全 Gamma 对照；半整数 K 与 log-Gamma 对照；N=3125 的固定 c=8/16/32 与 110 位独立条件卷积对照；区间单调性、零点、无效输入、全局 Decimal 上下文扰动；旧 960 结构与深拷贝；未定比较保留与失败进度；搜索/端点计数。
- 19 项推断测试：N=960 旧入口与新入口逐字段相同，新编排也逐字段相同；N=3125 的完整 3125 个合成方向与六个独立高精度全局支持值对照；资源/量化一致性；正 SSE 区间的半径及导数；数值弃权与真实空参数交集的区分；错误校准、错误预算和错误资源参数拒绝。

校准控制流程使用的虚拟 CDF 只用于分支与计数测试，测试后清空该缓存，没有留下可被后续调用误用的虚拟校准记录。真实 N=3125 只计算预先指定的固定参数 CDF，**没有运行新的真实临界值搜索**。

合成全 3125 方向推荐本次计时 **3.340405 秒**，3125 次可靠点评价，0 个未达精度方向；这是单个响应无关合成统计输入上的实现成本，不是新研究数据、成功率、或实际面板耗时承诺。

## 稳定源记录

| 文件 | SHA-256 |
|---|---|
| `research_v3/full_domain_lr_calibration.py` | `fdc03bed126e2fe74e3c8e6dbae85de98aa5f2a71e71b0d46e8dda489e878a52` |
| `research_v3/full_domain_lr_information.py` | `766fc799631d576b19553ebb2ac12de6e5d01920824f2078d68bf397dae60e87` |
| `research_v3/tests/test_full_domain_lr_calibration.py` | `8edbdeb70e9e83c9933515de8e316a84c0a629f624685c26774f9e853f10fe1f` |
| `research_v3/tests/test_full_domain_lr_information.py` | `927d5628082dddab5f5acb22c2c29dc24ca2b3e89b4fc77ec89c5f0aeeb507d2` |
| 原 `research_v3/regression_lr_distribution.py` | `fa1364c6e75f1ee183201235704edd79ec7de6219222f5b35448f84bb80e1c8f` |
| 原 `research_v3/regression_lr_information.py` | `23946428d795a9b0cf928656fce00b10ce00defbc89d18a34899451c27822785` |
| 原 `research_v3/regression_information.py` | `ae9643ebc968a83be39e52ca6678dc2745d413dc6db29b90392a9be7439509cf` |
| 原 `research_v3/certified_numeric.py` | `add73a1732962fe358b63fb5d558dc6db7cccb414c38889e4a690eeed417f33e` |
| 原 `research_v3/budget_hypervolume.py` | `966c13700bc948cddeeee0e2f864029dae83a3ba2ea0277537b8a7be53a97951` |
| `reviews/full_domain_budget_theory_contract.md` | `397a3d33b8711ad3c747f6db0693db8c6e1b221c510906cb75380ba6d357b193` |

这份记录只覆盖新数值适配及上述合成/数学测试。正式校准、全部研究运行、完整独立数值审查及科学结果解释需要随后按实际保存结果另行记录，不能由这里的测试通过代替。
