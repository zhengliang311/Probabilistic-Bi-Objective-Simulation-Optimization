# 统一执行管线 v3.23

状态更新：下述步骤1–5全部完成，见[独立确认结果](Progress_20260921_IndependentConfirmation.md)。以下为执行前及运行期记录，不再执行本轮入口；后续见[管线v3.24](Unified_Pipeline_v3.24.md)。

2026-09-21，研究复现记录。独立容限校准与192组开发比较已完成；独立确认现已启动，见[当前进展](Progress_20260921_IndependentConfirmation.md)。

当前步骤1–3已完成，步骤4正在运行：选定640次/情形，108项功效情景已保存，18项针对性测试通过，完整600万次预算及固定分析已写入`outputs/directional_confirmation/protocol.json`。六个分片已经启动，不重复prepare或execute-shard。全部完成后才执行`python -m research_v3.run_directional_confirmation collect`。响应与推荐压缩保存，不重复复制历史档案。自动跟进ID为`or-2`，只在完成、失败或需用户行动时通知，收尾后暂停。

1. 根据[方案](Research_Plan_v3.23.md)计算配对检验功效、重复次数与实际仿真预算。只用开发数据规划，不生成新响应；确定重复次数和固定分析后再进入实验。
2. 实现使用新研究根熵的确认入口，复用`load_prepared_design`、`RegressionStatistics.observe/snapshot`、`full_domain_lr_information.recommend_from_snapshot`和`radial_recommendation.recommend_from_snapshot`。只做N3125和两种方法，不重算960预算分支或校准。
3. 针对性验证随机流与旧数据分开、同一宏重复共享响应、每组3125次真实调用、两方法连接到同一充分统计。检查失败就修复对应连接；不重复历史完整审查。
4. 在新目录按预定次数执行全部三个情形。每次先保存两份推荐，再用真值评价；不查看中间检验后改方法、删样本或追加重复。仅保留必要响应记录、充分统计、推荐与紧凑日志；如使用服务器，优先取回摘要和日志。
5. 完整汇总主要配对结果、安全性和全部既定次要指标，保留失败与恶化。依据独立结果决定后续模型扩展或方法修订；论文叙事只采用科学术语，内部过程文件留在复现档案。
