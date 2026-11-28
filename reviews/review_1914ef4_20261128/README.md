# 1914ef4 独立评审交付入口

日期：2026-11-28。基线：cc2dd95；被评审提交：f1f2bb8、1914ef4。

目录：E:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_1914ef4_20261128

## 主要交付

- [完整评审 Markdown](E:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_1914ef4_20261128/Review_1914ef4_20261128.md) · [PDF，9 页](E:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_1914ef4_20261128/Review_1914ef4_20261128.pdf)
- [逐步改进方案 Markdown](E:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_1914ef4_20261128/Improvement_Plan_1914ef4_20261128.md) · [PDF，3 页](E:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_1914ef4_20261128/Improvement_Plan_1914ef4_20261128.pdf)
- [英文与公式应用稿 LaTeX](E:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_1914ef4_20261128/Editorial_Rewrite_1914ef4_20261128.tex) · [PDF，12 页](E:/从Dell移动到X1/科研同行/谭真/OR投稿/reviews/review_1914ef4_20261128/Editorial_Rewrite_1914ef4_20261128.pdf)

评审肯定本轮有效修订，集中处理真实剩余问题：补齐复制分配评分、终端混合量与确认排序；修正 Fig. 4–5 的估计量轴标及 Fig. 4(b) 被裁低尾；精修公式解释、段落结构和内部语言。当前没有支持新增优化仿真的实现错误证据。

英文应用稿采用两篇 OR 全文的论证方式，以原创文字给出可直接回填的段落、逐行数学关系与图注。它是独立编辑稿，不是已经覆盖生产论文的新版主文或 EC。原提交、生产源码、论文和实验结果均未修改；本次未作 Git 提交。

## 证据笔记

- core_theory_notes.md：公式、算法和源码映射。
- execution_results_notes.md：数值不变量、Scheduleurm 终态、取证与图形。
- organization_literature_notes.md：两篇 OR 全文、Tan Word、术语与结构。

## 文档生成与检查

build_review_pdfs.py 从两份 Markdown 生成中文 PDF，使用 ReportLab、pypdf 与 Windows 中文字体。英文应用稿用 pdflatex 编译两遍，第二遍退出 0，文档日志无未定义引用或 overfull box；系统级 MiKTeX 日志目录有写入提示，但项目输出及本地文档日志成功生成。

三份最终 PDF 均已渲染查看全页接触表；英文第 6、8 页的关键公式另作整页查看。没有新运行优化实验或形式化证明，也没有将文档编译成功当作科学验收。tmp/ 存放文档生成与预览材料，不属于论文依赖。
