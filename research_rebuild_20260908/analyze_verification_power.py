"""Prespecified binomial-test power and cost; no new simulator observations.

This planning calculation never changes an existing recommendation, cutoff,
sample size, or observed result. Candidate sample sizes are found numerically;
their acceptance thresholds are independently checked by integer arithmetic.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import platform
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy
from scipy.stats import binom


def exact_tail_numerator(successes: int, trials: int, probability: Fraction):
    """Return an exact rational tail using a term recurrence, not beta inversion."""
    if not 0 < probability < 1 or not 0 <= successes <= trials + 1:
        raise ValueError("invalid binomial parameters")
    a, b = probability.numerator, probability.denominator
    denominator = b ** trials
    if successes > trials:
        return 0, denominator
    term = math.comb(trials, successes) * a ** successes * (b - a) ** (trials - successes)
    total = term
    for s in range(successes, trials):
        term, remainder = divmod(term * (trials - s) * a, (s + 1) * (b - a))
        if remainder:
            raise ArithmeticError("binomial integer recurrence lost exactness")
        total += term
    return total, denominator


def exact_threshold_check(n: int, k: int, p0: Fraction, tail: Fraction):
    numerator, denominator = exact_tail_numerator(k, n, p0)
    accepts = numerator * tail.denominator <= denominator * tail.numerator
    previous_rejects = True
    if k > 0:
        numerator_before, denominator_before = exact_tail_numerator(k - 1, n, p0)
        previous_rejects = numerator_before * tail.denominator > denominator_before * tail.numerator
    if not (accepts and previous_rejects):
        raise ArithmeticError("floating threshold failed exact integer comparison")
    return {"integer_acceptance_boundary_checked": True,
            "null_rejection_probability": float(Fraction(numerator, denominator)),
            "minimum_successes": k if k <= n else None}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    p0, tail = Fraction(9, 10), Fraction(1, 60)
    n_values = np.arange(1, 20001)
    thresholds = binom.isf(float(tail), n_values, float(p0)).astype(int) + 1
    true_probabilities = [.91, .925, .95, .975, .99]
    powers = {p: binom.sf(thresholds - 1, n_values, p) for p in true_probabilities}
    fixed_n = [60, 120, 240, 360, 600, 1200]
    fixed_rows, planned_rows = [], []
    for n in fixed_n:
        k = int(thresholds[n - 1])
        row = {"replications_per_original_design": n,
               "maximum_extra_calls_for_three_original_designs": 3 * n,
               **exact_threshold_check(n, k, p0, tail),
               "pointwise_retention_probabilities": {str(p): float(powers[p][n - 1]) for p in true_probabilities}}
        fixed_rows.append(row)
    for p in true_probabilities:
        for target_power in [.8, .9]:
            eligible = np.flatnonzero(powers[p] >= target_power)
            if not len(eligible):
                raise RuntimeError("planning scan did not reach the requested power")
            i = int(eligible[0])
            n, k = i + 1, int(thresholds[i])
            row = {"true_probability_assumption": p, "target_pointwise_retention_probability": target_power,
                   "first_n_found_by_float_scan": n, "attained_power": float(powers[p][i]),
                   "maximum_extra_calls_for_three_original_designs": 3 * n,
                   **exact_threshold_check(n, k, p0, tail)}
            planned_rows.append(row)
    # Independent production API comparison at the actually used 120 replicates.
    from research_v3.terminal_verification import exact_acceptance
    k120 = int(thresholds[119])
    assert k120 == 115
    assert exact_acceptance(k120, 120) and not exact_acceptance(k120 - 1, 120)
    for n in range(1, 41):
        # Exhaustive rational sums independently check the recurrence on small n.
        for k in range(n + 2):
            direct = sum(math.comb(n, s) * 9 ** s for s in range(k, n + 1))
            actual, denominator = exact_tail_numerator(k, n, p0)
            assert actual == direct and denominator == 10 ** n
    result = {
        "purpose": "deterministic_power_and_cost_planning_not_new_performance_evidence",
        "minimum_success_probability": str(p0), "per_original_run_delta": "1/20",
        "original_capacity": 3, "tail_probability_per_original_slot": str(tail),
        "new_simulator_calls": 0, "new_observations": 0,
        "existing_runs_or_validation_protocol_modified": False,
        "power_interpretation": "For one fixed original recommendation with the stated physical success probability and independent Bernoulli replications. Not the probability that an entire three-point set survives.",
        "numerical_scope": "Acceptance boundaries for every reported sample size checked with exact integers. Binomial powers and the exhaustive n=1..20000 planning scan use SciPy floating-point probability functions; no machine-verified global minimum sample-size theorem is claimed.",
        "design_scope": "Different n are separate possible fixed-sample designs; observed validation outcomes must not be inspected to select n and then treated as this fixed-sample test.",
        "fixed_sample_rows": fixed_rows, "candidate_sample_size_rows": planned_rows,
        "environment": {"python": sys.version, "platform": platform.platform(),
                        "numpy": np.__version__, "scipy": scipy.__version__, "matplotlib": matplotlib.__version__},
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "checks": {"small_n_exact_recurrence_comparisons": sum(n + 2 for n in range(1, 41)),
                   "production_120_replication_acceptance_agrees": True}
    }
    write_json(args.output / "power_and_cost.json", result)
    lines = ["# 独立终端验证：检验效力与调用成本", "",
             "这是预先指定二项检验的确定性效力计算，没有新增仿真数据，没有更改已有120次验证方案或任何推荐。物理可行概率要求0.9；每次原运行最多3个建议，统计失效概率0.05，各原建议使用1/60单侧检验。", "",
             "下表效力是**单个原建议**在给定真实成功概率下被保留的概率，不是整个三点组合均被保留的概率。不同样本量是相互独立的设计选项，不能看完验证结果再延长样本并继续套用固定样本保证。", "",
             "| 每个原建议的独立轨迹数 | 最少成功数 | 最多3个建议的额外调用 | p=0.91 | p=0.925 | p=0.95 | p=0.975 | p=0.99 |",
             "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in fixed_rows:
        vals = [str(row["replications_per_original_design"]), str(row["minimum_successes"]), str(row["maximum_extra_calls_for_three_original_designs"])]
        vals += [f'{row["pointwise_retention_probabilities"][str(p)]:.4f}' for p in true_probabilities]
        lines.append("| " + " | ".join(vals) + " |")
    lines += ["", "候选预算来自对1–20000的逐整数扫描；所有下列接受阈值另以精确整数二项尾核查。效力数值仍为浮点计算，候选预算不是经过机器验证的全局最小样本量定理。", "",
              "| 假定真实成功概率 | 目标单点保留概率 | 扫描首个满足的样本量 | 最少成功数 | 实际计算保留概率 | 最多额外调用 |",
              "|---:|---:|---:|---:|---:|---:|"]
    for row in planned_rows:
        lines.append(f'| {row["true_probability_assumption"]} | {row["target_pointwise_retention_probability"]:.0%} | {row["first_n_found_by_float_scan"]} | {row["minimum_successes"]} | {row["attained_power"]:.4f} | {row["maximum_extra_calls_for_three_original_designs"]} |')
    lines += ["", "120次验证对p=0.95的建议只有约44.15%的保留概率。接近0.9边界时，需要的独立重复可能远超60或120次搜索预算。扩大验证可提高效力，但并未证明模型或搜索策略有价值；应联合评价真实可行组合质量、弃权和总成本。", "",
              "预算应在搜索与验证之前统一分配。验证只是可选外部重复制度的推断工具，不能解决严格全过程不重复制度的连续参数推断。此计算没有按已有观测选择更有利的阈值，不构成新的确认研究。", "",
              "图中锯齿来自二项分布的离散接受阈值：逐个增加整数样本量时，检验效力不必单调。因此预算候选来自逐整数扫描，而非假设单调性的二分搜索。", "",
              "![固定样本验证的效力](verification_power.png)", ""]
    (args.output / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.0), constrained_layout=True)
    mask = n_values <= 1200
    for p in true_probabilities:
        axes[0].plot(n_values[mask], powers[p][mask], label=f"p = {p:g}", linewidth=1.2)
    axes[0].axvline(120, color="black", ls=":", lw=1)
    axes[0].set(xlabel="Independent replications per original design", ylabel="Pointwise retention probability", ylim=(0, 1.02), title="Fixed-sample verification power")
    axes[0].legend(fontsize=8, loc="lower right")
    for target, marker in [(.8, "o"), (.9, "s")]:
        selected = [r for r in planned_rows if r["target_pointwise_retention_probability"] == target]
        axes[1].plot([r["true_probability_assumption"] for r in selected], [r["maximum_extra_calls_for_three_original_designs"] for r in selected], marker=marker, label=f"{target:.0%} pointwise power")
    axes[1].set(xlabel="Assumed true success probability", ylabel="Maximum extra calls for three designs", yscale="log", title="Candidate validation budgets")
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=.2)
    fig.savefig(args.output / "verification_power.png", dpi=170)
    plt.close(fig)
    print(json.dumps({"output": str(args.output), "fixed120": fixed_rows[1], "candidate_sample_sizes": planned_rows, "new_simulator_calls": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
