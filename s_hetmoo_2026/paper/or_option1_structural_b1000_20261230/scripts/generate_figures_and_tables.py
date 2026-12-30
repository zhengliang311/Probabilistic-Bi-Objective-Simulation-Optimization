"""Rebuild the five vector figures and nine booktabs fragments from local evidence.

Requires Python 3.10+, Matplotlib, NumPy and SciPy. Run from any directory.
"""

import csv
import json
import logging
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

DATA = Path(__file__).resolve().parents[3] / "s_hetmoo_cov" / "verification_b1000"
PAPER = Path(__file__).resolve().parents[1]
FIGURES, TABLES = PAPER / "figures", PAPER / "tables"
ED, MG, RZ = "ED-Staff-24", "Microgrid-BESS-24", "Het-RZDT2"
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


def fmt_budget(n):
    return "1{,}000" if n == 1000 else str(n)


def math_budget(n):
    # Group a thousands comma so mathtext does not add punctuation spacing.
    return f"{n:,}".replace(",", "{,}")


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
    rank: int | None = None


@dataclass
class Checkpoint:
    study: dict
    menu: dict
    choice: dict
    sharp: dict
    challenger: dict
    rows: list[Intervention]
    leader_rows: list[Intervention]


def checkpoint(matched):
    study = read("attribution_mg_b1000" if matched else "attribution_mg")
    prefix = "full_menu_MG" + ("_B1000" if matched else "") + "_frac1_"
    menu, = read(prefix + "sharp_w")["fractions"]
    ranks = read(prefix + "ranks")
    sharp = ranks["sharp_w"]
    level = max(study["levels"], key=lambda v: v["samples_per_scramble"])
    choice = next(v for v in menu["levels"]
                  if v["samples_per_scramble"] == level["samples_per_scramble"])
    raw = {k: np.asarray(v) * 1e6 for k, v in level["raw"].items()}
    original = choice["chosen"]
    # The earlier attribution file uses site keys, the matched file uses action IDs.
    if matched:
        challenger = ranks["legacy_l2"]["top20"][0]
        comparisons = level["comparisons_best_l2_vs_chosen"]
        key = "action"
    else:
        pair, = (k for k in level["forbidding"] if k.startswith("pair_"))
        site = pair.split("_")[1]
        challenger, = (r for r in sharp["tracked"][site]
                       if math.isclose(r["coupled_gain"]*1e6, raw[f"w_{site}"].mean()))
        comparisons = level["comparisons"]
        key = "site"

    def contrasts(first, leader=False):
        rows = []

        def add(label, short, a, b, removed=None, rank=None):
            diff = a - b
            df = len(diff) - 1
            se = diff.std(ddof=1) / math.sqrt(len(diff))
            delta = diff.mean()
            bound = delta - math.copysign(t.ppf(.95, df) * se, delta)
            rows.append(Intervention(label, short, a.mean(), b.mean(), delta,
                                     t.ppf(.975, df) * se, bound, removed, rank))

        for code, objective, label, short in (
            ("leg", "legacy_l2", r"Legacy $L_2$", r"Legacy $L_2$"),
            ("locked", None, "Locked neutral repricing", "Locked neutral\nrepricing"),
            ("neu", "neutral_l2", r"Reoptimized neutral $W_2$", "Reoptimized\nneutral $W_2$"),
            ("w", "sharp_w", r"Reoptimized sharp $W$", "Reoptimized\nsharp $W$"),
        ):
            a, b = raw[f"{code}_{first[key]}"], raw[f"{code}_{original[key]}"]
            rank = removed = None
            if leader and objective:
                rank = ranks[objective]["tracked"][str(first["action"])]["rank"]
            if not leader and code != "leg":
                removed = comparisons[code]["fraction_removed"]
            add(label, short, a, b, removed, rank)
            if not matched and code == "leg":
                # The stored pair series is the loss from forbidding joint inclusion.
                add("Pair forbidden", "Pair forbidden", a - raw[pair], b,
                    level["forbidding"][pair]["share_of_gap"])
        return rows

    return Checkpoint(study, menu, choice, sharp, challenger, contrasts(challenger),
                      contrasts(choice["best"], leader=True) if matched else [])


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


