"""Rebuild the five vector figures and seven booktabs fragments from local evidence.

Requires Python 3.10+, Matplotlib, NumPy and SciPy. Run from any directory.
"""

import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib as mpl
import numpy as np
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon, Rectangle
from matplotlib.ticker import NullLocator
from scipy.stats import t

DATA = Path(__file__).resolve().parents[3] / "s_hetmoo_cov" / "verification"
PAPER = Path(__file__).resolve().parents[1]
DIAG = Path(__file__).resolve().parents[4] / "workflow" / "03_diagnosis" / "batch_016_rpr_hetkg_stageA0_profile_and_build" / "hpc_stageA0_p6_outputs"
FIGURES, TABLES = PAPER / "figures", PAPER / "tables"
ED, MG = "ED-Staff-24", "Microgrid-BESS-24"
METHODS = ("SHetKG", "SAASBO-cMOO", "BoTorch-qLogNEHVI", "hetGP-cParEGO",
           "SK-MOO-MOCBA", "MORBO-c")
NAVY, RED, TEAL, GOLD = "#1B365D", "#B22222", "#00798C", "#AA6700"
INK, SLATE, GRID = "#17283C", "#52616C", "#E0E0E0"
STYLE = {
    "font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"],
    "font.size": 10, "mathtext.fontset": "cm", "pdf.fonttype": 42,
    "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": SLATE,
    "axes.linewidth": .6, "axes.spines.right": False, "axes.spines.top": False,
    "axes.axisbelow": True, "axes.labelsize": 9.5, "axes.labelpad": 3,
    "xtick.labelsize": 8.8, "ytick.labelsize": 8.8,
    "xtick.color": INK, "ytick.color": INK, "xtick.major.size": 3,
    "ytick.major.size": 3, "xtick.major.width": .6, "ytick.major.width": .6,
    "grid.linewidth": .55, "grid.color": GRID, "grid.linestyle": (0, (3, 3)),
    "lines.linewidth": 1.35, "lines.markersize": 4, "hatch.linewidth": .55,
    "legend.frameon": False, "legend.fontsize": 9, "legend.borderaxespad": 0,
    "legend.borderpad": 0, "legend.handlelength": 1.65, "legend.handletextpad": .45,
    "legend.columnspacing": 1.2,
}


