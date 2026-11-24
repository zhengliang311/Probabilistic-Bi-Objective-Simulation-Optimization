# 排版编译记录（2026-11-24）

本次仅检查独立修订稿的 TeX 与关键理论页布局，稿中实验数值仍待受影响结果替换。

- 主文：23 页；电子补充材料：21 页。最终 `pdflatex -interaction=nonstopmode -halt-on-error -file-line-error` 均退出 0，交叉引用稳定；无未定义引用、未定义引文或 overfull box。
- 已渲染查看主文第 9、11、21 页，以及 EC 第 3、6、7、8、9、10 页：Total-SSE、独立方向命题、UK、Chernoff 与 HV 公式及适用范围没有截断、重叠或缺失符号。
- 排版修正仅一处：主文实验导语的字面 Markdown 星号改为 TeX 斜体命令。算法与数值未改。
- 非阻断提示：两份日志均有 microtype 的 footnote patch 提示；主文图 4 图注有 1 处 underfull；EC 有 1 处命题行和 10 处原成本表窄列 underfull。保留日志供后续最终排版处理。
- 环境：latexmk 缺少 Perl，改用直接 pdflatex；MiKTeX 用户缓存日志写入被拒绝，但项目内 TeX 日志、辅助文件及 PDF 正常生成。没有安装软件或修改原稿。

两份 PDF 与编译日志均保留在本目录。临时页图已清理；未提交 Git。