def geometry(theory):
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
    beta = 1 - theory["theorem1"]["threshold_curve"][1]["p"]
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
        halo = dict(fc="white", alpha=.85, ec="none", pad=.4) if label == "$z$" else None
        ax.annotate(label, proj(*end), nudges.get(label, offset), textcoords="offset points",
                    fontsize=9, bbox=halo)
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


def microgrid(checkpoints):
    fig = Figure(figsize=(7.2, 6.2), facecolor="white")
    for cp, y, left, right in zip(checkpoints, (3.10, 0), "ac", "bd"):
        n, spent = cp.study["budget"], cp.menu["spent"]
        a, b = cp.challenger, cp.choice["chosen"]
        note(fig, .075, y+2.93, rf"({left})   Paired gains   $N={math_budget(n)}$,  $n_{{\rm eval}}={spent}$",
             10.5, "left", weight="bold")
        note(fig, 3.77, y+2.93, rf"({right})   Sharp $W$ ranks among {cp.menu['actions']:,} actions",
             10.5, "left", weight="bold")
        contrast = rf"$\Delta=g{action_name(a)}-g{action_name(b)}$"
        note(fig, 1.82, y+2.70, contrast + r"   ($10^{-6}$),  95% CI", 9.3)
        ax = axes(fig, 1.11, y+.64, 1.31, 1.90)
        ax.set_ylim(len(cp.rows)-.5, -.5)
        if cp.leader_rows:
            ax.set_xlim(-55, 35)
            ax.set_xticks([-50, -25, 0, 25])
        else:
            ax.set_xlim(-125, 420)
            ax.set_xticks([-100, 0, 200, 400])
        ax.set_yticks(range(len(cp.rows)), [r.short for r in cp.rows])
        ax.tick_params(axis="y", length=0, pad=5, labelsize=8.5)
        ax.tick_params(axis="x", labelsize=8.3)
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x")
        ax.axvline(0, lw=.75, color=INK)
        for i, r in enumerate(cp.rows):
            color = RED if r.delta > 0 else NAVY if r.label == "Pair forbidden" else TEAL
            ax.barh(i, r.delta, height=.30, color=color, alpha=.9)
            ax.errorbar(r.delta, i, xerr=r.half_width, fmt="none", color=INK,
                        capsize=3.4, elinewidth=.9, capthick=.7)
            center = y+.64 + 1.90*(1-(i+.5)/len(cp.rows))
            note(fig, 3.06, center+.068, f"{r.delta:+.2f}".replace("-", "−"),
                 9.4, weight="bold", color=color)
            interval = f"[{r.delta-r.half_width:.2f}, {r.delta+r.half_width:.2f}]"
            note(fig, 3.06, center-.074, interval.replace("-", "−"), 8.4)
        note(fig, 1.82, y+.29, rf"Sharp $W$ removes {cp.rows[-1].removed['estimate']:.2%} of the legacy gap.",
             8.9, color=NAVY)
        if cp.leader_rows:
            old, new = cp.leader_rows[0], cp.leader_rows[-1]
            detail = (rf"$W$ #{new.rank} {action_name(cp.choice['best'])}   "
                      rf"$ {old.first:+.2f}$ under $L_2$  $\rightarrow$  $ {new.first:+.2f}$ under $W$")
        else:
            detail = (rf"Pair UCB $={cp.rows[1].bound:.2f}$   ·   "
                      f"{cp.study['scrambles']} scrambles × {cp.choice['samples_per_scramble']:,} draws")
        note(fig, 1.82, y+.11, detail, 8.55, color=INK)
        rank_curve(axes(fig, 4.22, y+.52, 2.83, 2.17), cp)
    fig.savefig(FIGURES / "fig3_mg_causal_intervention.pdf", metadata={"CreationDate": None})


