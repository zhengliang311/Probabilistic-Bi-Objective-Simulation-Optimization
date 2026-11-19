# 两固定采样序列新噪声比较：一手来源索引

核验日期：2026-09-09。只采用原始研究论文或软件作者的官方文档；没有引用搜索摘要代替正文。下述资料支持标准方法及术语，不是本项目终端性能或新颖性证据。

1. **Holm, S. (1979). A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics, 6(2), 65–70.** [JSTOR 正式记录](https://www.jstor.org/stable/4615733)；[大学机构保存的原文扫描件](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf)。正式页面本次只有访问框架，实际阅读扫描件 §2、Theorem 1（印刷页 66–67），确认其逐步 Bonferroni 规则与任意真原假设组合下的错误率控制。相关论证不要求检验独立；不将此控制延伸为未校准的效应量或方向同时区间。

2. **Fagerland, M. W., Lydersen, S., and Laake, P. (2013). The McNemar test for binary matched-pairs data: mid-p and asymptotic are better than exact conditional. BMC Medical Research Methodology, 13, 91. DOI: 10.1186/1471-2288-13-91.** [出版社原始论文 PDF](https://bmcmedresmethodol.biomedcentral.com/counter/pdf/10.1186/1471-2288-13-91.pdf)。实际阅读 Methods 的 matched-pairs notation 和 exact conditional 小节（PDF 页 2–3），尤其式 (3)–(4)。该文区分 exact、mid-p 和 asymptotic；本项目选择 exact 是预定有限样本错误率控制的取舍，不能歪写为论文推荐 exact 的检验力。未复制其临床数据或实验结论。

3. **NumPy Developers. Parallel random number generation.** [官方文档](https://numpy.org/doc/stable/reference/random/parallel.html)。实际阅读 SeedSequence 与 Sequence of integer seeds 小节。用于支持唯一身份组成整数序列的可复现流设计；文档强调流分离的高概率性质，不能用它证明本次机器输出是理想独立正态随机源，或证明与所有历史状态绝无碰撞。文档建议变动身份置于前方以适应与 spawn 混用；本项目沿用预先指定四元组时应明确禁止与 spawn 混用，而不是运行后更换种子规则。

4. **NumPy Developers. Permuted congruential generator (64-bit, PCG64).** [官方文档](https://numpy.org/doc/stable/reference/random/bit_generators/pcg64.html)。实际阅读 State and Seeding、Compatibility Guarantee。固定 seed 的整数流可复现性不等于所有版本的正态变换调用都自动相同，因此仍保存 NumPy 版本和调用方式。此次不更换 PCG64 算法或进行 PRNG 质量实验。

本地数学依据：`regression_lr_distribution_proof.md` 的有限样本 Gaussian 联合似然 pivot，以及 `regression_lr_information_independent_review.md` 的可靠支持函数和终端安全范围。本次只复核其对另一满秩固定设计的适用性，不重算校准，不读取历史响应。
