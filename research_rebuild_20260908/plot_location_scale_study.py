"""Scientific figures for the fixed two-parameter Gaussian mechanism."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from research_v3.location_scale_problem import make_location_scale_problem, LocationScaleEvaluator


def plot_worlds(output):
    output = Path(output).resolve()
    if output.exists() and any(path.name not in {"optimal_portfolios.png", "optimal_portfolios.svg", "README.md"} for path in output.iterdir()):
        raise FileExistsError("The figure directory contains files unrelated to these derived figures")
    output.mkdir(parents=True, exist_ok=True)
    problem = make_location_scale_problem()
    objectives = np.asarray(problem.objectives, dtype=float)
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 7.2), sharex=True, sharey=True)
    for ax, (theta, variance) in zip(axes.flat, problem.corner_parameters):
        optimum = LocationScaleEvaluator(problem, theta, variance).all_optimal_portfolios()
        feasible = np.zeros(len(objectives), dtype=bool)
        feasible[list(optimum["eligible_keys"])] = True
        ax.scatter(*objectives[~feasible].T, marker="x", c="#b2b8c0", s=27, linewidths=1, label="Infeasible design")
        ax.scatter(*objectives[feasible].T, c="#267b9e", s=29, label="Feasible design")
        for portfolio in optimum["optimal_portfolios"]:
            selected = objectives[list(portfolio)]
            selected = selected[np.argsort(selected[:,0])]
            ax.plot(*selected.T, color="#b34960", linewidth=1.3, alpha=.8, zorder=3)
        chosen = sorted({key for portfolio in optimum["optimal_portfolios"] for key in portfolio})
        ax.scatter(*objectives[chosen].T, facecolors="none", edgecolors="#b34960", s=100, linewidths=1.8,
                   label="Member of an optimal portfolio", zorder=4)
        ax.set_title(rf"$\theta={float(theta):.2f},\ v={float(variance):.1f}$", fontsize=12)
        ax.set_xlim(0,1)
        ax.set_ylim(0,1)
        ax.set_aspect("equal")
        ax.grid(alpha=.14)
        ax.spines[["top","right"]].set_visible(False)
        ax.text(.97,.97,f"{len(optimum['eligible_keys'])} feasible designs\n"
                f"{len(optimum['optimal_portfolios'])} optimal portfolio(s)", transform=ax.transAxes,
                fontsize=8.2, ha="right", va="top")
    for ax in axes[-1,:]:
        ax.set_xlabel("First objective (minimize)")
    for ax in axes[:,0]:
        ax.set_ylabel("Second objective (minimize)")
    handles, labels = axes[0,0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(.5,.012))
    fig.suptitle("Optimal portfolios under four parameter settings", fontsize=13, y=.988)
    fig.text(.5,.932,"Success probability ≥ 0.90; at most three designs per portfolio", ha="center", fontsize=9.5)
    fig.tight_layout(rect=(0,.058,1,.918))
    fig.savefig(output/"optimal_portfolios.png", dpi=240)
    fig.savefig(output/"optimal_portfolios.svg")
    plt.close(fig)
    (output/"README.md").write_text(
        "# 已知参数的最优组合图\n\n四个世界在任何随机实验之前确定。蓝点表示真实机会可行设计，红圈及连线表示全部精确并列的容量3最优组合。灰叉为不可行设计。连线只帮助识别离散组合，不表示中间控制可行或目标连续插值。\n\n"
        "这是解析评价图，不是学习器推荐结果，不产生仿真观测，也不能用作算法效力证据。四个世界完整最优组合集合两两不相交的精确核查见 ../location_scale_design_audit/。\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    plot_worlds(parser.parse_args().output)