def rank_curve(ax, cp):
    top, tracked = cp.sharp["top20"], cp.sharp["tracked"]
    ax.set_xscale("log")
    ticks = [1, 2, 5, 10, 20, 50, 100]
    if cp.leader_rows:
        ticks.extend([500, 2000])
        ax.set(xlim=(.8, 3600), ylim=(12, 110))
        leader = cp.leader_rows[0]
        points = (
            (cp.choice["best"], rf"$W$ #{cp.leader_rows[-1].rank} (est.), $L_2$ #{leader.rank:,}",
             (.52, .82), TEAL, "D"),
            (cp.choice["chosen"], "Original choice", (.76, .66), NAVY, "s"),
            (cp.challenger, f"Legacy #{cp.challenger['rank']}", (.31, .39), RED, "o"),
            (cp.choice["single_site"], "Single-site choice", (.52, .14), GOLD, "^"),
        )
        by_id = {r["action"]: r for r in tracked.values()}
    else:
        ax.set(xlim=(.85, 135), ylim=(cp.challenger["coupled_gain"]*1e6-14,
                                      top[0]["coupled_gain"]*1e6+34))
        others = tracked[str(cp.challenger["site"])]
        runner = next(r for r in others if r["b"] == cp.choice["chosen"]["b"])
        points = (
            (cp.choice["chosen"], "Original choice", (.43, .82), TEAL, "D"),
            (cp.choice["single_site"], "Single-site choice", (.275, .48), NAVY, "s"),
            (runner, "", (.77, .71), GOLD, "^"),
            (cp.challenger, "Legacy pair winner", (.42, .16), RED, "o"),
        )
        by_id = {r["action"]: r for group in tracked.values() for r in group}
    ax.set(ylabel=r"Coupled gain ($10^{-6}$)",
           xlabel="Full-menu estimated rank (log scale)")
    ax.text(.98, .96, f"Top {len(top)} and tracked actions", transform=ax.transAxes,
            ha="right", va="top", fontsize=8.0, color=SLATE)
    ax.xaxis.label.set_size(8.8)
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticks(ticks, [f"{tick:,}" for tick in ticks])
    ax.tick_params(labelsize=8.25)
    ax.grid()
    # Only the top twenty are consecutive. Never interpolate the unarchived ranks.
    ax.plot([r["rank"] for r in top], [1e6*r["coupled_gain"] for r in top],
            "o-", ms=2.9, mew=.3, mec="white", color=SLATE, lw=.85)
    for action, tag, xy, color, marker in points:
        r = by_id[action["action"]]
        pt = r["rank"], 1e6*r["coupled_gain"]
        ax.plot(*pt, marker, ms=6, color=color, mec="white", mew=.6)
        label = f"#{r['rank']:,}   Site {r['site']}, $b={r['b']}$"
        if tag:
            label += f"\n{tag} (act {r['action']})"
        ax.annotate(label, pt, xy, textcoords="axes fraction", va="center", ha="center",
                    fontsize=8.5, linespacing=1.15, color=color,
                    bbox=dict(fc="white", ec="none", pad=.6),
                    arrowprops=dict(arrowstyle="-", lw=.75, color=color, shrinkB=4))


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
    height = 3.95
    fig = page(7.2, height, rf"Mean utility on {ED} ($n={n_runs}$ per cell)",
               "Prevalence of shared failures", split)
    a = axes(fig, 1.27, .82, 2.62, 2.47)
    b = axes(fig, 4.20, .82, 2.86, 2.47)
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
        for offset, budget in zip(np.linspace(-.34, .34, len(budgets)), budgets):
            row = planned[ED, budget, method]
            before, after = row["u_excl_mean"], row["u_cov_mean"]
            y = i + offset
            color = RED if after < 0 < before else NAVY
            a.plot((after, before), (y, y), color=color, lw=1.1)
            a.plot(before, y, "o", mec=color, mfc="white", ms=3.95, mew=.85)
            a.plot(after, y, "o", color=color, ms=3.35, mew=.3)
    note(fig, .12, 3.48, "Top to bottom   $N=" + ", ".join(map(math_budget, budgets)) + "$",
         8.5, ha="left")
    keyline(fig, 2.49, 3.48, r"$U_{\rm excl}$", NAVY, "none", "o", "white", 9)
    keyline(fig, 3.21, 3.48, r"$U_{\rm cov}$", NAVY, "none", "o", NAVY, 9)
    first, last = budgets[0], budgets[-1]
    row = planned[ED, first, "SAASBO-cMOO"]
    note(fig, 2.03, .476, f"SAASBO-cMOO at $N={math_budget(first)}$    "
         rf"$ {row['u_excl_mean']:+.4f}\ \rightarrow\ {row['u_cov_mean']:+.4f}$", 8.8)

    def crosses(r):
        return r["u_excl_mean"] > 0 > r["u_cov_mean"]

    method = "BoTorch-qLogNEHVI"
    crossing = ", ".join(math_budget(n) for n in budgets if crosses(planned[ED, n, method]))
    row = planned[ED, last, method]
    loss = 1 - row["u_cov_mean"]/row["u_excl_mean"]
    count_mg = sum(crosses(planned[MG, last, m]) for m in METHODS)
    note(fig, 2.03, .294, f"{method} crosses zero at $N={crossing}$", 8.65, color=RED)
    note(fig, 2.03, .112, f"and loses {loss:.1%} of its legacy score at $N={math_budget(last)}$.", 8.65, color=RED)
    note(fig, 5.62, .112, f"{MG}   {count_mg}/{len(METHODS)} cross zero at $N={math_budget(last)}$.", 8.45, color=RED)

    total, n = prevalence(planned.values())
    pooled = 100*total/n
    b.set_xlim(0, 80)
    b.set_xticks(np.arange(0, 80, 20))
    for problem, offset, fill, edge, hatch, y in (
        (ED, -.18, NAVY, NAVY, None, 3.575),
        (MG, .18, "#C4E1E5", TEAL, "////", 3.39),
    ):
        hits, count = prevalence(r for (p, _, _), r in planned.items() if p == problem)
        bar = Rectangle((4.21/7.2, (y-.04)/height), .145/7.2, .08/height, transform=fig.transFigure,
                        fc=fill, ec=edge, lw=.5, hatch=hatch)
        fig.add_artist(bar)
        note(fig, 4.42, y, problem, ha="left", size=8.7)
        note(fig, 7.005, y, f"{hits}/{count} = {hits/count:.1%}", size=8.7, ha="right")
        for i, method in enumerate(METHODS):
            k, n_method = prevalence(planned[problem, budget, method] for budget in budgets)
            rate = 100*k/n_method
            b.barh(i+offset, rate, height=.285, facecolor=fill, edgecolor=edge, lw=.55, hatch=hatch)
            b.text(78, i+offset, f"{rate:.1f}", ha="right", va="center", fontsize=8.6, color=edge)
    b.axvline(pooled, ls=(0, (3, 2)), color=RED, lw=1.05)
    note(fig, 5.63, .476, rf"$\Pr(B_{{\geq 2}}>10^{{-12}})$ (%)    $n={n_method}$ per method", 9)
    keyline(fig, 4.71, .294, f"Overall    {total}/{n} = {total/n:.1%}", RED, "--")
    save(fig, "fig4_dual_utility_audit")


