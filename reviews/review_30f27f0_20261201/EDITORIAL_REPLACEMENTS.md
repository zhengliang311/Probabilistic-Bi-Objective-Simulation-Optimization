# OR-v12 已授权文献与算例修订应用稿

按作者最新明确指示，主文和EC不加入Tan相关算法、条目、比较器或结果，数值比较保留五个已发表方法适配实现。以下仅为可审阅应用稿，未改生产文件。

## 1. 主文首次介绍P1–P3

Three five-dimensional problems use objective shapes inspired by the classical ZDT family \citep{ZitzlerDebThiele2000}, with discrete decision domains, input-dependent noise, and physical chance constraints. The disconnected feasible front in Het-ZDT2 is induced by the added constraint. Het-ZDT5-Smooth uses an integer-lattice rational response rather than the original deceptive binary encoding. The Electronic Companion gives the implemented means, standard deviations, thresholds, and domains.

此段只描述当前确实实现的函数与正式经典来源，不宣称研究历史完全独立，也不把P3称为原版ZDT5。

## 2. EC基准说明引领句

Problems P1--P3 use ZDT-inspired objective shapes \citep{ZitzlerDebThiele2000}. The definitions below specify the implemented integer-lattice variants, including their heteroscedastic response distributions and physical chance constraints.

随后逐行给出实际P1–P3函数，不增加新算例、不改变随机响应或既有结果。

## 3. 参考文献条目

Zitzler, E., Deb, K., and Thiele, L. (2000). Comparison of Multiobjective Evolutionary Algorithms: Empirical Results. Evolutionary Computation 8(2), 173–195. DOI:10.1162/106365600568202.

```tex
\bibitem[Zitzler et~al.(2000)]{ZitzlerDebThiele2000}
Zitzler, E., Deb, K., \& Thiele, L. (2000). Comparison of multiobjective evolutionary algorithms: Empirical results. \textit{Evolutionary Computation}, 8(2), 173--195. \href{https://doi.org/10.1162/106365600568202}{doi:10.1162/106365600568202}.
```

已核对作者原全文：[ZDT2000](https://tik-old.ee.ethz.ch/file/28a0c04f18dc488951e02f3cb8fc49a3/ZDT2000.pdf)。文中式(7)/(8)/(11)分别定义经典ZDT1/ZDT2/ZDT5。

## 4. 摘要的正面结果表述

原句：Comparisons with five published comparator implementations reveal a coverage--reliability trade-off rather than uniform frontier dominance.

建议：Across five literature-based comparator implementations, the method delivers structure-dependent frontier gains and improves average recommendation reliability.

完整14胜/7负/29无显著差异、无复制优势与微电网不利结果仍在实验部分保留；摘要只精简重复否定式表述，不改变结论范围。

## 5. 修订档案的准确表达

“统一P1–P3展示名称，并给出经典文献来源及当前函数定义”能够由本轮修改证明；“改名彻底切断研究谱系”不能由改名证明。

“ 五个源于已发表方法的适配实现；具体变化见EC比较器规格表”准确描述目前比较对象；“100%原版高保真已发表基线”不适合用于包含明确项目适配的实现。

## 6. 仅供作者考虑的编辑私密说明方向

本项不是正文/EC替换内容，也不在本轮自动加入投稿信。作者曾称相关稿为另一篇且使用其中部分工作，随后改称仅作写作参考；需最终据实区分具体使用范围。若存在共享的问题或算例构造，可在编辑私密说明中写明真实题名、作者、公开/在审状态、共享材料与当前新增贡献。若作者核实实际仅借鉴组织表达，也可据实说明。不要由工具替作者证明这些事实，也不添加未经核实的年份。

以上已授权文字修订不需要新仿真，不恢复已移出的比较器，不改变已保存数值。
