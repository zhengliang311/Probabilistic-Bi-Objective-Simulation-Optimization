# S-HetMOO Linux / Slurm 集群部署与全量 Phase 4 运行指南

本目录提供一套**零路径依赖、支持断点续跑、自带官方 SHA-256 校验 `ingolstadt21` 路网数据**的 Linux/Slurm 集群一键部署与本地夜间批处理脚本包。

## 1. 一键打包（本地 Windows 已自动生成）

压缩包位于：`cluster/s_hetmoo_2026_cluster_bundle.tar.gz`（重新打包命令：`python -m cluster.pack_cluster_bundle`）。

## 2. 上传到 Linux / Slurm 集群并初始化环境

```bash
# 本地终端上传压缩包
scp s_hetmoo_2026/cluster/s_hetmoo_2026_cluster_bundle.tar.gz user@your-cluster:~/

# 登录集群解压并安装依赖
ssh user@your-cluster
tar -xzf s_hetmoo_2026_cluster_bundle.tar.gz
cd s_hetmoo_2026
pip install -r cluster/requirements_cluster.txt

# 快速自检（约 15 秒，确认 6/6 单元测试通过）
pytest -v s_hetmoo/test_s_hetmoo.py
```

## 3. 提交 Slurm 并发作业

### 3.1 Phase 4 全量合成确认表（10 基准 × 3 预算 `{300,500,800}` × 8 方法 × 20 种子）
脚本采用 Slurm Job Array（`--array=0-9`），10 个基准分别占一个 16 核节点并行，**全部 4,800 次仿真预计 3–5 小时完成**，且支持随时中断后零损失续跑：

```bash
# 如需指定分区，请先编辑 cluster/submit_phase4_slurm.sh 取消 #SBATCH --partition=... 注释
sbatch cluster/submit_phase4_slurm.sh
```

全部 10 个分片完成后，一键汇总统一 CSV + 配对 Wilcoxon/Holm-Bonferroni 显著性检验表：
```bash
python3 -m cluster.merge_phase4_shards --root experiments/results_phase4_full
```

### 3.2 `ED-Staff-24` 急诊排班 20 种子全预算确认（`N ∈ {300, 500, 800}`, 8 方法）
```bash
sbatch cluster/submit_ed24_slurm.sh
```

### 3.3 `ingolstadt21` v3 官方 45 维真实信控 5 种子并发确认（需集群安装 `sumo`）
```bash
which sumo   # 确认集群已有 headless sumo 可执行文件
sbatch cluster/submit_ingolstadt21_v3_slurm.sh
```

## 4. 本地 Windows 夜间续跑脚本（无需集群时）
```powershell
cd e:\从Dell移动到X1\科研同行\谭真\OR投稿\s_hetmoo_2026
powershell -ExecutionPolicy Bypass -File cluster\run_local_phase4_overnight.ps1
```
所有结果逐条写入 JSONL，随时 `Ctrl+C` 中断后再启动会自动跳过已完成元组。