def read(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


def production():
    with (DATA / "shetkg_prod.csv").open(encoding="utf-8", newline="") as src:
        cells = {}
        for row in csv.DictReader(src):
            key = row["problem"], int(row["budget"]), row["method"]
            cells[key] = {k: float(row[k]) for k in (
                "n_runs", "cvr_mean", "u_excl_mean", "u_cov_mean", "redundancy_bonus_mean",
                "redundancy_bonus_max", "b_ge2_positive_rate")}
    return cells


@dataclass
class Intervention:
    label: str
    short: str
    first: float
    second: float
    delta: float
    half_width: float
    bound: float
    removed: dict | None


def interventions(study, menu, ranks, pair):
    """Use paired scramble means throughout. Gains and bounds are in millionths."""
    level = max(study["levels"], key=lambda v: v["samples_per_scramble"])
    choice = next(v for v in menu["levels"]
                  if v["samples_per_scramble"] == level["samples_per_scramble"])
    original = choice["chosen"]
    site, = set(pair) & {int(k) for k in ranks["tracked"]}
    other, = set(pair) - {site}
    challenger = min(ranks["tracked"][str(site)], key=lambda v: v["b"])
    raw = {k: np.asarray(v) * 1e6 for k, v in level["raw"].items()}
    legacy_a, legacy_b = raw[f"leg_{site}"], raw[f"leg_{original['site']}"]
    rows = []

    def add(label, short, a, b, removed):
        diff = a - b
        n = len(diff)
        se = diff.std(ddof=1) / math.sqrt(n)
        # The baseline has a lower bound, the four interventions upper bounds.
        bound = diff.mean() + (-1 if removed is None else 1) * t.ppf(.95, n - 1) * se
        rows.append(Intervention(label, short, a.mean(), b.mean(), diff.mean(),
                                 t.ppf(.975, n - 1) * se, bound, removed))

    add(r"Legacy $L_2$", r"Legacy $L_2$", legacy_a, legacy_b, None)
    # The stored pair quantity is the loss from forbidding joint inclusion.
    key = f"pair_{site}"
    add(rf"Legacy $L_2$ (pair {site} \& {other} forbidden)",
        "Legacy $L_2$, forbid\n" + f"({site}, {other})", legacy_a - raw[key], legacy_b,
        level["forbidding"][key]["share_of_gap"])
    for code, label, short in (
        ("locked", "Locked reports, neutral repricing", "Locked reports,\nneutral repricing"),
        ("neu", r"Reoptimized neutral $L_2$", "Reoptimized\nneutral $L_2$"),
        ("w", r"Reoptimized sharp $W$", "Reoptimized\nsharp $W$"),
    ):
        add(label, short, raw[f"{code}_{site}"], raw[f"{code}_{original['site']}"],
            level["comparisons"][code]["fraction_removed"])
    return rows, challenger, choice, level["samples_per_scramble"]


# Page coordinates are inches. An inset frame preserves the requested physical
# size with tight cropping and a 0.04-inch margin.
def page(w, h, left, right, split=None):
    fig = Figure(figsize=(w, h), facecolor="white")
    fig.add_artist(Rectangle((.04/w, .04/h), 1-.08/w, 1-.08/h,
                             transform=fig.transFigure, fill=False, edgecolor="none"))
    split = split or w/2
    for x, letter, heading in ((.085, "a", left), (split+.085, "b", right)):
        note(fig, x, h-.16, f"({letter})", size=10.5, weight="bold", ha="left")
        note(fig, x+.235, h-.16, heading, size=10.5, weight="bold", ha="left")
    return fig


def axes(fig, x, y, width, height):
    w, h = fig.get_size_inches()
    return fig.add_axes([x/w, y/h, width/w, height/h])


def note(fig, x, y, text, size=9, ha="center", **kwargs):
    w, h = fig.get_size_inches()
    return fig.text(x/w, y/h, text, va="center", ha=ha, fontsize=size, **kwargs)


def keyline(fig, x, y, label, color, style, marker=None, fill=None, size=9):
    w, h = fig.get_size_inches()
    fig.add_artist(Line2D([x/w, (x+.12)/w, (x+.24)/w], [y/h]*3,
                          transform=fig.transFigure, color=color, ls=style, marker=marker,
                          markevery=[1], mfc=fill or color, ms=4))
    note(fig, x+.295, y, label, size=size, ha="left")


def save(fig, name):
    fig.savefig(FIGURES / (name + ".pdf"), format="pdf", bbox_inches="tight",
                pad_inches=.04, metadata={"CreationDate": None})


def geometry():
    fig = page(7, 3.2, "Pathwise partition of covered area", "Lifted volume and the antichain constraint")
    ax = axes(fig, .68, .72, 2.10, 2.10)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    x1, y1 = .22, .52
    x2, y2 = .48, .24
    x3, y3 = .68, .64
    ax.set_xticks([0, x1, x2, x3, 1], ["0", f"{x1:g}", f"{x2:g}", f"{x3:g}", "1"])
    ax.set_yticks([0, y2, y1, y3, 1], ["0", f"{y2:g}", f"{y1:g}", f"{y3:g}", "1"])
    ax.grid()
    for x, y, width, height in ((x1, y1, x2-x1, 1-y1), (x2, y2, 1-x2, y1-y2)):
        ax.add_patch(Rectangle((x, y), width, height, fc="#FBE5B6", ec=GOLD, lw=.75))
        ax.text(x+width/2, y+height/2, r"$B_1$", ha="center", va="center", fontsize=12)
    shared = [(x2, y1), (1, y1), (1, y3), (x3, y3), (x3, 1), (x2, 1)]
    ax.add_patch(Polygon(shared, fc="#FBEAE8", ec=RED, hatch="////", lw=.85))
    ax.text((x2+x3)/2, .804, r"$B_{\geq 2}$", ha="center", va="center", color=RED,
            fontsize=11, bbox=dict(fc="white", alpha=.92, ec="none", pad=.75))
    ax.add_patch(Rectangle((x3, y3), 1-x3, 1-y3, fc=TEAL, ec=NAVY, lw=.8))
    ax.text((x3+1)/2, (y3+1)/2, r"$H_+$", color="white", fontsize=13, ha="center")
    for i, (x, y) in enumerate(((x1, y1), (x2, y2), (x3, y3)), 1):
        passed = i == 3
        ax.plot(x, y, "o" if passed else "X", color=NAVY if passed else RED, ms=5)
        ax.annotate(rf"$R_{i}$", (x, y), xytext=(5, 4 if passed else -12),
                    textcoords="offset points", color="white" if passed else INK)
    ax.plot(1, 1, "s", ms=3.5, color=INK, clip_on=False)
    ax.annotate(r"$r^{\rm ref}$", (1, 1), (5, -3), textcoords="offset points")
    ax.annotate("$x$", (1, 0), (7, -3), textcoords="offset points")
    ax.set_ylabel("$y$", rotation=0, labelpad=6)
    for y, color, marker, label in ((.175, RED, "X", "Infeasible"), (.073, NAVY, "o", "Feasible")):
        ax.plot(.073, y, marker, color=color, ms=4)
        ax.text(.135, y, label, fontsize=8.8, va="center")
    note(fig, 1.72, .335, r"Charged $-\lambda B_{\geq 2}$ under $U_{\rm cov}$", color=RED)
    note(fig, 1.72, .135, r"Reimbursed $+\lambda B_{\geq 2}$ under $U_{\rm excl}$", color=RED)

    # Project both boxes with the same linear map, retaining the thin overhang.
    beta = .25
    a, b, p1, p2 = .1, .2, .76, 1.
    q1, q2 = (p1-1+beta)/beta, (p2-1+beta)/beta
    v1, v2 = (1-a)**2*q1, (1-b)**2*q2
    union = v1 + v2 - (1-b)**2*min(q1, q2)
    ax = axes(fig, 3.54, .81, 1.71, 1.76)
    ax.set(xlim=(-1.01, 1.01), ylim=(-.14, 1.94), aspect="equal")
    ax.set_axis_off()

    def proj(x, y, z):
        return x-y, .43*(x+y)+z

    def box(lo, q, edge, colors):
        base = [(lo, lo), (1, lo), (1, 1), (lo, 1)]
        low = [proj(x, y, 1-q) for x, y in base]
        high = [proj(x, y, 1) for x, y in base]
        for i, face in zip((3, 0), colors):
            j = (i+1) % 4
            ax.add_patch(Polygon([low[i], low[j], high[j], high[i]], fc=face, ec=edge, lw=.8))
        ax.add_patch(Polygon(high, fc=colors[2], ec=edge, lw=.8))
        ax.plot(*zip(low[1], low[2], low[3]), color=edge, lw=.65, ls=(0, (3, 2)))

    box(b, q2, NAVY, ("#9DCDCF", "#58A3AF", "#CEEBE9"))
    box(a, q1, GOLD, ("#F8C776", "#E4A64A", "#FAE0AF"))
    ax.add_patch(Polygon([proj(x, y, 1) for x, y in ((b, b), (1, b), (1, 1), (b, 1))],
                         fc="#D5E9E5", ec=NAVY, lw=.75, ls="--"))
    for end, label, offset in (((.76, 0, 0), "$x$", (3, -2)), ((0, .76, 0), "$y$", (-9, -2)),
                               ((0, 0, .84), "$z$", (-11, 0))):
        ax.annotate("", proj(*end), (0, 0), arrowprops=dict(arrowstyle="->", lw=.75, color=INK))
        nudges = {"$y$": (-12, -6), "$z$": (-6, 8)}
        ax.annotate(label, proj(*end), nudges.get(label, offset), textcoords="offset points", fontsize=9)
    note(fig, 5.21, 2.685, r"$W(S)=\mathrm{HV}_3\!\left(\{(x_i,y_i,1-q_i):i\in S\}\right)$", 10)
    for i, xy, p, q, volume, y, color in ((1, a, p1, q1, v1, 2.34, GOLD),
                                          (2, b, p2, q2, v2, 1.55, TEAL)):
        note(fig, 5.30, y, f"Site {i}   $({xy:.1f},{xy:.1f})$", 9.5, ha="left", weight="bold", color=color)
        note(fig, 5.30, y-.205, rf"$p_{i}={p:.2f},\ q_{i}={q:.2f}$", 9.5, ha="left")
        note(fig, 5.30, y-.415, rf"$W(\{{{i}\}})={volume:.4f}$", 9.5, ha="left")
    note(fig, 5.23, .755, "Site 1 dominates site 2 in both objectives.", color=SLATE)
    for y, label, volume, color in ((.455, r"Unrestricted union $\{1,2\}$", union, INK),
                                    (.185, r"Best strict antichain $\{2\}$", v2, TEAL)):
        note(fig, 3.79, y, label, 9.5, ha="left", color=color)
        note(fig, 6.64, y, f"{volume:.4f}", 10, ha="right", weight="bold", color=color)
    save(fig, "fig1_geometry_partition")


def discontinuity(theory):
    fig = page(7, 3.1, "Value at the eligibility threshold", "Ranking regret under coupled learning")
    th = theory["theorem1"]
    left, anchor, right = th["threshold_curve"]
    c, base, jump = anchor["p"], anchor["coverage"], th["jump"]
    slope = (right["coverage"]-base)/(right["p"]-c)
    # In this two-site fixture I = beta, so J = (1-beta)(1-p2).
    p2 = 1-jump/c
    low, high = .70, .85  # probability window
    ax = axes(fig, .55, .54, 2.76, 1.94)
    ax.set(xlim=(low, high), ylim=(base-.033, anchor["legacy"]+slope*(high-c)+.013),
           xlabel=rf"Feasibility probability $p_1$  ($p_2={p2:.2f}$)", ylabel="Optimal value")
    ax.set_xticks(np.linspace(low, high, 4))
    ax.grid()
    ax.axvline(c, ymax=.54, color=SLATE, lw=.7, ls=":")
    ax.plot((low, c), (left["coverage"], base), color=TEAL, lw=2.15)
    ax.plot((low, c), (left["legacy"], left["legacy"]), color=RED, ls="--", lw=1.4)
    for k, color, style in (("legacy", RED, "--"), ("coverage", TEAL, "-")):
        ax.plot((c, high), (anchor[k], anchor[k]+slope*(high-c)), ls=style, color=color, lw=1.65)
    ax.plot(c, left["legacy"], "o", ms=7, mec=RED, mew=1.2, mfc="white")
    ax.plot(c, base, "o", ms=2.8, color=TEAL)
    ax.plot(c, anchor["legacy"], "o", ms=5, color=RED)
    ax.annotate("", (c, anchor["legacy"]-.004), (c, base+.005),
                arrowprops=dict(arrowstyle="<->", color=RED, lw=1))
    ax.annotate(rf"$J={jump:+.3f}$", (c, base+jump/2), (-5, 0), textcoords="offset points",
                ha="right", va="center", color=RED, fontsize=9)
    callout = dict(fc="white", ec="none", pad=1.0)
    ax.text(.035, .92, "Weak-signal limit", transform=ax.transAxes, fontsize=9, color=SLATE,
            ha="left", bbox=callout)
    ax.text(.035, .81, rf"$-J/2={th['weak_signal_limit']:.4f}$", transform=ax.transAxes,
            ha="left", bbox=callout)
    ax.text(.96, .19, f"Slope {slope:.1f}", ha="right", transform=ax.transAxes, color=TEAL)
    keyline(fig, .63, 2.68, r"Legacy $L_2^*$", RED, "--", "o")
    keyline(fig, 2.02, 2.68, r"Sharp $W^*$", TEAL, "-", "o")

    ax = axes(fig, 4.065, .54, 2.72, 1.94)
    fixed = theory["theorem2"]["fixed_correlation"]
    fading = theory["theorem2"]["vanishing_correlation"]
    ax.set_xscale("log")
    ax.set(xlim=(fading[0]["r"]*1.36, fixed[-1]["r"]*.73), ylim=(-11, 108),
           ylabel="Relative regret (%)", xlabel=r"Decreasing $r$  $\longrightarrow$")
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_yticks(np.linspace(0, 100, 6))
    ax.grid()
    ax.axhline(100, color=SLATE, lw=.85, ls=(0, (5, 3)))
    for rows, color, marker, style, size in ((fading, GOLD, "^", "--", 6.2), (fixed, NAVY, "o", "-", 4)):
        ax.plot([r["r"] for r in rows], [100*r["relative_loss"] for r in rows], style,
                color=color, marker=marker, ms=size, mfc="white" if rows is fading else color)
    for row, xy, align, color in ((fixed[0], (4, -2), "left", NAVY), (fixed[-1], (-1, -16), "right", NAVY),
                                  (fading[-1], (3, -15), "left", GOLD)):
        val = 100*row["relative_loss"]
        ax.annotate(f"{val:.2f}%", (row["r"], val), xy, textcoords="offset points",
                    ha=align, color=color, fontsize=8.8)
    common = next(r for r in fixed if r["r"] == fading[1]["r"])
    power = round(math.log10(common["r"]))
    ax.annotate(rf"At $r=10^{{{power}}}$", (common["r"], common["relative_loss"]*100),
                (.48, .51), textcoords="axes fraction", ha="left", fontsize=9,
                arrowprops=dict(arrowstyle="-", color=SLATE, lw=.6, shrinkB=5))
    ax.text(.48, .40, f"Fixed     {common['relative_loss']:.2%}", color=NAVY,
            transform=ax.transAxes, fontsize=8.8)
    ax.text(.48, .29, f"Vanishing     {fading[1]['relative_loss']:.2%}", color=GOLD,
            transform=ax.transAxes, fontsize=8.8)
    ax.text(.96, .07, r"Paid loading $r^2$ for $r_{ij}=r$", transform=ax.transAxes,
            ha="right", fontsize=9)
    keyline(fig, 4.06, 2.68, rf"Fixed $r_{{ij}}={fixed[0]['correlation']:g}$", NAVY, "-", "o")
    keyline(fig, 5.36, 2.68, r"Vanishing $r_{ij}=r$", GOLD, "--", "^", "white")
    save(fig, "fig2_discontinuity_and_impossibility")


def action_name(row):
    return f"({row['site']},{row['b']})"


def microgrid(study, menu, ranks, rows, challenger, choice, draws):
    original = choice["chosen"]
    fig = page(7.2, 3.2, "Paired gains on " + study["problem"],
               rf"Sharp $W$ ranking of {menu['actions']:,} actions")
    contrast = rf"$\Delta=g{action_name(challenger)}-g{action_name(original)}$"
    note(fig, 1.79, 2.775, contrast + r"  ($10^{-6}$),  95% CI", 9.5)
    ax = axes(fig, 1.185, .645, 1.13, 1.97)
    ax.set_ylim(len(rows)-.5, -.5)
    ax.set_xlim(-125, 420)
    ax.set_xticks([-100, 0, 200, 400])
    ax.set_yticks(range(len(rows)), [r.short for r in rows])
    ax.tick_params(axis="y", length=0, pad=5)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x")
    ax.axvline(0, lw=.8, color=INK)
    for i, r in enumerate(rows):
        color = RED if r.delta > 0 else NAVY if i == 1 else TEAL
        ax.barh(i, r.delta, height=.28, color=color, alpha=.85)
        ax.errorbar(r.delta, i, xerr=r.half_width, fmt="none", color=INK, capsize=3.5,
                    elinewidth=.85, capthick=.65)
        # Numerical intervals retain resolution even for the tightest contrasts.
        y = .645 + 1.97*(1-(i+.5)/len(rows))
        note(fig, 2.98, y+.068, f"{r.delta:+.2f}".replace("-", "−"), 9.5, weight="bold", color=color)
        interval = f"[{r.delta-r.half_width:.2f}, {r.delta+r.half_width:.2f}]"
        note(fig, 2.98, y-.074, interval.replace("-", "−"), 8.6)
    note(fig, 1.78, .306, f"{draws:,} draws per scramble, {study['scrambles']} scrambles", color=SLATE)
    note(fig, 1.82, .115, rf"Pair UCB $={rows[1].bound:.2f}<0$     Sharp $W$ removes "
         f"{rows[-1].removed['estimate']:.1%} of the gap", 8.6, color=NAVY)

    ax = axes(fig, 4.16, .54, 2.87, 2.22)
    top = ranks["top20"]
    tracked = ranks["tracked"][str(challenger["site"])]
    runner = next(r for r in tracked if r["b"] == original["b"])
    ax.set_xscale("log")
    ax.set(xlim=(.85, 135),
           ylim=(challenger["coupled_gain"]*1e6-14, top[0]["coupled_gain"]*1e6+21),
           ylabel=r"Coupled gain ($10^{-6}$)",
           xlabel=f"Rank (log scale)    Top {len(top)} and two tracked actions")
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticks([1, 2, 5, 10, 20, 50, 100], ["1", "2", "5", "10", "20", "50", "100"])
    ax.grid()
    ax.plot([r["rank"] for r in top], [1e6*r["coupled_gain"] for r in top],
            "o-", ms=2.7, mew=.3, mec="white", color=SLATE, lw=.85)
    # The archive contains the top twenty and selected tracked actions only.
    # Keep the remaining ranks unconnected. The legacy comparison is pairwise.
    by_id = {r["action"]: r for r in top}
    for r, tag, xy, color, marker in (
        (by_id[original["action"]], "Original choice", (.52, .91), TEAL, "D"),
        (by_id[choice["single_site"]["action"]], "Single-site choice", (.27, .48), NAVY, "s"),
        (runner, "", (.77, .71), GOLD, "^"),
        (challenger, "Legacy pair winner", (.42, .16), RED, "o"),
    ):
        pt = r["rank"], 1e6*r["coupled_gain"]
        ax.plot(*pt, marker, ms=6, color=color, mec="white", mew=.6)
        label = f"#{r['rank']}   Site {r['site']}, $b={r['b']}$"
        if tag:
            label += f"\n{tag} (act {r['action']})"
        ax.annotate(label, pt, xy, textcoords="axes fraction", va="center", ha="center",
                    fontsize=8.9, linespacing=1.18, color=color,
                    bbox=dict(fc="white", ec="none", pad=.65),
                    arrowprops=dict(arrowstyle="-", lw=.75, color=color, shrinkB=4))
    save(fig, "fig3_mg_causal_intervention")


def prevalence(cells):
    hits = trials = 0
    for row in cells:
        trials += int(row["n_runs"])
        hits += round(row["n_runs"]*row["b_ge2_positive_rate"])
    return hits, trials


def utilities(cells):
    budgets = sorted({n for _, n, _ in cells})
    planned = {k: row for k, row in cells.items() if k[2] in METHODS}
    n_runs, = {int(r["n_runs"]) for r in planned.values()}
    split = 4.03
    fig = page(7.2, 3.4, rf"Mean utility on {ED} ($n={n_runs}$)",
               "Prevalence of shared failures", split)
    a = axes(fig, 1.245, .63, 2.65, 2.125)
    b = axes(fig, 4.20, .63, 2.86, 2.125)
    for ax in (a, b):
        ax.set_ylim(len(METHODS)-.5, -.5)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=5)
        ax.grid(axis="x")
        for i in range(0, len(METHODS), 2):
            ax.axhspan(i-.50, i+.50, color="#F1F5F7", lw=0, zorder=0)
    a.set_yticks(range(len(METHODS)), METHODS)
    b.set_yticks([])
    a.set_xlim(-.55, .27)
    a.axvline(0, color=INK, lw=.9)
    for i, method in enumerate(METHODS):
        for offset, budget in zip(np.linspace(-.29, .29, len(budgets)), budgets):
            row = planned[ED, budget, method]
            before, after = row["u_excl_mean"], row["u_cov_mean"]
            y = i + offset
            color = RED if after < 0 < before else NAVY
            a.plot((after, before), (y, y), color=color, lw=1.1)
            a.plot(before, y, "o", mec=color, mfc="white", ms=4.25, mew=.85)
            a.plot(after, y, "o", color=color, ms=3.35, mew=.3)
    note(fig, .19, 2.91, "Top to bottom", 8.8, ha="left")
    note(fig, 1.13, 2.91, "$N=" + ",".join(map(str, budgets)) + "$", ha="left")
    keyline(fig, 2.35, 2.91, r"$U_{\rm excl}$", NAVY, "none", "o", "white", 9.5)
    keyline(fig, 3.08, 2.91, r"$U_{\rm cov}$", NAVY, "none", "o", NAVY, 9.5)
    row = planned[ED, budgets[0], "SAASBO-cMOO"]
    note(fig, 2.04, .292, f"SAASBO-cMOO at $N={budgets[0]}$    "
         rf"$ {row['u_excl_mean']:+.3f}\ \rightarrow\ {row['u_cov_mean']:+.3f}$", 9)
    note(fig, 2.04, .112, "BoTorch-qLogNEHVI crosses zero at every budget.", color=RED)

    total, n = prevalence(planned.values())
    pooled = 100*total/n
    b.set_xlim(0, 80)
    b.set_xticks(np.arange(0, 81, 20))
    for problem, offset, fill, edge, hatch, y in (
        (ED, -.18, NAVY, NAVY, None, 3.025),
        (MG, .18, "#C4E1E5", TEAL, "////", 2.85),
    ):
        hits, count = prevalence(r for (p, _, _), r in planned.items() if p == problem)
        bar = Rectangle((4.21/7.2, (y-.04)/3.4), .145/7.2, .08/3.4, transform=fig.transFigure,
                        fc=fill, ec=edge, lw=.5, hatch=hatch)
        fig.add_artist(bar)
        note(fig, 4.42, y, problem, ha="left", size=8.7)
        note(fig, 7.005, y, f"{hits}/{count} = {hits/count:.1%}", size=8.7, ha="right")
        for i, method in enumerate(METHODS):
            k, n_method = prevalence(planned[problem, budget, method] for budget in budgets)
            rate = 100*k/n_method
            b.barh(i+offset, rate, height=.285, facecolor=fill, edgecolor=edge, lw=.55, hatch=hatch)
            b.text(rate+1.3, i+offset, f"{rate:.1f}", va="center", fontsize=8.6,
                   bbox=dict(fc="white", ec="none", pad=.45))
    b.axvline(pooled, ls=(0, (3, 2)), color=RED, lw=1.05)
    note(fig, 5.63, .292, rf"$\Pr(B_{{\geq 2}}>10^{{-12}})$ (%)    $n={n_method}$ per method", 9)
    keyline(fig, 4.71, .112, f"Overall    {total}/{n} = {total/n:.1%}", RED, "--")
    save(fig, "fig4_dual_utility_audit")