def selection_and_scaling(archive, timings):
    fig = Figure(figsize=(7.2, 4.15), facecolor="white")
    styles = (
        ("mean_pareto", "Mean-Pareto", NAVY, "-.", "s", 4, .11),
        ("l2", r"Legacy $L_2$", RED, "--", "o", 6.4, 1.45),
        ("w", r"Sharp $W$", TEAL, "-", "D", 3.2, 2.60),
    )
    for k, name, color, line, marker, _, x in styles:
        keyline(fig, x, 3.74, name, color, line, marker, "white" if k == "l2" else color, 8.7)
    ratios = []
    for i, (n, base, title_y) in enumerate(zip(sorted(archive["budgets"]), (2.51, .77), (3.99, 2.01)), 1):
        note(fig, .085, title_y, rf"(a{i})   {MG}  ($N={math_budget(n)}$)", 10.2, "left", weight="bold")
        shown = sorted((r for r in archive["snapshots"] if r["problem"] == MG
                        and r["budget"] == n and r["fraction"] > 0), key=lambda r: r["fraction"])
        fractions = [r["fraction"] for r in shown]
        ax = axes(fig, .50, base, 2.96, 1.04)
        ax.set(ylabel=r"$W$ ($10^{-3}$)", ylim=(0, 6.9))
        ax.set_yticks([0, 2, 4, 6])
        ax.margins(x=.095)
        ax.set_xticks(fractions, [f"{f:.2f}" for f in fractions])
        ax.tick_params(labelsize=8.3, pad=2)
        ax.grid()
        for k, _, color, line, marker, size, _ in styles:
            ax.plot(fractions, [1e3*v["selectors"][k]["w"] for v in shown], ls=line,
                    color=color, marker=marker, ms=size, mfc="white" if k == "l2" else color,
                    mew=.95, lw=1.65 if k == "l2" else 1.05)
        # Outline the Mean-Pareto marker where all three values nearly coincide.
        first = shown[0]["selectors"]
        if n == min(archive["budgets"]):
            ax.plot(fractions[0], 1e3*first["mean_pareto"]["w"],
                    "s", mec=NAVY, mfc="none", ms=9, mew=.85)
        note(fig, .36, base-.138, "$f$", 8.6)
        note(fig, .36, base-.308, "$|S|$", 8.55, color=SLATE)
        for v in shown:
            sizes = " / ".join(str(v["selectors"][k]["size"]) for k, *_ in styles)
            ax.annotate(sizes, (v["fraction"], 0), (0, -22), textcoords="offset points",
                        ha="center", va="center", fontsize=8.4, color=SLATE)
        focus = next(r for r in shown if r["fraction"] == .75)
        sel = focus["selectors"]
        ratios.append(rf"$N={math_budget(n)}$  {sel['w']['w']/sel['mean_pareto']['w']:.2f}×")
    note(fig, 1.82, .275, rf"Sharp $W$ relative to Mean-Pareto at $f={focus['fraction']:.2f}$",
         8.8, color=SLATE)
    note(fig, 1.82, .105, "       ".join(ratios), 9.2, color=TEAL, weight="bold")

    note(fig, 3.735, 3.99, "(b)   Exact all-deletions solver times", 10.2, "left", weight="bold")
    ax = axes(fig, 4.18, .77, 2.84, 2.78)
    ax.set(xscale="log", yscale="log", ylabel="Wall time (ms)")
    ax.grid()
    scaling = timings["scaling"]
    sizes = sorted({r["m"] for r in scaling})
    last_w = max(r["m"] for r in scaling if r["w_ms"] is not None)
    note(fig, 5.57, 3.74, rf"Sharp $W$ timed through $m={last_w}$", 8.6, color=SLATE)
    methods = (("l2_cubic_ms", r"Cubic $L_2$", NAVY, "s"),
               ("l2_fast_ms", r"Optimized $L_2$", TEAL, "o"),
               ("w_ms", r"Sharp $W$", RED, "^"))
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
    note(fig, 5.57, .447, rf"Eligible sites $m$    (one thread, repetitions $={timings['repeats']}$)", 8.9)
    for x, (_, label, color, marker) in zip((3.73, 4.82, 6.17), methods):
        keyline(fig, x, .275, label, color, "-", marker, size=8.5)
    keyline(fig, 4.02, .10, "Dense antichain", SLATE, "-", "o", size=8.5)
    keyline(fig, 5.67, .10, "Random cloud", SLATE, "--", "o", "white", size=8.5)
    fig.savefig(FIGURES / "fig5_selector_and_scaling.pdf", metadata={"CreationDate": None})


