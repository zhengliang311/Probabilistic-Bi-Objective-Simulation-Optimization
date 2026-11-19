"""Descriptive oracle cost of a probability margin on the opened mechanisms.

Analytical evaluation only, never an input to sampling or recommendation.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy

from research_v3.mechanisms import public_problem, MechanismEnvironment
from research_v3.decisions import optimal_portfolio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    problem = public_problem()
    levels = [.9, .91, .925, .95, .975, .99]
    families = ["sparse_aligned", "homoscedastic", "skew_tail"]
    rows = []
    for family in families:
        for instance in range(6):
            truth = MechanismEnvironment(problem, family, instance, 0).evaluator_truth()
            p = truth["probability"]
            _, baseline = optimal_portfolio(problem.objectives, p >= .9, 3, problem.reference)
            previous_value = baseline
            for level in levels:
                eligible = p >= level
                keys, value = optimal_portfolio(problem.objectives, eligible, 3, problem.reference)
                if value > previous_value + 1e-12:
                    raise ArithmeticError("A nested chance-feasible set increased the exact optimum")
                previous_value = value
                rows.append({"family": family, "instance": instance, "minimum_probability": level,
                             "probability_margin_above_original_requirement": level - .9,
                             "feasible_designs": int(np.count_nonzero(eligible)),
                             "oracle_portfolio_indices": list(keys),
                             "oracle_portfolio_probabilities": p[keys].tolist(),
                             "oracle_hypervolume": value, "original_oracle_hypervolume": baseline,
                             "oracle_value_ratio": value / baseline if baseline > 0 else None,
                             "oracle_value_loss": max(0., baseline - value),
                             "oracle_empty": len(keys) == 0})
    summary = []
    for family in families:
        for level in levels:
            group = [row for row in rows if row["family"] == family and row["minimum_probability"] == level]
            ratios = [r["oracle_value_ratio"] for r in group if r["oracle_value_ratio"] is not None]
            summary.append({"family": family, "minimum_probability": level, "instances": len(group),
                            "mean_oracle_value_ratio": float(np.mean(ratios)),
                            "minimum_oracle_value_ratio": float(min(ratios)),
                            "mean_oracle_value_loss": float(np.mean([r["oracle_value_loss"] for r in group])),
                            "mean_feasible_designs": float(np.mean([r["feasible_designs"] for r in group])),
                            "empty_oracle_instances": sum(r["oracle_empty"] for r in group)})
    base = Path(__file__).resolve().parent
    result = {"purpose": "posthoc_descriptive_oracle_margin_cost_on_opened_development_instances",
              "not_an_algorithm_result": True, "new_simulator_calls": 0,
              "new_random_observations": 0, "learning_or_frozen_recommendations_modified": False,
              "interpretation": "Exact deterministic candidate-set optima evaluated using analytical mechanism probabilities, all in ordinary float64. This is a diagnostic of the decision problem, not a confidence guarantee or deployable policy.",
              "dependence": "Six opened instance identities per family; mechanism families share instance parameters. No new confirmatory instances or significance tests.",
              "source_hashes": {str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__).resolve(), base / "research_v3/mechanisms.py", base / "research_v3/decisions.py"]},
              "environment": {"python": sys.version, "numpy": np.__version__, "scipy": scipy.__version__},
              "rows": rows, "summary": summary}
    (args.output / "margin_cost.json").write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    lines = ["# 概率间隔的最优组合质量代价", "",
             "本分析仅使用已打开的三个机制、每族六个实例的解析评价函数，计算更严格概率要求下的最优容量三组合。没有新增仿真观测，不用于选点、不改变既有学习器或冻结建议。这是事后问题诊断，非算法性能、非独立确认。", "",
             "表中相对价值为更严格机会约束下的最优超体积除以原0.9要求下的最优超体积，然后在六个实例内平均。真实概率已知的最优组合只是评价参照，不是可以部署的推荐。全部数值计算使用float64。", "",
             "| 机制 | 最低成功概率 | 平均最优相对价值 | 最小实例相对价值 | 平均可行设计数/289 | 无可行最优组合实例数/6 |",
             "|---|---:|---:|---:|---:|---:|"]
    for row in summary:
        lines.append(f'| {row["family"]} | {row["minimum_probability"]} | {row["mean_oracle_value_ratio"]:.4f} | {row["minimum_oracle_value_ratio"]:.4f} | {row["mean_feasible_designs"]:.1f} | {row["empty_oracle_instances"]} |')
    lines += ["", "该诊断应与固定样本验证效力一起解释：远离机会边界的方案更容易获得可靠验证，但其最优组合质量通常更低，甚至可能不存在。不能只靠把概率预测阈值调高来宣称解决可靠且有用的推荐；仍须统计推断及全部成本评价。不同概率水平在同一实例内嵌套、强相关，不能把它们当独立证据。", "",
              "![概率间隔与组合质量](probability_margin_cost.png)", ""]
    (args.output / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    fig, ax = plt.subplots(figsize=(7.1, 4.0), constrained_layout=True)
    names = {"sparse_aligned": "Aligned heteroscedastic", "homoscedastic": "Homoscedastic", "skew_tail": "Skewed mixture"}
    for family in families:
        subset = [row for row in summary if row["family"] == family]
        ax.plot(levels, [r["mean_oracle_value_ratio"] for r in subset], marker="o", label=names[family])
    ax.set(xlabel="Minimum physical success probability", ylabel="Mean oracle value relative to p >= 0.9", ylim=(0, 1.05), title="Decision cost of a probability margin")
    ax.grid(alpha=.2)
    ax.legend(fontsize=9)
    fig.savefig(args.output / "probability_margin_cost.png", dpi=170)
    plt.close(fig)
    print(json.dumps({"output": str(args.output), "new_simulator_calls": 0,
                      "selected_summary": [r for r in summary if r["minimum_probability"] in (.95, .975)]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