def selection_and_scaling(archive, timings):
    fig = page(7.2, 3.1, rf"{MG} selection ($N={archive['budget']}$)",
               "Exact all-deletions solver times")
    cases = [v for v in archive["snapshots"] if v["problem"] == MG]
    start, *shown = sorted(cases, key=lambda v: v["fraction"])
    fractions = [r["fraction"] for r in shown]
    ax = axes(fig, .48, .99, 3.01, 1.51)
    ax.set(ylabel=r"Sharp coverage $W$ ($10^{-3}$)", ylim=(0, 7.6))
    ax.margins(x=.095)
    ax.set_xticks(fractions, [f"{f:.2f}" for f in fractions])
    ax.grid()
    styles = (
        ("mean_pareto", "Mean-Pareto", NAVY, "-.", "s", 4, .12),
        ("l2", r"Legacy $L_2$", RED, "--", "o", 7, 1.45),
        ("w", r"Sharp $W$", TEAL, "-", "D", 3.3, 2.60),
    )
    for k, name, color, line, marker, size, x in styles:
        face = "white" if k == "l2" else color
        ax.plot(fractions, [1e3*v["selectors"][k]["w"] for v in shown], ls=line,
                color=color, marker=marker, ms=size, mfc=face, mew=1,
                lw=1.9 if k == "l2" else 1.05)
        keyline(fig, x, 2.69, name, color, line, marker, face)
    ax.plot(fractions[0], 1e3*shown[0]["selectors"]["mean_pareto"]["w"],
            "s", mec=NAVY, mfc="none", ms=9.5, mew=.9)
    for v in shown:
        sizes = " / ".join(str(v["selectors"][k]["size"]) for k, *_ in styles)
        ax.text(v["fraction"], -.232, sizes, transform=ax.get_xaxis_transform(),
                ha="center", va="center", fontsize=8.6, color=SLATE)
    note(fig, 1.89, .465, r"Budget fraction and portfolio sizes $|S|$ in legend order", 8.8)
    # A nondominated legacy portfolio is a feasible witness for W_ND.
    focus = next(r for r in shown if r["fraction"] == .75)
    sel = focus["selectors"]
    assert sel["l2"]["dominated_eligible"] == 0
    gap = sel["w"]["w"] - sel["l2"]["w"]
    exponent = math.floor(math.log10(gap))
    upper = math.ceil(gap*10**(2-exponent))/100
    ratio = sel["w"]["w"]/sel["mean_pareto"]["w"]
    note(fig, 1.79, .29, rf"$f={focus['fraction']:.2f}$    $ {ratio:.2f}\times$ Mean-Pareto"
         rf"     $W^*-W_{{\rm ND}}\leq {upper:.2f}\times 10^{{{exponent}}}$", 8.8)
    first = shown[0]
    order = sorted(styles, key=lambda s: first["selectors"][s[0]]["w"])
    labels = {"mean_pareto": "Mean-Pareto", "l2": "$L_2$", "w": "$W$"}
    values = [f"{labels[k]} {1e3*first['selectors'][k]['w']:.3f}" for k, *_ in order]
    ax.text(.5, .918, f"$f={first['fraction']:.2f}$    " + " $<$ ".join(values),
            ha="center", transform=ax.transAxes, fontsize=8.6)
    note(fig, 1.8, .12, f"At $f={start['fraction']:.2f}$ all selectors attain "
         f"$W={start['selectors']['w']['w']:.4f}$", 8.8, color=SLATE)

    ax = axes(fig, 4.13, .99, 2.895, 1.65)
    ax.set(xscale="log", yscale="log", ylabel="Wall time (ms)")
    ax.grid()
    scaling = timings["scaling"]
    sizes = sorted({r["m"] for r in scaling})
    last_w = max(r["m"] for r in scaling if r["w_ms"] is not None)
    note(fig, 5.57, 2.762, rf"Sharp $W$ timed through $m={last_w}$", 8.6, color=SLATE)
    methods = (("l2_cubic_ms", r"Cubic $L_2$", NAVY, "s"),
               ("l2_fast_ms", r"Optimized $L_2$ (pruning + CHT)", TEAL, "o"),
               ("w_ms", r"Sharp $W$   Inside–outside $O(m^3)$", RED, "^"))
    for k, _, color, marker in methods:
        for geometry, line, face in (("chain", "-", color), ("cloud", "--", "white")):
            rows = [r for r in scaling if r["geometry"] == geometry and r[k] is not None]
            ax.plot([r["m"] for r in rows], [r[k] for r in rows], marker=marker, ls=line,
                    ms=4, color=color, mfc=face, mew=.9, lw=1.05)
    ax.set_xticks(sizes, [str(m) for m in sizes])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_ylim(.42, 1150)
    ax.margins(x=.065)
    # Normalizations position the two order guides above the observed curves.
    for lo, hi, height, cubic, label, pos in (
        (sizes[0], sizes[2], 610, True, r"$m^3$", (.19, .79)),
        (sizes[2], sizes[-2], 820, False, r"$m^2\log m$", (.56, .91)),
    ):
        m = np.geomspace(lo, hi)
        guide = (m/hi)**3 if cubic else (m/hi)**2*np.log(m)/np.log(hi)
        ax.plot(m, height*guide, ls=":", color=SLATE, linewidth=1.05)
        ax.text(*pos, label, transform=ax.transAxes, color=SLATE, fontsize=9)
    note(fig, 5.57, .651, rf"Eligible sites $m$    (one thread, repetitions $={timings['repeats']}$)", 8.9)
    for y, (_, label, color, marker) in zip((.47, .3, .13), methods):
        keyline(fig, 3.74, y, label, color, "-", marker, size=8.65)
    keyline(fig, 5.73, .46, "Dense antichain", SLATE, "-", "o", size=8.65)
    keyline(fig, 5.73, .282, "Random cloud", SLATE, "--", "o", "white", size=8.65)
    save(fig, "fig5_selector_and_scaling")


