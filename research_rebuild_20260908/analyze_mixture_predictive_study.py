"""Summarize the complete paired predictive-density comparison."""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import json
from pathlib import Path

from research_v3.run_continuous_reference import _atomic_json, _sha256


def analyze(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError("Choose a new analysis directory")
    rows = json.loads((source / "run_results.json").read_text(encoding="utf-8"))
    identities = {(r["world_index"], r["policy"], r["seed"], r["budget"]) for r in rows}
    policies = ("uniform_without_replacement", "known_precision_order")
    expected = {(world, policy, seed, budget) for world in range(4) for policy in policies for seed in range(4) for budget in (12, 24)}
    if identities != expected or len(rows) != len(expected):
        raise ValueError("The complete four-world, four-seed, two-order, two-budget panel is required")
    groups, worlds = [], []
    for policy in policies:
        for budget in (12, 24):
            selected = [r for r in rows if r["policy"] == policy and r["budget"] == budget]
            group = {"policy": policy, "budget": budget, "rows": len(selected)}
            for method in ("original", "mixture", "baseline"):
                values = [F(r[method + "_feasible_hypervolume_exact"]) / F(r["oracle_hypervolume_exact"]) for r in selected]
                group[method + "_mean_relative_hypervolume_exact"] = str(sum(values) / len(values))
                group[method + "_mean_relative_hypervolume"] = float(sum(values) / len(values))
                group[method + "_abstentions"] = sum(r[method + "_abstention"] for r in selected)
                group[method + "_unsafe_recommendations"] = sum(r[method + "_unsafe_terminal"] for r in selected)
            for comparator in ("original", "baseline"):
                differences = [F(r["mixture_feasible_hypervolume_exact"]) - F(r[comparator + "_feasible_hypervolume_exact"]) for r in selected]
                group["mixture_vs_" + comparator] = {"improved": sum(d > 0 for d in differences), "tied": sum(d == 0 for d in differences), "decreased": sum(d < 0 for d in differences)}
            groups.append(group)
            for world in range(4):
                subset = [r for r in selected if r["world_index"] == world]
                worlds.append({"world_index": world, "policy": policy, "budget": budget,
                    **{method + "_abstentions": sum(r[method + "_abstention"] for r in subset) for method in ("original", "mixture", "baseline")},
                    **{method + "_mean_relative_hypervolume": float(sum(F(r[method + "_feasible_hypervolume_exact"]) / F(r["oracle_hypervolume_exact"]) for r in subset) / 4) for method in ("original", "mixture", "baseline")}})
    summary = {"source_results_sha256": _sha256(source / "run_results.json"), "source_protocol_sha256": _sha256(source / "protocol.json"),
               "groups": groups, "world_groups": worlds, "runs": 32, "nested_rows": 64,
               "new_online_trajectory_calls": 0, "new_independent_evaluation_calls": 0,
               "scope": "paired development reanalysis with four fixed worlds; nested budgets and shared scenarios are dependent"}
    output.mkdir(parents=True, exist_ok=False)
    _atomic_json(output / "summary.json", summary)
    lines = ["# 公共混合预测密度：完整配对开发结果", "",
             "同一批768条原响应、32条运行、64条嵌套预算结果。新增仿真与独立确认样本均为0；两顺序之间还共享276个场景身份。均值由逐行有理超体积与各世界最优值重新计算。", "",
             "原位置预测与混合预测保持相同连续参数域、时间一致误差界、排除阈值和计算预算。传统Gaussian对照只保护事先规定的固定顺序与12/24两时点，保证范围不同。", "",
             "| 顺序 | N | 原方法弃权/16 | 混合弃权/16 | 传统弃权/16 | 原相对HV | 混合相对HV | 传统相对HV |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for g in groups:
        name = "均匀排列" if g["policy"] == policies[0] else "已知精度顺序"
        lines.append(f"| {name} | {g['budget']} | {g['original_abstentions']} | {g['mixture_abstentions']} | {g['baseline_abstentions']} | {g['original_mean_relative_hypervolume']:.6f} | {g['mixture_mean_relative_hypervolume']:.6f} | {g['baseline_mean_relative_hypervolume']:.6f} |")
    lines.extend(["", "相对HV以该世界真实可行、至多三个设计的最优超体积为分母。空推荐记0。以下保留所有改善、平局和恶化；不进行事后总体优越性检验。", "",
                  "| 顺序 | N | 混合比原方法改善/平局/恶化 | 混合比传统对照改善/平局/恶化 |", "|---|---:|---|---|"])
    for g in groups:
        def counts(label):
            value = g[label]
            return f"{value['improved']}/{value['tied']}/{value['decreased']}"
        lines.append(f"| {g['policy']} | {g['budget']} | {counts('mixture_vs_original')} | {counts('mixture_vs_baseline')} |")
    lines.extend(["", "| 世界 | 顺序 | N | 原/混合/传统弃权数（各4） | 原/混合/传统平均相对HV |", "|---:|---|---:|---|---|"])
    for row in worlds:
        abstentions = "/".join(str(row[m + "_abstentions"]) for m in ("original", "mixture", "baseline"))
        values = "/".join(f"{row[m + '_mean_relative_hypervolume']:.6f}" for m in ("original", "mixture", "baseline"))
        lines.append(f"| {row['world_index']} | {row['policy']} | {row['budget']} | {abstentions} | {values} |")
    lines.extend(["", "零观测到的错误不能作为小样本风险保证；数学保证仍以正确完整条件Gaussian模型、可靠观测区间和数值包络为前提。时间一致性也不能自动保证非空推荐或低组合损失。全路径安全诊断、预测评分和共同不可行参数分析见独立复核文件，不从上述嵌套64行构造独立二项区间。", ""])
    (output / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    print(json.dumps(analyze(arguments.source, arguments.output), ensure_ascii=False, indent=2))
