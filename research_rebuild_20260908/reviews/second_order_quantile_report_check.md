# 二阶积分展示核验说明

2026-09-10。正式报告生成且完整数值独审通过后，只执行一次 `reviews/check_second_order_quantile_report.py`，实际exit 0，输出编号b0e033。结果为 `passed_read_only_display_check`，检查内部计时6.287416秒。没有修改正式结果、报告、图表、生产源或旧文件。

检查用标准库及精确Fraction重建展示事实，没有导入生产数值核或报告生成器。逐项核对10行新旧概率、40个端点及其六位向外显示、内部/总宽与旧宽除新宽、2行计算成本、10行活动/零/回退诊断，共22行正文数值表。还独立累加8040个保存的最终叶条件记录的状态与宽贡献，核对折叠全域倍数、原范围/最终范围及父节点交集带来的额外收紧；没有重新评价任何叶概率或Taylor余项。

全部18247个新旧时间—宽度图源点和十组CDF图源端点与原记录一致。图中浮点坐标是展示，不是新的外向概率证明。PNG文件类型、SVG标签与禁止出现的内部词作静态检查；图像实际视觉检查由根任务另行承担。

两轮完成记录、冻结来源副本、独立数值审计的complete/summary/protocol/events及全产物绑定、展示来源与输出摘要均通过。旧参考7个双阶完成条件及3个未完成条件原样保留；没有补算参考。未把二维未达到规定精度写成收敛，也未把未达标旧计算时间冒称达标时间的速度比。

本检查与报告生成器独立，但检查者也编写了二阶数值核。因此这里只声明**展示与保存证据的一致性**；概率可靠性仍由其他代理完成的全数值独审承担，不能重复算作第二份独立生产算法验证。

| 记录 | SHA-256 |
|---|---|
| reviews/second_order_quantile_report_check.json | cb480345c8d64508041110c54dc893a8ec9cbb2311a185fafd2f9100536957cd |
| outputs/second_order_quantile_summary/REPORT.md | ad7e216300dd42463e7c3dd004769e17548c6eb1c4114d786e9e6f8919a5033e |
| outputs/second_order_quantile_summary/comparison.json | f04cdc97b75e17ebf388915f2e4cabdf1a7264a1ca689d2acd02b5144bd8eb84 |
| outputs/second_order_quantile_summary/plot_data.json | 82823794277e04b6c22aeba3ffc79ee5c5ffc50ac7ec70670ae4e4775a4c9b9d |

本次新增特殊函数评价、积分、响应、随机生成、拟合与推荐均为零；未读取原性能原始响应。
