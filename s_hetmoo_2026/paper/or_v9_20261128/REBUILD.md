# 成稿复现入口

本目录保留主文、电子补充材料、全部 LaTeX／表／图依赖，以及本轮有限公式核验结果。算法源码、原数值结果和历史稿仍位于项目原目录。

在本目录用已配置的 TeX 环境执行：

```text
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
```

首次构建需重复至交叉引用与表宽稳定。随后执行文稿检查与符号／简称目录生成：

```text
python verify_or_v9_manuscript.py
python generate_sfa_audit.py
```

文稿检查读取项目内原有 `results_or_v8_20261128/merged` 小汇总及 `cluster/or_v9_20261128/FIGURE_INPUT_AND_COVERAGE.json`。主文沿用完整参考文献文件；`bibliography_ec.tex` 仅包含补充材料实际引用的 15 个原条目，内容相同。

图形与 `verify_symbolic_proofs.py` 的正式计算在 GPU2 完成，命令、输入位置及终态见 `../../cluster/or_v9_20261128/figures_and_symbolic_task.json` 和 `EXECUTION_RECEIPT.json`。不在本地重新运行仿真或下载原始轨迹。五组图来自保存的 OOS 结果；`S_HetMOO_Proofs.lean` 沿用未变的有理数标量代数补充，不代表完整随机过程定理的机器证明。