def line(*values):
    return " & ".join(map(str, values)) + r" \\"


def panel(columns, name):
    return line(rf"\multicolumn{{{columns}}}{{@{{}}l}}{{\textbf{{{name}}}}}")


def table(name, align, body, gap=".85em", group_breaks=(), group_gap=None):
    spec = ""
    for index, column in enumerate(align):
        if index:
            space = group_gap if index in group_breaks else gap
            spec += r"@{\hspace{" + (space or gap) + "}}"
        spec += column
    lines = [r"\begin{tabular}{@{}" + spec + r"@{}}", r"\toprule", *body,
             r"\bottomrule", r"\end{tabular}"]
    (TABLES / (name + ".tex")).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def mathnum(x, places=2, signed=False):
    return "$" + format(x, ("+" if signed else "") + f".{places}f") + "$"


def intervention_table(rows, a, b):
    body = [
        line("", r"\multicolumn{4}{c}{Gains and paired contrast ($\times 10^{-6}$)}", ""),
        r"\cmidrule(lr){2-5}",
        line("Intervention", f"$g{action_name(a)}$", f"$g{action_name(b)}$", r"$\Delta$",
             r"\shortstack{95\% one-sided\\bound}",
             r"\shortstack{Removed (\%)\\{}[Fieller LCB]}"),
        r"\midrule",
    ]
    for r in rows:
        tail = "LCB" if r.removed is None else "UCB"
        removed = "---"
        if r.removed is not None:
            removed = (f"{100*r.removed['estimate']:.2f} "
                       rf"[{100*r.removed['fieller_lcb95']:.2f}]")
        body.append(line(r.label, mathnum(r.first), mathnum(r.second), mathnum(r.delta, signed=True),
                         tail + "~" + mathnum(r.bound, signed=True), removed))
    table("tab3_mg_intervention", "lrrrrr", body, ".90em")


