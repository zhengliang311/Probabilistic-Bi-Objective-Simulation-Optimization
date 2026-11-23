# 修正实验执行完成记录

2026-11-23 15:38（北京时间），按原任务 ID 合并 Scheduleurm 当前队列与终态归档，605 个仿真分片全部正常退出，退出码均为 0；三个波次分别为 155、300、150 个，无失败或启动未决。最终状态见 [scheduler_monitor_latest.json](scheduler_monitor_latest.json)，最后一个原任务的退出证据见 [terminal_reconciliation_20261123_153659.json](terminal_reconciliation_20261123_153659.json)。

执行期间保留全部原 ID、随机流、预算及已消费响应。连接失败仅在原节点进程、token 与资产证明未启动后恢复同一 ID；两个因本地登记写入失败而未登记的已运行任务，通过原生入口接回原 PID，未重新启动，见 [原运行身份恢复记录](launch_commit_recovery_20261123_1448.json)。

已修正跨周期 CPU 预留核算，并采用单 watcher、全局 4／每节点 1 的原生启动并发。原子替换仅对 WinError 5 增加最多 1.6 秒的有界短重试，3 项针对性测试通过；源码差异与生效记录保存在 [atomic_replace_fix](atomic_replace_fix/)。

本记录确认执行结束，不替代结果合并与科学分析。主任务已另行提交 GPU2 分析任务 t35846；本次跟进未额外派发或读取实验效果。
