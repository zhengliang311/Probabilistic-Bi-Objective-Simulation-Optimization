# 两参数机制的解析结构检查

本目录不包含仿真观测或优化性能结果。

- `design_specification_before_evaluation.json`：解析检查前固定的公开问题、参数域、九锚点和结构条件。
- `public_problem.json`：公开32点域、Fraction参数、目标及四角/九点面板。
- `candidate_1_analysis.json`：全部九个锚点、所有精确并列最优组合、36个锚点对的答案集合关系、无先验可推荐点的有理数见证。
- `../../reviews/location_scale_problem_review.md`：公式、接口、预算与解释范围。
- `../../reviews/audit_location_scale_design.py`：解析审计程序；拒绝覆盖已有结果，不执行采样器。

唯一候选一次通过事前结构条件。最优组合迁移是解析问题结构，不能作为某个学习算法的改善或独立确认。