def production_table(cells, full):
    body = [line("Method", "$N$", "CVR", r"$U_{\mathrm{excl}}$", r"$U_{\mathrm{cov}}$",
                 r"$\lambda B_{\geq 2}$ (max)", r"Rate ($B_{\geq 2}>10^{-12}$)")]
    budgets = sorted({n for _, n, _ in cells})
    for letter, problem in zip("AB", (ED, MG)):
        body.extend([r"\midrule", panel(7, f"Panel {letter}. {problem}")])
        for budget in budgets:
            if not full and problem == MG and budget != max(budgets):
                continue
            if budget != budgets[0] and (full or problem == ED):
                body.append(r"\addlinespace[.25em]")
            methods = list(METHODS)
            if full:
                methods.extend(sorted(m for p, n, m in cells
                                      if (p, n) == (problem, budget) and m not in METHODS))
            for method in methods:
                r = cells[problem, budget, method]
                digits = 6 if problem == MG else 5
                bonus = mathnum(r["redundancy_bonus_mean"], digits)
                maximum = mathnum(r["redundancy_bonus_max"], digits)
                body.append(line(method, budget, mathnum(r["cvr_mean"], 4),
                                 mathnum(r["u_excl_mean"], digits), mathnum(r["u_cov_mean"], digits),
                                 f"{bonus} ({maximum})", rf"{100*r['b_ge2_positive_rate']:.1f}\%"))
    table("ec_tab_prod_full" if full else "tab4_dual_utility_prod", "lrrrrrr", body)


