# OR_ConstrainedBiObjectives：研究重构与统一管线 v2.0

**日期：**2026-09-08。  
**仓库参考：**`zhengliang311/OR_ConstrainedBiObjectives`，`ingolstadt21-case-study`，提交 `0dc83b5cb7465c1d17f3813c62040c0d832203bc`。本轮重新读取分支身份与方案开头，确认参考提交未变。

## 交付内容与阅读顺序

| 文件 | 用途 |
|---|---|
| `OR_ConstrainedBiObjectives_深度复核与重构路线_20260908.md` | 在原报告上整合最后讨论；新增第 11–15 节，保留旧负结果并校正未来方向 |
| `Research_Plan_v2.0.md` | 最新详细研究方案：核心问题、模型、采样准则、条件认证、理论和分层实验 |
| `Unified_Pipeline_v2.0.md` | S0–S7 执行顺序、接口与日志合同、输入输出、科学继续/停止条件 |
| `Theory_Notes_v2.0.md` | T1–T8 的条件推导与完整基础证明，明确未完成的 N1–N3 |
| `References_v2.0.md` | 22 项一手文献/官方文档及“可借用什么、不能直接移植什么” |
| `templates/protocol.template.yaml` | 未授权的研究协议草案；确认字段须另行填写并评审 |
| `checks/structural_sanity_checks.py` | 12 个独立数学构造核查，不是新优化器 |
| `checks/structural_sanity_results.json` | 上述脚本的本次实际输出，12/12 通过 |
| `history/` | 原报告、旧脚本和旧结果原样保存，不改写历史证据 |
| `checks/legacy_*_recheck.json` | 本次重新执行两份历史数学脚本的输出，不是仓库实验重跑 |
| `CHANGELOG_v2.0.md` | 与上一版相比的关键决策变化 |
| `package_manifest.json`, `SHA256SUMS.txt` | 文件身份及实施/证据状态 |

## 本次完成与未完成

**已完成：**原报告更新；研究与执行设计；新颖性边界的一手文献核查；基础数学推导；新 12 项确定性核查；历史两脚本重跑；协议模板解析与文件完整性检查。

**未执行：**新稀疏位置—尺度求解器、新采样策略、连续稀疏族的置信外包、任何新优化比较、工程/SUMO/远程服务器实验。没有修改 GitHub 仓库、提交 commit、创建 issue 或 pull request。

文件中的算法模块树与模型接口是实施规格，不是已经存在的代码。S0–S7 没有因文件交付而自动通过。T1–T8 多为既有理论工具的具体应用，不能作为原创贡献列表直接投稿；N1–N3 的主要新理论尚需研究。

## 核心研究选择

保留“大结构库＋小有效模型”，把正交理解为中心化、互补性和实际限制信息；响应投影与估计方程正交另行处理。主频不只低频，可加性不排除少量纯交互，稀疏性允许可压缩尾项。

最小主路线采用输出特异连续响应模型；同库 Bernoulli 概率为必须对照。采样围绕机会边界和目标差异的信息缺口，不再预设必须使用 KG。预测可以选模型，风险认证不能仅凭选中模型或粒子内近似获得。

## 直接复验

在本包根目录运行：

```bash
python checks/structural_sanity_checks.py --output checks/structural_sanity_results.json
python history/independent_sanity_checks.py --output checks/legacy_sanity_recheck.json
python history/additional_decision_checks.py --output checks/legacy_decision_recheck.json
```

依赖 NumPy 与 SciPy。本次环境版本见 `package_manifest.json`。脚本不联网、不读 GitHub、不调用任何仿真器。数学测试通过不能替代定理证明，也不构成方法性能证据。

## 版本保全

原始报告已原样复制到 `history/深度复核与重构路线_v1.0_原文.md`。更新后的主报告也写回用户原先的同名 Markdown 路径。旧 ZIP 不覆盖；此包使用新的 v2.0 文件名。

本包采用相对文件名便于完整解压后阅读。单独阅读主报告时，其附录也给出新增来源索引；研究与执行细节以对应 v2.0 文件为准。
