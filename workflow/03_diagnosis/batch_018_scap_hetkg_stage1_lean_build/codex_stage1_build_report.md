## Stage 1 实施完成

已在 [s_hetmoo_scap](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap>) 中实现 SCAP-A/B/C、全部六种消融方法及验证套件。仅新增指定的六个文件。

**11 组验证全部通过，45 个 pytest 用例通过，退出码 0。**

### 1. 验证结果

执行命令：

```powershell
pytest -W error -v s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py
```

```text
45 passed in 121.48s
```

通过的验证包括压缩似然与梯度、LODO、独立对比账本、三种方差模型、前向分裂检验、事件概率、572 个覆盖损失算例、凸松弛间隙、延续 KG、跨站点因果隔离、黑箱访问限制、种子封存和逐次决策可复现性。

### 2. 核心代码规模

| 模块 | 总行数 | 非空行数 |
|---|---:|---:|
| [mean_proposals.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py>) | 255 | 227 |
| [variance_event.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap/variance_event.py>) | 293 | 253 |
| [acquisition_report.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py>) | 277 | 250 |
| [runner.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap/runner.py>) | 179 | 168 |
| **核心合计** | **1,004** | **898** |

符合 1,100 行硬上限。另有 [测试套件](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py>) 680 行和 `__init__.py` 5 行。

### 3. 单线程 N=800 实测

使用 SCAP-A、开发种子 100，两组均精确消耗 800 次模拟。

| 指标 | Het-RZDT2 | HD-Nonlin-20 |
|---|---:|---:|
| 采集决策 | 14.516 s | 33.480 s |
| 模拟 | 0.082 s | 0.138 s |
| 模型拟合 | 5.301 s | 16.296 s |
| 推荐与记录 | 17.235 s | 18.025 s |
| 求解器总耗时 | 37.188 s | 67.996 s |
| 端到端耗时 | **37.195 s** | **68.014 s** |
| 唯一设计数 | 368 | 662 |
| 新鲜配对数 | 352 | 117 |
| 接受分裂数 | 8 | 6 |
| 跨站点方差更新数 | 329 | 94 |
| KG 改变决策次数 | 42 | 94 |
| 平均凸松弛间隙 | 0.01937 | 0.04735 |

**两组端到端合计 105.257 秒，低于 200 秒上限。** 另外，800 个站点全部符合条件的冻结 DP 独立测试耗时为 2.588 秒。

### 4. 科学结果与限制

| 指标 | Het-RZDT2 | HD-Nonlin-20 |
|---|---:|---:|
| HV ratio | 0.99393 | 0.94934 |
| CVR | 3.85%（1/26） | 22.22%（4/18） |
| \(U_{\mathrm{cov}}\) | 0.53549 | 0.58953 |
| \(U_{\mathrm{excl}}\) | 0.53549 | 0.58966 |

HD-Nonlin-20 的违反率仍然较高。两组终端推荐也均未获得分布无关站点界限的独立确认。这些单种子结果仅用于 Stage 1 实现和运行时间验证，尚不能支持跨站点信息共享优势的科学结论。

### 5. Git 隔离核验

指定冻结代码目录的差异为空，新增文件全部位于白名单目录。全仓库 `git diff --name-only` 仍有三个实施前已经存在的改动：

```text
workflow/ROADMAP.md
workflow/loop_active.json
workflow/loop_state_code.json
```

本次写入前后的 Git 差异内容完全一致。旧结果目录存在 62 条读取权限提示，沙箱外只读复查的审批请求未通过，因此无法声明全仓库差异为空。

**未启动 Stage 2，未使用确认种子 300–319，未修改冻结模块。**