def selector_table(archive, full):
    fields = {"size": "$|S|$", "w": "$W$", "dominated_eligible": r"$\mathrm{dom}_e$",
              "dominated_safer": r"$\mathrm{dom}_s$", "wall_ms": "ms"}
    groups = {"mean_pareto": "Mean-Pareto", "l2": r"Legacy $L_2$", "w": "Sharp $W$"}
    columns = []
    spans, rules = [], []
    for k, name in groups.items():
        cols = list(fields) if full else ["size", "w"]
        if not full and k != "mean_pareto":
            cols.append("dominated_safer")
        if not full and k == "w":
            cols.append("wall_ms")
        begin = 3 + len(columns)
        columns.extend((k, field) for field in cols)
        spans.append(rf"\multicolumn{{{len(cols)}}}{{c}}{{{name}}}")
        rules.append(rf"\cmidrule(lr){{{begin}-{begin+len(cols)-1}}}")
    body = [line("", "", *spans), "".join(rules),
            line("$f$", "$m$", *(fields[f] for _, f in columns))]
    snapshots = archive["snapshots"]
    for problem in dict.fromkeys(row["problem"] for row in snapshots):
        body.extend([r"\midrule", panel(2+len(columns), problem)])
        for row in snapshots:
            keep = full or row["fraction"] in (.25, .75, .95) or (problem == ED and row["fraction"] == 0.0)
            if row["problem"] != problem or not keep:
                continue
            values = []
            for k, field in columns:
                x = row["selectors"][k][field]
                if field == "w":
                    values.append(f"{x:.9f}")
                elif field == "wall_ms":
                    values.append(f"{x:.2f}")
                else:
                    values.append(x)
            body.append(line(f"{row['fraction']:.2f}", row["n_eligible"], *values))
    group_breaks = (2, 7, 12) if full else (2, 4, 7)
    table("ec_tab_selectors_full" if full else "tab5_terminal_selectors",
          "r"*(2+len(columns)), body, ".45em" if full else ".70em", group_breaks,
          "1.15em" if full else "1.35em")