def line(*values):
    return " & ".join(map(str, values)) + r" \\"


def panel(columns, name):
    return line(rf"\multicolumn{{{columns}}}{{@{{}}l}}{{\textbf{{{name}}}}}")


def column_spec(align, gap=".85em", group_breaks=(), group_gap=None):
    spec = ""
    for index, column in enumerate(align):
        if index:
            space = group_gap if index in group_breaks else gap
            spec += r"@{\hspace{" + (space or gap) + "}}"
        spec += column
    return "{@{}" + spec + "@{}}"


def table(name, align, body, gap=".85em", group_breaks=(), group_gap=None):
    spec = column_spec(align, gap, group_breaks, group_gap)
    lines = [r"\begin{tabular}" + spec, r"\toprule", *body,
             r"\bottomrule", r"\end{tabular}"]
    (TABLES / (name + ".tex")).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def mathnum(x, places=2, signed=False):
    return "$" + format(x, ("+" if signed else "") + f".{places}f") + "$"


def intervention_table(checkpoints):
    body = [
        line("", r"\multicolumn{4}{c}{Gains and paired contrast ($\times 10^{-6}$)}", ""),
        r"\cmidrule(lr){2-5}",
        line("Intervention", "$g(A)$", "$g(B)$", r"$\Delta$",
             r"\shortstack{95\% one-sided\\bound}",
             r"\shortstack{Removed (\%) [LCB]\\or rank of $A$}"),
    ]
    for letter, cp in zip("ABC", [*checkpoints, checkpoints[-1]]):
        heading = f"Panel {letter}. $N = {fmt_budget(cp.study['budget'])}$"
        if letter == "C":
            heading += r" sharp-$W$ leader contrast"
            a, rows = cp.choice["best"], cp.leader_rows
        else:
            heading += (rf" ($n_{{\mathrm{{eval}}}} = {cp.menu['spent']}$, "
                        f"{cp.menu['actions']:,} actions)")
            a, rows = cp.challenger, cp.rows
        b = cp.choice["chosen"]
        heading += rf": $\Delta = g{action_name(a)} - g{action_name(b)}$"
        body.extend([r"\midrule", panel(6, heading)])
        for r in rows:
            tail = "LCB" if r.delta > 0 else "UCB"
            last = "---"
            if r.removed is not None:
                last = (f"{100*r.removed['estimate']:.2f} "
                        f"[{100*r.removed['fieller_lcb95']:.2f}]")
            elif r.rank is not None:
                last = rf"Rank \#{r.rank:,}"
            body.append(line(r.label, mathnum(r.first), mathnum(r.second),
                             mathnum(r.delta, signed=True), tail + "~" + mathnum(r.bound, signed=True), last))
    table("tab3_mg_intervention", "lrrrrr", body, ".90em")


