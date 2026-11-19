# 本地研究快照

2026-11-19，按用户要求保存现阶段文件；本次只做本地 Git 提交。

- 当前研究入口：`research_rebuild_20260908/README.md`。方案、执行管线、研究代码、测试、依赖清单、审阅记录和小型结果摘要一起保存。
- 当前重构稿：`research_rebuild_20260908/manuscript/`。全部 TeX 与 BibTeX 源文件、引用的 `outputs/constructive_attainment_summary/attainability_N32.png` 一起保存。
- 历史完整稿、代码与已跟踪的依赖：`Final_Submission/` 保留原独立仓库，以 Git 子模块记录其现有提交；不重写历史。
- Tan 原始稿件、MATLAB 与早期 Python 代码保留在项目根目录及相应子目录。
- 环境依赖：`research_rebuild_20260908/requirements.txt` 和 `research_rebuild_20260908/audit/scheduleurm_prepare_20261016/requirements-linux.txt`。Python/TeX 安装本体不属于源文件依赖；历史 TeX 使用标准宏包。

此快照保存代码与论文依赖，不是整个服务器运行状态备份。原始响应轨迹、模型和大型数值数组、重复 ZIP 交付包、缓存及测试临时输出保留原位置，按 `.gitignore` 排除；固定测试直接依赖的小型输入除外。没有重新下载服务器数据，没有重新运行实验，也没有更新研究结果或宣称论文已完成。

从其他位置取得此仓库时，需同时取得 `Final_Submission` 所记录提交（例如使用 `git submodule update --init`）；当前本地该仓库已经存在。结果摘要的定义与来源以各研究方案和报告为准，不能将不同版本结果合并解释。