def prequential_table():
    sources = (("Microgrid-BESS-24", "A0_4_p0zero_profile_MG_B800.jsonl"),
               ("Het-RZDT2", "A0_4_p0zero_profile_RZ_B800.jsonl"),
               ("ED-Staff-24", "A0_4_p0zero_profile_ED_B800.jsonl"))
    body = [line(r"Trajectory ($N = 800$, Seed~$100$)", r"$L_G$", r"$L_T$",
                 r"$L_T - L_G$", r"$L_{\mathrm{mix}}$", "Tail Fits", "Nonconv."), r"\midrule"]
    total_fits = total_nonconverged = 0
    for label, filename in sources:
        records = [json.loads(row) for row in (DIAG / filename).read_text(encoding="utf-8").splitlines()
                   if row.strip()]
        item = records[-1]["A11"]
        lg, lt = item["expert_logloss_G"], item["expert_logloss_T"]
        fits, nonconverged = item["n_tail_fits"], item["fit_nonconverged_count"]
        total_fits += fits
        total_nonconverged += nonconverged
        body.append(line(label, mathnum(lg, 4), mathnum(lt, 4), mathnum(lt-lg, 4),
                         mathnum(item["expert_logloss_agg"], 4), fits, nonconverged))
    body.extend([r"\midrule", line("Total", "", "", "", "", total_fits, total_nonconverged)])
    table("ec_tab_prequential", "lrrrrrr", body)