PRODUCTION_HEADER = line("Method", "$N$", "CVR", r"$U_{\mathrm{excl}}$", r"$U_{\mathrm{cov}}$",
                         r"$\lambda B_{\geq 2}$ (max)", r"Rate ($B_{\geq 2}>10^{-12}$)")


def production_rows(cells, problem, full):
    budgets = sorted({n for p, n, _ in cells if p == problem})
    if not full and problem == MG:
        budgets = budgets[-2:]
    digits = 6 if problem == MG else 5
    for budget in budgets:
        if full and budget == 800:
            # Keep the continuation rule next to the last 500-budget row.
            yield r"\noalign{\vskip 0pt plus \textheight}"
            yield r"\pagebreak[3]"
        elif budget != budgets[0]:
            yield r"\addlinespace[.25em]"
        methods = list(METHODS)
        if full:
            methods.extend(sorted(m for p, n, m in cells
                                  if (p, n) == (problem, budget) and m not in METHODS))
        for method in methods:
            r = cells[problem, budget, method]
            bonus = mathnum(r["redundancy_bonus_mean"], digits)
            maximum = mathnum(r["redundancy_bonus_max"], digits)
            yield line(method, fmt_budget(budget), mathnum(r["cvr_mean"], 4),
                       mathnum(r["u_excl_mean"], digits), mathnum(r["u_cov_mean"], digits),
                       f"{bonus} ({maximum})", rf"{100*r['b_ge2_positive_rate']:.1f}\%")


