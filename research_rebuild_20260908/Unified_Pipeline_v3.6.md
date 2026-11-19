# 统一执行管线：曲线余量条件的可靠计算

2026-09-09，内部执行版本v3.6。配套 `Research_Plan_v3.6.md` 与 `Progress_20260909_CurvedMargin.md`；旧版本和全部已存记录保留。内部执行语言不进入主文或科学EC。

## 1. 当前范围和实际状态

本轮完成曲线充分性、同r矩形严格差及有限尺度见证的证明与独立数学核查。可靠模块、独立源码和稿件审查均通过；根代理新增35项测试实际通过11.46s，完整263项通过34.08s。科学核心主文22页、EC21页，八步编译无警告；43页均重渲染，31页图像与此前已检查页一致并复用原视觉记录，12个变动/新增页本轮逐页目检及重点原尺寸复查通过。

本轮执行范围仅新模块和确定性正确性测试，不运行原四世界曲线性能面板、不读取旧响应、不新增仿真。下一240条任务只定义，在第5节及独立任务文件中保存。

## 2. 环境和入口

工作目录为 `research_rebuild_20260908/`，当前Python解释器 `D:/miniconda3/python.exe`，3.13.12；依赖见 `requirements.txt`。不为本轮升级环境或覆盖旧源。

| 文件 | 作用 |
|---|---|
| `reviews/curved_margin_success_theorem.md` | 已完成条件证明、严格事件差、有限尺度选择和适用边界 |
| `reviews/curved_margin_verification_specification.md` | 新模块和正确性测试规格，无性能面板 |
| `research_v3/curved_margin_condition.py` | 已完成纯事件积分与条件发布模块，独立源码审查通过 |
| `research_v3/tests/test_curved_margin_condition.py` | 新35项独立正确性测试，实际11.46s通过 |
| `reviews/curved_margin_implementation_independent_review.md` | 完整源码、光滑积分核前提、几何、分位及发布方向的独立核查 |
| `reviews/curved_margin_manuscript_independent_check.json` | 新科学小节的最终公式和范围独审 |
| `reviews/curved_margin_scientific_text_read_review.md` | 新主文/EC科学用语和范围只读审查 |
| `reviews/curved_margin_fixed_panel_next_task.md` | 下一240条固定解析条件诊断，仅任务定义 |

原模型、分布、固定终点决策保持既有接口。旧矩形模块与三个事件上限重演见v3.5，60条完整积分和两个独立审计见v3.4，更早同数据研究与成本见v3.2/v3.3。

## 3. 本轮核查及已实现接口

在研究目录可执行：

```powershell
python -m pytest -q research_v3/tests/test_curved_margin_condition.py -p no:cacheprovider
python -m pytest -q tests research_v3/tests -p no:cacheprovider
```

第一条只覆盖新模块，根代理已实际完成35项并通过；第二条是完整已有实现，实际263项通过34.08s。实际计数、耗时和返回码保存在本轮审计档案；没有新变化或未解决失败时不为提高计数重复运行。固定正确性测试中确实计算了曲线积分，零新增的是仿真/响应和原问题性能面板。

已实现纯事件接口为 `curved_probability_bounds(sample_size, precision, minimum_scale, r, *, tolerance=Fraction(1,10**6), max_leaves=4096)`，其中precision是精确T。条件接口 `check_curved_margin_condition` 消费公开数组、完整域、离线源参数、唯一采样键、rho/kappa、精确r和eta，并另含相同数值配置；可省略数值配置使用默认值，或传精确有理数，不能传浮点1e-6。此处不填写新的原世界候选参数，也不提供一个尚未实现的240行runner命令。

## 4. 必须核对的数值合同

r的CDF上端须≤beta+kappa，且r>z_plus；不能用负r平方形成伪区间。N为12/24/32，T从唯一键列表精确计算。原H0及余量集合分别proven/possible，完整公开尺度遍历是几何求解，不扩展成kappa/r性能搜索。只有正质量proven见证才能发布安全下界；possible只诊断。

纯积分只报告数学事件包络，条件层另证明分位、余量和质量。q_r>256的遗漏尾下端0、上端可靠，尾宽进入精度。工作上限耗尽保留有效下界和未收敛状态，不伪称精度达标，不把未达精度当作所有下界失效。积分上端不是实际算法成功上界。

测试必须区分非法输入、空事件、参考H0=0、无proven见证、possible仍可行、分位未定、数值未收敛和eta=None。同r严格矩形差只比较充分事件，不能验证出实际算法性能提升；独立高精度积分是交叉核查，不替代可靠余项证明。

## 5. 下一240条任务尚未运行

严格按 `reviews/curved_margin_fixed_panel_next_task.md`：原4世界×3个N×5个旧正kappa×4个rho=240行，精度顺序、容量三和完整参数域保持。新增原始调用、重放与确认均为0。

先用固定80位CDF和共同[z_plus,2]括区、最多40次可靠有理二分取得五个r；跨界时立即停并保留已证左端，不根据结果改变精度或阈值。只有完成40次才声明宽度<1e−12；全部五个分位记录先保存，随后才处理条件行。

条件不满足或未定仍留行，不调用积分时记明确的null身份，不能伪计0积分。只有相同N/T/s_min/r/临界值和算术配置才可复用。所有有效下界按同世界/N/rho/容量/模型域/总调用制度配对旧信息U；不同kappa分析不变成独立样本或新的方法确认。

正式执行前核对积分默认数值规格并保存来源。没有本轮新结果可以支持启动更多世界、选择成功kappa或修改原域；当前不运行这个下一任务。

## 6. 交付与科学文本

实际新35项与全套263项测试、末次八步编译及视觉核查均已完成，测试证据为 `audit/curved_margin_pytest_result.json`。主文22页、EC21页全部43页重渲染；31页PNG摘要与先前已目检页相同并复用其视觉证据，本轮通过5张接触表逐页目检主文15–22页和EC18–21页共12个变动/新增页，另原尺寸复查主文15/16/17及EC19/20，无裁切、重叠或缺符号。最终来源与交付由 `audit/update_curved_margin_validation.py` 汇集。原主文/EC小节只读审查与版式通过均不等于完整投稿稿就绪。

保持核心理论在主文，额外可靠算术细节在EC；所有项目版本和执行记录在审计档案。新条件只针对已声明Gaussian范围，不能代替一般稀疏非凸、随机双目标、工程适配或独立确认的未完成研究。