def contrasts_table(rows):
    body = [line("$N$", "Comparator", r"$U_{\mathrm{excl}}$ diff. (Holm $p$)",
                 r"$U_{\mathrm{cov}}$ diff. (Holm $p$)", "Mean flip")]

    def contrast(r, utility):
        diff = mathnum(r[utility+"_diff"], 6, signed=True)
        p = r[utility+"_holm"]
        # Small adjusted probabilities must not round to zero.
        if p < .0001:
            mantissa, exponent = f"{p:.2e}".split("e")
            prob = mantissa + rf"\times 10^{{{int(exponent)}}}"
        else:
            prob = f"{p:.5f}"
        return diff + " ($" + prob + "$)"

    for problem in (ED, MG):
        body.extend([r"\midrule", panel(5, problem)])
        last = None
        for r in sorted((r for r in rows if r["problem"] == problem),
                        key=lambda r: (r["budget"], METHODS.index(r["comparator"]))):
            if last is not None and r["budget"] != last:
                body.append(r"\addlinespace[.35em]")
            body.append(line(r["budget"], r["comparator"], contrast(r, "u_excl"),
                             contrast(r, "u_cov"), "Yes" if r["sign_flip"] else "No"))
            last = r["budget"]
    table("ec_tab_contrasts", "rlrrc", body, "1.2em")


def scaling_table(timings):
    body = [line("Geometry", "$m$", r"Cubic $L_2$ (ms)", r"Optimized $L_2$ (ms)",
                 r"Sharp $W$ (ms)", r"Max.\ $L_2$ error"), r"\midrule"]
    for geometry, label in (("chain", "Dense antichain"), ("cloud", "Random cloud")):
        if geometry == "cloud":
            body.append(r"\addlinespace")
        for r in timings["scaling"]:
            if r["geometry"] == geometry:
                sharp = "Unmeasured" if r["w_ms"] is None else f"{r['w_ms']:.4f}"
                body.append(line(label, r["m"], f"{r['l2_cubic_ms']:.4f}", f"{r['l2_fast_ms']:.4f}",
                                 sharp, f"{r['max_l2_deletion_error']:.1f}"))
    table("ec_tab_scaling", "lrrrrr", body, "1.05em")


def main():
    FIGURES.mkdir(exist_ok=True)
    TABLES.mkdir(exist_ok=True)
    theory = read("structural_theorems")
    study = read("attribution_mg")
    menu, = read("full_menu_MG_frac1_sharp_w")["fractions"]
    ranks = read("full_menu_MG_frac1_ranks")["sharp_w"]
    rows, challenger, choice, draws = interventions(study, menu, ranks, theory["theorem1"]["mg"]["sites"])
    cells = production()
    archive = read("terminal_selectors")
    timings = theory["theorem4"]
    with mpl.rc_context(STYLE):
        geometry()
        discontinuity(theory)
        microgrid(study, menu, ranks, rows, challenger, choice, draws)
        utilities(cells)
        selection_and_scaling(archive, timings)
    intervention_table(rows, challenger, choice["chosen"])
    for full in (False, True):
        production_table(cells, full)
        selector_table(archive, full)
    contrasts_table(read("shetkg_prod")["contrasts"])
    scaling_table(timings)
    prequential_table()


if __name__ == "__main__":
    main()
