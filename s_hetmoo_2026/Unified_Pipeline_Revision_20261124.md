# Stage-3 计数修订统一执行管线

日期：2026-11-24；研究范围以 [研究方案](Research_Plan_Revision_20261124.md) 为准。基线 `b168265` 与所有旧结果保留，当前分支 `codex/shetmoo-stage3-20261124`。

## 当前状态

两处 Stage-3 计数同步已修复，源码与冻结范围保存为 `ed9bc29`。node001 的 **3 项代码回归和 5 项合并测试均已通过**；node001/004 的依赖文件、解释器及运行环境检查通过；GPU2 已核对 **4360/4360 条复用记录及 2,324,000 次优化调用**。依据分别为 [node001 回执](cluster/revision_20261124/receipts/node001.json)、[node004 回执](cluster/revision_20261124/receipts/node004.json)、[初始计算就绪记录](cluster/revision_20261124/receipts/initial_compute.ready)及 [GPU2 复用预检回执](cluster/revision_20261124/receipts/analysis_preflight.json)。其余五个计算节点尚待环境核验回执。

固定范围仍为 1920 个新运行、4360 个复用、160 个等价派生，共 6440 条记录。**全部 240 个活动仿真分片及 GPU2 最终分析任务均已提交**，身份以 [SUBMISSIONS.json](cluster/revision_20261124/SUBMISSIONS.json) 为准：

| 已提交任务 | 数量与资源 | 允许节点 | 本地前序文件 |
| --- | --- | --- | --- |
| 三模块首片 `t37458–t37460` | 3 片，各 8 个原定运行、1 CPU / 1 worker | node001、node004 | `initial_compute.ready` |
| 其余仿真分片 | 237 片，各 8 个运行、8 CPU / 8 worker | 通过环境核验后使用七个计算节点 | `environment.ready` + `first_shards.ready` |
| 收取、合并与分析 `t37452` | 1 CPU | GPU2 | `environment.ready` + `all_shards.ready` |

`wait_for_files` 检查 Windows 控制器本地非空文件。`initial_compute.ready` 已根据 node001/004、代码与合并测试、GPU2 预检回执生成（本地记录时间 2026-11-24 13:47:58）。全部七节点环境核验通过后生成 `environment.ready`；三模块首片的完成记录与实际预算核对通过后生成 `first_shards.ready`；全部 240 片完成记录核对通过后生成 `all_shards.ready`。后三项仍待相应回执齐备。自动目录同步关闭，远程路径不能代替这些本地前序文件。

2026-11-24 14:07（北京时间）服务器读取：`t37458/t37459` 已在 node001、`t37460` 已在 node004 实际启动。三个模块的逐运行完成数分别为 2/8、8/8、1/8，失败记录均为 0；仅 N=300/500 合成首片已生成 `.done.json`。其 [小型完成回执](cluster/revision_20261124/receipts/wave2_first.done.json) 的全部 8 个配置、种子及索引与冻结清单一致，实际优化调用 3200、独立评价调用 0、物理调用 3200；日志已输出 `SHARD_COMPLETE`，调度器退出终态仍待刷新。尚未生成后三项就绪文件，未据中途效果调整方法。其余五个节点的预检仍因 CPU 配额占满排队，未停止其他项目任务。

源码修复与冻结范围为 `ed9bc29`，理论及稿件表述修订为 `3ddcb99`。新主文与 EC 位于 `paper/revision_20261124/`，已编译；**实验数值、图表与最终结论仍待本轮完整修正结果及 GPU2 分析更新**。继续工作时先读取已有任务和完成记录；不能重提正在运行或已完成的切片。

## 调度历史（保留的操作记录）

