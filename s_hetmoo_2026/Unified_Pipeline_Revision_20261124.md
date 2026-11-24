# Stage-3 计数修订统一执行管线

日期：2026-11-24；研究范围以 [研究方案](Research_Plan_Revision_20261124.md) 为准。基线 `b168265` 与所有旧结果保留，当前分支 `codex/shetmoo-stage3-20261124`。

## 当前状态

两处计数同步已修；针对真实顺序循环的两项回归已添加，服务器验证待执行。1920个新运行、4360个复用、160个等价派生清单已生成。新主文与EC在 `paper/revision_20261124/`；实验数值尚待本轮完整结果更新，不能作为已完成稿。

源码与冻结范围已保存为 `ed9bc29`。独立源码已部署HPC/GPU2，Scheduleurm预检 `t37198–t37204`（七节点）及 `t37197`（GPU2复用与分析）已提交。GPU2已经核对全部4360条复用记录及2,324,000次优化调用；小型回执在 `cluster/revision_20261124/receipts/analysis_preflight.json`。

13:34本地观察：临时延长跳板及sudo节点探测时限后，七HPC节点均可达，但调度器CPU配额被既有任务占满（node001–006各95/95，node007为31/31），七节点预检仍排队。未启动正式新仿真，也未停止或修改其他项目任务。准备将正式任务按原清单预排，并使用Scheduleurm本地文件依赖防止前序未验证时启动。任务身份见 `cluster/revision_20261124/SUBMISSIONS.json`。

Scheduleurm的 `wait_for_files` 检查Windows控制器本地非空文件。当前聊天取得并核对七节点成功回执、针对性回归及GPU2预检后才生成 `receipts/environment.ready`；三模块首片完成记录核对后才生成 `receipts/first_shards.ready`；240片全部完成记录核对后才生成 `receipts/all_shards.ready`。这些文件目前均未生成。首3片只依赖环境就绪，其余237片还依赖首片就绪，GPU2最终合并依赖全片就绪。自动目录同步关闭，不能把远程路径当成本地前序文件。

13:44资源适配：node001、node004环境成功，node001的3项针对性回归及5项合并测试通过，GPU2复用预检正常完成。计算节点目前只有零散CPU配额；因此三模块首片保持各8个原定运行，改为单worker、1 CPU，仅在已核验的node001/004上执行，并依赖 `initial_compute.ready`。原3个8-CPU首片仍未开始，取消其排队ID后按同一切片提交单worker任务，保留取消与替代关系。其余237片仍为8 CPU/8 worker，并等全部七节点环境与首片回执通过。此调整只改变并发执行方式，不改变任何配置、随机流、预算、结果身份或运行数。

## 执行顺序

1. 保留原源代码与结果；确认修复只涉及 Stage-3 计数时点。预检目的：检测真实6→7超限及3→4优先级变化是否正确；失败则定位修复，不启动正式实验。
2. 将代码、运行依赖文件、冻结清单部署到HPC独立目录和GPU2分析目录。每个获准计算节点通过Scheduleurm检查Python依赖与必要文件；缺失节点先补环境，验证成功后才能派实验。HPC共享目录不替代逐节点解释器检查。
3. 通过Scheduleurm派发240个分片，每片8个独立宏重复、单线程BLAS。首3片按上文资源适配使用1个worker，其余237片使用8个worker；三模块分别90/100/50片。先执行各模块首片（共24个正式运行，属于1920内），验证worker持久化/终止和预算合同后放行其余237片。节点只在资源允许时领取，保留其他项目的任务和CPU配置。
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
