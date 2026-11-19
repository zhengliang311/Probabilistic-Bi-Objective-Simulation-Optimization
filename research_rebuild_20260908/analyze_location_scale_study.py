"""Summarize disjoint seed blocks without treating nested paired rows as iid."""
import argparse
import json
from pathlib import Path
from statistics import mean

from research_v3.run_continuous_reference import _atomic_json, _sha256


def run(sources, output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Choose a fresh summary directory")
    rows, seen, metadata, seen_blocks = [], set(), [], set()
    reference_configuration = None
    actual_calls = unique_scenarios = 0
    for source in sources:
        source = Path(source).resolve()
        block = json.loads((source/"run_results.json").read_text(encoding="utf-8"))
        summary = json.loads((source/"summary.json").read_text(encoding="utf-8"))
        protocol = json.loads((source/"protocol.json").read_text(encoding="utf-8"))
        configuration = {key: protocol[key] for key in ("public_problem", "worlds", "policies",
            "nested_budgets", "learner_parameters", "quantization_resolution")}
        if reference_configuration is not None and configuration != reference_configuration:
            raise ValueError("The supplied blocks have different scientific configurations")
        reference_configuration = configuration
        identities = {(row["world_index"], row["seed"]) for row in block}
        if seen_blocks & identities:
            raise ValueError("World/seed blocks must be disjoint across source directories")
        seen_blocks.update(identities)
        for row in block:
            identity = (row["world_index"], row["policy"], row["seed"], row["budget"])
            if identity in seen:
                raise ValueError("Duplicate observational result across seed blocks")
            seen.add(identity)
            rows.append(row)
        actual_calls += summary["counts"]["online_reserved"]
        unique_scenarios += summary["unique_generated_online_scenarios"]
        metadata.append({"path": str(source), "results_sha256": _sha256(source/"run_results.json"),
                         "protocol_sha256": summary["protocol_sha256"], "source_hashes": summary["source_hashes"]})
    # The runner changed only to add an explicit disjoint seed range and input
    # validation. Model, mechanism and numerical arithmetic must match exactly.
    for filename in ("location_scale_reference.py", "location_scale_problem.py", "certified_numeric.py"):
        if len({item["source_hashes"][filename] for item in metadata}) != 1:
            raise ValueError("The supplied blocks use different scientific implementations")
    output.mkdir(parents=True)
    groups, paired = [], []
    for budget in sorted({row["budget"] for row in rows}):
        for policy in sorted({row["policy"] for row in rows}):
            subset = [row for row in rows if row["budget"] == budget and row["policy"] == policy]
            group = {"policy": policy, "budget": budget, "runs": len(subset),
                **{name: sum(row[name] for row in subset) for name in (
                    "abstention", "unsafe_terminal", "unsafe_anytime", "true_parameter_excluded_anytime",
                    "probability_band_failure_with_1e_12_diagnostic_tolerance")},
                **{"mean_"+name: mean(row[name] for row in subset) for name in (
                    "relative_hypervolume", "regret", "terminal_candidate_count")}}
            groups.append(group)
        by_key = {(row["world_index"], row["seed"], row["policy"]): row for row in rows if row["budget"] == budget}
        differences = []
        for world, seed in sorted({(world, seed) for world, seed, _ in by_key}):
            precision = by_key[(world, seed, "known_precision_order")]
            uniform = by_key[(world, seed, "uniform_without_replacement")]
            differences.append(precision["relative_hypervolume"]-uniform["relative_hypervolume"])
        paired.append({"budget": budget, "paired_seed_world_blocks": len(differences),
            "mean_relative_hypervolume_difference_precision_minus_uniform": mean(differences),
            "strict_improvement_count": sum(value > 0 for value in differences),
            "exact_tie_count": sum(value == 0 for value in differences),
            "strict_deterioration_count": sum(value < 0 for value in differences),
            "inference": "descriptive paired differences on four fixed worlds; no population superiority test"})
    summary = {"scope": "restricted_two_parameter_Gaussian_development", "sources": metadata,
        "online_trajectory_calls": actual_calls, "unique_design_specific_noise_scenarios": unique_scenarios,
        "independent_evaluation_calls": 0, "runs": len({(row["world_index"],row["seed"],row["policy"]) for row in rows}),
        "nested_terminal_rows": len(rows), "groups": groups, "paired_comparisons": paired,
        "statistical_unit": "a seed within one fixed world and policy; two budgets nested and two policies paired",
        "not_an_independent_confirmation_study": True}
    _atomic_json(output/"summary.json", summary)
    text = ["# 二维连续位置—尺度开发研究", "", "本报告合并不重叠的种子0与1–3；四个世界事先固定，两个预算为同一运行的前缀。", "",
            f"共{summary['runs']}次运行、{len(rows)}条预算结果、{actual_calls}次实际在线调用；策略间共享设计特定随机数，对应{unique_scenarios}个不同随机场景。没有外部重复评价调用。", "",
            "| 顺序 | 预算 | 弃权/运行 | 错误推荐 | 平均相对可行超体积 | 平均绝对遗憾 |",
            "|---|---:|---:|---:|---:|---:|"]
    for row in groups:
        text.append(f"| {row['policy']} | {row['budget']} | {row['abstention']}/{row['runs']} | {row['unsafe_terminal']} | {row['mean_relative_hypervolume']:.6f} | {row['mean_regret']:.6f} |")
    text += ["", "相对超体积以各世界真实可行的容量3最优值为分母。零观察错误不能证明稀有错误率，更不能弥补高弃权。四个固定世界不是随机抽取的外部实例。", "",
             "各预算对两种顺序进行配对："]
    for row in paired:
        text.append(f"- N={row['budget']}：精度顺序严格改善{row['strict_improvement_count']}对，平局{row['exact_tie_count']}对，恶化{row['strict_deterioration_count']}对；平均相对超体积差{row['mean_relative_hypervolume_difference_precision_minus_uniform']:.6f}。")
    text += ["", "两个未知参数为共同位置与共同方差倍率；相对异方差形状及两个目标仍已知。这不是高维未知尺度函数或未知稀疏支持方法的验证。源文件、全部原推荐及独立复算范围见对应输出与reviews目录。"]
    (output/"REPORT.md").write_text("\n".join(text)+"\n", encoding="utf-8")
    return {key: value for key, value in summary.items() if key != "sources"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.sources, args.output), indent=2))