def longtable_production(cells, problem, caption_text, label_text):
    header = [r"\toprule", PRODUCTION_HEADER, r"\midrule"]
    lines = [
        r"\clearpage", r"\begingroup", r"\footnotesize", r"\setlength{\LTcapwidth}{\linewidth}",
        r"\renewcommand{\arraystretch}{1.25}",
        r"\begin{longtable}" + column_spec("lrrrrrr"),
        line(rf"\caption{{{caption_text}}}\label{{{label_text}}}"),
        *header, r"\endfirsthead",
        line(r"\multicolumn{7}{@{}l}{\small\itshape Continued from previous page}"),
        *header, r"\endhead",
        r"\midrule", line(r"\multicolumn{7}{r@{}}{\small\itshape Continued on next page}"),
        r"\endfoot", r"\bottomrule", r"\endlastfoot",
        *production_rows(cells, problem, full=True),
        r"\end{longtable}", r"\endgroup",
    ]
    name = "ec_tab_prod_ed.tex" if problem == ED else "ec_tab_prod_mg.tex"
    (TABLES / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def production_tables(cells):
    body = [PRODUCTION_HEADER]
    for letter, problem in zip("AB", (ED, MG)):
        body.extend([r"\midrule", panel(7, f"Panel {letter}. {problem}")])
        body.extend(production_rows(cells, problem, full=False))
    table("tab4_dual_utility_prod", "lrrrrrr", body)

    for problem, label in ((ED, "tab:prod_ed"), (MG, "tab:prod_mg")):
        caption = (f"Complete $47$-cell {problem} operational production dual-utility audit "
                   r"($n = 20$ paired seeds, $N \in \{300, 500, 800, 1{,}000\}$, $\beta = 0.25$) "
                   "across all six planned methods and internal ablations.")
        if problem == MG:
            caption += (r" At $N \in \{300, 500\}$, \textnormal{SHetKG} and \textnormal{SHetKG-NoBasis} "
                        "coincide because spectral basis activation occurs only beyond $N = 500$ on this simulator.")
        longtable_production(cells, problem, caption, label)


def selector_table(archive, full):
    fields = {"size": "$|S|$", "w": "$W$", "dominated_eligible": r"$\mathrm{dom}_e$",
              "dominated_safer": r"$\mathrm{dom}_s$", "wall_ms": "ms"}
    groups = {"mean_pareto": "Mean-Pareto", "l2": r"Legacy $L_2$", "w": "Sharp $W$"}
    columns = []
    spans, rules = [], []
    for k, name in groups.items():
        cols = ["size", "w"]
        if k != "mean_pareto":
            if full:
                cols.append("dominated_eligible")
            cols.append("dominated_safer")
        if full or k == "w":
            cols.append("wall_ms")
        begin = 4 + len(columns)
        columns.extend((k, field) for field in cols)
        spans.append(rf"\multicolumn{{{len(cols)}}}{{c}}{{{name}}}")
        rules.append(rf"\cmidrule(lr){{{begin}-{begin+len(cols)-1}}}")
    body = [line("", "", "", *spans), "".join(rules),
            line("$N$", "$f$", "$m$", *(r"\multicolumn{1}{c}{$W$}" if f == "w" else fields[f] for _, f in columns))]
    selected = {
        MG: {800: (.25, .75, .95), 1000: (.25, .75, .95)},
        ED: {800: (0., .95), 1000: (.25, .95)},
        RZ: {800: (.95,), 1000: (.75, .95)},
    }
    for problem, budgets in selected.items():
        body.extend([r"\midrule", panel(3+len(columns), problem)])
        snapshots = sorted((r for r in archive["snapshots"] if r["problem"] == problem),
                           key=lambda r: (r["budget"], r["fraction"]))
        last = None
        for row in snapshots:
            n, f = row["budget"], row["fraction"]
            if not full and f not in budgets[n]:
                continue
            if full and last is not None and n != last:
                body.append(r"\addlinespace[.2em]")
            last = n
            values = []
            for k, field in columns:
                x = row["selectors"][k][field]
                if field == "w":
                    values.append(f"{x:.9f}")
                elif field == "wall_ms":
                    values.append(f"{x:.2f}")
                else:
                    values.append(x)
            body.append(line(fmt_budget(n), f"{f:.2f}", row["n_eligible"], *values))
    group_breaks = (3, 6, 11) if full else (3, 5, 8)
    table("ec_tab_selectors_full" if full else "tab5_terminal_selectors",
          "r"*(3+len(columns)), body, ".55em" if full else ".52em", group_breaks,
          "1.15em" if full else "1.05em")


def prequential_table():
    body = [line("Trajectory", r"$L_G$", r"$L_T$", r"$L_T - L_G$",
                 r"$L_{\mathrm{mix}}$", "Tail fits", "Nonconv.")]
    total_fits = total_nonconverged = 0
    for letter, budget in (("A", 800), ("B", 1000)):
        subtotal = failures = 0
        for code in ("MG", "RZ", "ED"):
            path = DATA / f"A0_4_p0zero_profile_{code}_B{budget}.jsonl"
            records = [json.loads(row) for row in path.read_text(encoding="utf-8").splitlines()
                       if row.strip()]
            setup, item = records[0]["setup"], records[-1]["A11"]
            if code == "MG":
                heading = f"Panel {letter}. $N = {fmt_budget(setup['budget'])}$ (Seed~{setup['seed']})"
                body.extend([r"\midrule", panel(7, heading)])
            lg, lt = item["expert_logloss_G"], item["expert_logloss_T"]
            fits, nonconverged = item["n_tail_fits"], item["fit_nonconverged_count"]
            subtotal += fits
            failures += nonconverged
            body.append(line(setup["problem"], mathnum(lg, 4), mathnum(lt, 4), mathnum(lt-lg, 4),
                             mathnum(item["expert_logloss_agg"], 4), fits, nonconverged))
        body.append(line("Subtotal", "", "", "", "", f"{subtotal:,}", failures))
        total_fits += subtotal
        total_nonconverged += failures
    body.extend([r"\midrule", line("Combined Total", "", "", "", "", f"{total_fits:,}", total_nonconverged)])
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
            body.append(line(fmt_budget(r["budget"]), r["comparator"], contrast(r, "u_excl"),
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
    checkpoints = [checkpoint(matched=False), checkpoint(matched=True)]
    cells = production()
    archive = read("terminal_selectors")
    timings = theory["theorem4"]
    with mpl.rc_context(STYLE):
        geometry(theory)
        discontinuity(theory)
        microgrid(checkpoints)
        utilities(cells)
        selection_and_scaling(archive, timings)
    intervention_table(checkpoints)
    production_tables(cells)
    for full in (False, True):
        selector_table(archive, full)
    contrasts_table(read("shetkg_prod")["contrasts"])
    scaling_table(timings)
    prequential_table()


if __name__ == "__main__":
    # Matplotlib's Computer Modern fonts use Unix timestamps. FontTools
    # converts these on read. Leave all other font and rendering diagnostics on.
    logging.getLogger("fontTools.ttLib.tables._h_e_a_d").addFilter(
        lambda record: record.getMessage() not in {
            "'created' timestamp seems very low; regarding as unix timestamp",
            "'modified' timestamp seems very low; regarding as unix timestamp",
        })
    main()