- 13:34 观察：临时延长跳板及 sudo 节点探测时限后，七个 HPC 节点均可达；当时 CPU 配额被既有任务占满（node001–006 各 95/95，node007 为 31/31），环境预检排队。预检身份为 `t37198–t37204`（七节点）及 `t37197`（GPU2）；没有停止或修改其他项目任务。
- 13:44 资源适配：node001/004 环境及 node001 测试通过后，将三个尚未启动的 8-CPU 首片排队任务 `t37212/t37302/t37402` 取消，以相同切片提交 `t37458–t37460`，采用 1 CPU / 1 worker 并仅允许 node001/004。其余 237 片保留 8 CPU / 8 worker。此调整只改变并发方式，不改变配置、随机流、预算、结果身份或运行数；取消与替代关系保留在提交档案中。

## 执行顺序

1. 保留原源代码与结果；修复只涉及 Stage-3 计数时点。node001 已通过真实 6→7 超限、3→4 优先级变化及既有超限筛除集成回归，并通过 5 项合并测试；本轮不重复这些已通过的检查。
2. 将代码、运行依赖文件、冻结清单部署到HPC独立目录和GPU2分析目录。每个获准计算节点通过Scheduleurm检查Python依赖与必要文件；缺失节点先补环境，验证成功后才能派实验。HPC共享目录不替代逐节点解释器检查。
3. 执行已通过 Scheduleurm 提交的 240 个分片，每片 8 个独立宏重复、单线程 BLAS。首3片按上文资源适配使用1个worker，其余237片使用8个worker；三模块分别90/100/50片。先执行各模块首片（共24个正式运行，属于1920内），验证worker持久化/终止和预算合同后放行其余237片。节点只在资源允许时领取，保留其他项目的任务和CPU配置。
4. 不自动重试已开始的失败任务。保留started/success/failure及已消费调用；先判断能否沿原状态接续，不能则明确记录该结果不可用及原因，不换种子或静默重复调用。
5. 模块全部完成后，GPU2通过服务器间传输接收该模块 `.jsonl` 与 `.done.json`；collector核对每片精确索引与配置、唯一身份、host、正常完成和实际成本，再合并。完整研究必须覆盖6440条记录，新增1920、复用4360、派生160，不能以队列done替代结果核验。
6. 在GPU2通过Scheduleurm运行既有统计、表格和绘图程序。仅拉回小型摘要、图表及分析日志；逐运行原始档案留服务器。原结果目录不覆盖。
7. 将新表图与解读同步到新主文和EC，更新显著性、成本、优劣范围和反例；本地只编译、检查文档。完成后更新本入口实际状态。

## 路径与运行合同

- HPC源：`/home/zhengliang01/scheduleurm_work/s_hetmoo_revision_20261124`
- HPC解释器：`/home/zhengliang01/shetmoo_venv/bin/python`
- HPC新结果：`/home/zhengliang01/shetmoo_revision_20261124_results/<wave>`
- GPU2：`/home/erzhu419/shetmoo_revision_20261124/{source,shards_received,merged,paper}`
- GPU2解释器：`/home/erzhu419/shetmoo_venv/bin/python`
- 复用源：`/home/erzhu419/shetmoo_or_v3_20261123/merged`
- 本地小型摘要：`results_revision_20261124/`；新稿：`paper/revision_20261124/`。

worker沿用 `python -u -m cluster.shard_worker --manifest cluster/revision_20261124/manifests/<wave>.json --start i --end j --workers 8 --out-dir <remote-result>/<wave> --shard-tag shard_iiiii_jjjjj`。

首3片将 `--workers` 设为1，对应 `t37458–t37460`；原排队 `t37212/t37302/t37402` 已确认未启动而取消，不属于失败实验。其余237片为原 `t37212–t37451` 范围排除这3个ID，GPU2最终分析为 `t37452`。活动仿真分片仍恰为240个，全部任务禁止自动重试。GPU2→HPC的SSH和rsync收取通道也已实际确认可用。

提交需显式 `max_auto_retry=0`、`reroute_on_node_down=false`、`skip_launch_staging=true`、`env_spec=none`，并引用已核验的独立部署目录。MCP未暴露这些全部字段时采用Scheduleurm `submit-jsonl` CLI，仍由同一调度器管理。

新增检查仅针对本次改变：顺序计数回归、节点环境、分片持久化和新旧合并来源/成本，不重复已完成的其他实现审查，不运行新参数筛选。
