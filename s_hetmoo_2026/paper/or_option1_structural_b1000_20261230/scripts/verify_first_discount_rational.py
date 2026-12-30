"""Verify structural checks and the three studies from the archived numerical evidence."""

import csv
import importlib.util
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.stats import t


ROOT = Path(__file__).resolve().parents[3]
VERIF = ROOT / "s_hetmoo_cov" / "verification_b1000"


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = mod
    spec.loader.exec_module(mod)
    return mod


def verify_first_discount():
    beta = Fraction(1, 4)
    c = Fraction(3, 4)
    lam = Fraction(3)
    p_star = Fraction(7, 8)
    gamma = Fraction(1, 2)
    for k in range(2, 9):
        geometry = tuple((Fraction(j, k + 1), Fraction(k + 1 - j, k + 1))
                         for j in range(1, k + 1))
        assert len(geometry) == k
        assert all(x + y == 1 for x, y in geometry)
        overlap = Fraction(1, (k + 1) ** 2)
        jump = (lam - gamma) * (1 - p_star) * overlap
        assert jump == Fraction(5, 16 * (k + 1) ** 2)
        assert -jump / 2 == -Fraction(5, 32 * (k + 1) ** 2)
    assert beta == 1 - c


def verify_reconciliation_and_study1_bounds():
    data = read("A0_3b_merged_MG_B800")
    pooled = data["regret"]["levels"][1]["relative_loss"] * 100
    assert f"{pooled:.2f}" == "10.20"
    quarter = next(row for row in data["fractions"] if row["fraction"] == 0.25)
    level = next(row for row in quarter["levels"] if row["samples_per_scramble"] == 1024)
    single_loss = 100 * level["loss"] / level["best"]["gain"]
    assert f"{single_loss:.2f}" == "50.79"
    losses = [next(row for row in entry["levels"] if row["samples_per_scramble"] == 1024)["loss"]
              for entry in data["fractions"]]
    share = 100 * level["loss"] / sum(losses)
    assert f"{share:.2f}" == "89.87"
    assert level["best"]["site"] == 226 and level["best"]["b"] == 1
    assert level["chosen"]["site"] == 1755 and level["chosen"]["b"] == 2

    ab = json.loads((VERIF / "attribution_mg.json").read_text(encoding="utf-8"))
    base = ab["pre_state"]
    lev = next(v for v in ab["levels"] if v["samples_per_scramble"] == 1024)
    raw = {k: np.asarray(v, dtype=float) * 1e6 for k, v in lev["raw"].items()}
    d_leg = (raw["leg_226"] - raw["leg_1755"]).mean()
    d_lock = (raw["locked_226"] - raw["locked_1755"]).mean()
    d_w = (raw["w_226"] - raw["w_1755"]).mean()
    lock_share = 100.0 * (d_lock - d_leg) / (d_w - d_leg)
    assert f"{lock_share:.2f}" == "98.91"
    base_shift = -0.5 * (base["locked"] - base["leg"]) * 1e6
    post_shift = (d_lock - d_leg) - base_shift
    assert f"{base_shift:.2f}" == "1037.23"
    assert f"{post_shift:.2f}" == "-1475.35"
    gap0 = (base["w"] - base["locked"]) * 1e6
    hi = gap0 + raw["w_226"] - raw["locked_226"]
    lo = -gap0 - (raw["w_1755"] - raw["locked_1755"])
    bmin = (raw["leg_226"] - raw["leg_1755"]) - (raw["locked_226"] - raw["locked_1755"]) - 0.75 * hi
    bmax = (raw["leg_226"] - raw["leg_1755"]) - (raw["locked_226"] - raw["locked_1755"]) - 0.75 * lo
    assert f"{bmin.mean():.2f}" == "301.12"
    assert math.floor(bmin.mean() * 100.0) / 100.0 == 301.11
    assert math.ceil(bmax.mean() * 100.0) / 100.0 == 578.73
    assert f"{100.0 * bmin.mean() / d_leg:.2f}" == "79.60"
    locked_lo = ((raw["locked_226"] - raw["locked_1755"]) + lo).mean()
    locked_hi = ((raw["locked_226"] - raw["locked_1755"]) + hi).mean()
    assert math.floor(locked_lo * 100.0) / 100.0 == -247.32
    assert math.ceil(locked_hi * 100.0) / 100.0 == 122.84


def verify_moving_geometry_and_cht():
    cov = _load(ROOT / "s_hetmoo_cov" / "coverage_dp.py")
    leg = _load(ROOT / "s_hetmoo_v8" / "pareto_dp_v8.py")
    eps = 1.0 / 64.0
    w0 = cov.solve_coverage_all_deletions([[0.2, 0.2], [0.2 - eps, 0.5]], [0.875, 1.0], 0.25).value
    w_lo = cov.solve_coverage_all_deletions([[0.2, 0.2], [0.2 - 3 * eps, 0.5]], [0.875, 1.0], 0.25).value
    w_hi = cov.solve_coverage_all_deletions([[0.2, 0.2], [0.2 + eps, 0.5]], [0.875, 1.0], 0.25).value
    assert abs(0.5 * (w_lo + w_hi) - w0 + 0.06) < 1e-13

    rng = np.random.default_rng(1705)
    real_hull = leg._hull
    unit_calls = 0

    def count_unit(slopes, intercepts, queries):
        nonlocal unit_calls
        unit_calls += 1
        return real_hull(slopes, intercepts, queries)

    leg._hull = count_unit
    try:
        for m in (25, 50, 100, 200, 400, 600):
            x = np.arange(1, m + 1) / (m + 1)
            for f in (np.column_stack((x, 1.0 - x)), rng.random((m, 2))):
                p = rng.uniform(0.75, 1.0, m)
                leg.solve_robust_pareto_all_deletions(f, p)
    finally:
        leg._hull = real_hull
    assert unit_calls == 0

    rng2 = np.random.default_rng(720)
    dense_calls = dense_deletions = 0

    def check_hull(slopes, intercepts, queries):
        nonlocal dense_calls
        vals, ids = real_hull(slopes, intercepts, queries)
        direct_max = (queries[:, None] * slopes + intercepts).max(axis=1)
        np.testing.assert_array_equal(vals, direct_max)
        dense_calls += 1
        return vals, ids

    leg._hull = check_hull
    try:
        for m in (140, 180, 194):
            for k in range(8):
                f = np.column_stack([np.arange(m), np.arange(m)[::-1]])
                if k % 2:
                    f += rng2.integers(-1, 2, size=f.shape)
                f = f.astype(float) / 1024.0
                p = 0.75 + rng2.integers(0, 4, m) / 16.0
                perm = rng2.permutation(m)
                a = leg.solve_robust_pareto_all_deletions(f[perm], p[perm])
                b = leg.solve_robust_pareto_cubic(f[perm], p[perm])
                assert a.lower == b.lower
                np.testing.assert_array_equal(a.deletion_values, b.deletion_values)
                dense_deletions += m
    finally:
        leg._hull = real_hull
    assert dense_calls == 2988 and dense_deletions == 4112


ED, MG, RZ = "ED-Staff-24", "Microgrid-BESS-24", "Het-RZDT2"
BUDGETS = (300, 500, 800, 1000)
METHODS = ("SHetKG", "SAASBO-cMOO", "BoTorch-qLogNEHVI", "hetGP-cParEGO",
           "SK-MOO-MOCBA", "MORBO-c")


def read(name):
    return json.loads((VERIF / (name + ".json")).read_text(encoding="utf-8"))


def close(x, y):
    np.testing.assert_allclose(x, y, rtol=1e-11, atol=1e-14)


def cell_key(row):
    return row["problem"], int(row["budget"]), row["method"]


def verify_merge(archive, datasets):
    cert = read("MERGE_CERTIFICATE_B1000")
    assert cert["complete"]
    total = 0
    for name, data in datasets.items():
        entry = cert[name]
        rows = data["cells"]
        assert len({cell_key(r) for r in rows}) == len(rows) == entry["n_cells"]
        assert sum(r["n_runs"] for r in rows) == data["n_runs"] == entry["n_runs"]
        assert sum(r["budget"] < max(BUDGETS) for r in rows) == entry["archived_cells_checked"]
        assert entry["archived_max_drift"] == 0
        assert entry["incomplete_cells"] == data["incomplete_cells"]
        if name != "fh_dev":
            assert not entry["incomplete_cells"]
        if name != "shetkg_prod":
            assert entry["max_stored_error"] == data["max_stored_error"] == 0
        if "n_contrasts" in entry:
            assert entry["n_contrasts"] == len(data["contrasts"])
        total += data["n_runs"]
    assert total == cert["total_saved_reports"]
    assert cert["terminal_selectors"]["n_snapshots"] == len(archive["snapshots"])
    assert cert["terminal_selectors"]["budgets"] == archive["budgets"] == list(BUDGETS[-2:])
    print(f"Merge: {total:,} reports; {len(datasets['fh_dev']['incomplete_cells'])} incomplete development cells.")


def verify_missing_runs(datasets):
    # Each missing seed contributes either zero or one shared-failure event.
    counts = {}
    for name, data in datasets.items():
        events = [r["n_runs"] * r["b_ge2_positive_rate"] for r in data["cells"]]
        close(events, np.rint(events))
        missing = sum(len(r["missing_seeds"]) for r in data["incomplete_cells"])
        hits = sum(round(x) for x in events)
        counts[name] = hits, hits + missing, data["n_runs"] + missing
    pooled = tuple(map(sum, zip(*counts.values())))
    for label, observed, expected, percentages in (
        ("All", pooled, (1107, 1112, 3705), ("29.88%", "30.01%")),
        ("Development", counts["fh_dev"], (388, 393, 1330), ("29.17%", "29.55%")),
    ):
        assert observed == expected
        lo, hi, attempts = observed
        assert (f"{lo/attempts:.2%}", f"{hi/attempts:.2%}") == percentages
        print(f"  {label}: [{lo}/{attempts}, {hi}/{attempts}] = [{lo/attempts:.2%}, {hi/attempts:.2%}]")


def bounds(x):
    margin = t.ppf(.95, len(x)-1) * np.std(x, ddof=1) / math.sqrt(len(x))
    return np.mean(x) - margin, np.mean(x) + margin


def verify_ratio(numerator, denominator, stored):
    """Invert the paired one-sided t test for the lower Fieller endpoint."""
    n = len(denominator)
    xy = np.array([denominator, numerator])
    means = xy.mean(axis=1)
    matrix = np.outer(means, means) - t.ppf(.95, n-1)**2 * np.cov(xy) / n
    a, b = matrix[0]
    assert a > 0
    lower = (b - math.sqrt(b*b - a*matrix[1, 1])) / a
    close(means[1] / means[0], stored["estimate"])
    close(lower, stored["fieller_lcb95"])


def verify_heldout_actions(level, held, code):
    expected = {
        "leg": (7261, 976, "59.69", "62.13", "96.08%"),
        "neu": (1308, 904, "73.34", "96.26", "76.19%"),
        "w": (1308, 904, "74.20", "97.88", "75.80%"),
    }
    assert level["reference_active"] and level["samples_per_scramble"] == 1024
    challenger, single = level["heldout_challenger"], level["heldout_single_site"]
    assert held["challenger"].shape == held["single_site"].shape == (8,)
    close([challenger["heldout_gain"], single["heldout_gain"]],
          [held["challenger"].mean(), held["single_site"].mean()])
    loss = (held["challenger"] - held["single_site"]).mean()
    gain = np.maximum(held["challenger"], 0.).mean()
    observed = (challenger["action"], single["action"], f"{loss*1e6:.2f}",
                f"{gain*1e6:.2f}", f"{loss/gain:.2%}")
    assert observed == expected[code], (code, observed)
    print(f"  {code} held-out actions {observed[0]} vs {observed[1]}: "
          f"{observed[2]} / {observed[3]} ({observed[4]})")


def verify_regret(menu, raw, code):
    state, = menu["fractions"]
    for level in state["levels"]:
        draws = level["samples_per_scramble"]
        gains = raw[draws]
        held = {k: np.asarray(v) for k, v in level["heldout"].items()}
        half = menu["scrambles"] // 2
        for role, name in (("best", "challenger"), ("chosen", "chosen")):
            values = gains[f"{code}_{level[role]['action']}"]
            close(level[role]["gain"], values.mean())
            close(held[name], values[half:])
        positive = np.maximum(held["challenger"], 0.)
        close(held["positive_gain"], positive)
        if draws == max(raw):
            verify_heldout_actions(level, held, code)
        for who in ("chosen", "single_site"):
            summary = next(v for v in menu["regret"][who]["levels"] if v["samples_per_scramble"] == draws)
            best = level["best"]["gain"]
            loss = best - level[who]["gain"]
            close([level["loss_"+who], summary["mean_loss"], summary["mean_positive_gain"],
                   summary["relative_loss"]], [loss, loss, best, loss/best])
            diff = held["challenger"] - held[who]
            contrast = diff - .10 * positive
            for key, values in (("loss_"+who, diff), ("positive_gain", positive),
                                ("contrast_"+who, contrast)):
                close(held[key], values)
                close(summary["heldout"][key], values)
            close([summary["heldout_mean_loss"], summary["heldout_positive_gain"]],
                  [diff.mean(), positive.mean()])
            close([summary[k+"_lcb95"] for k in ("loss", "positive_gain", "contrast")],
                  [bounds(x)[0] for x in (diff, positive, contrast)])
            verify_ratio(diff, positive, summary["heldout_relative_loss"])
            if draws == max(raw):
                ratio = summary["heldout_relative_loss"]
                print(f"  {menu['objective']} {who}: loss {loss/best:.2%}, "
                      f"held out {ratio['estimate']:.2%} [LCB {ratio['fieller_lcb95']:.2%}]")


def verify_matched_study(archive):
    study = read("attribution_mg_b1000")
    ranks = read("full_menu_MG_B1000_frac1_ranks")
    named = study["named_actions"]
    snapshot, = (r for r in archive["snapshots"] if r["problem"] == MG
                 and r["budget"] == max(BUDGETS) and r["fraction"] == .25)
    for k in ("problem", "budget", "spent"):
        assert study[k] == ranks[k] == snapshot[k]
    assert study["n_actions"] == ranks["n_actions"]
    assert study["seed"] == archive["seed"]
    for k in ("fraction", "n_paid", "n_eligible"):
        assert study[k] == snapshot[k]
    state = study["pre_state"]
    sel = snapshot["selectors"]
    close([state["leg"], state["locked"], state["w"]],
          [sel["l2"]["l2"], sel["l2"]["w"], sel["w"]["w"]])
    raw = {l["samples_per_scramble"]: {k: np.asarray(v) for k, v in l["raw"].items()}
           for l in study["levels"]}
    assert set(raw) == {2**study["power"], 2**(study["power"]+1)}
    print(f"MG N={study['budget']}, n_eval={study['spent']}, {study['n_actions']:,} actions, "
          f"{study['n_actions']*study['scrambles']*max(raw):,} draws per objective")
    a, b, w = (named[k]["action"] for k in ("best_l2", "chosen", "best_w"))
    assert (study["budget"], w, study["scrambles"], max(raw)) == (1000, 1308, 16, 1024)
    # Standalone legacy gain, before subtracting the original choice.
    legacy = raw[1024]["leg_1308"] * 1e6
    assert legacy.shape == (16,)
    mean = legacy.mean()
    half_width = t.ppf(.975, len(legacy)-1) * legacy.std(ddof=1) / math.sqrt(len(legacy))
    ucb = bounds(legacy)[1]
    assert f"{mean:.2f}" == "-46.51"
    assert (f"{mean-half_width:.2f}", f"{mean+half_width:.2f}") == ("-46.62", "-46.39")
    assert f"{ucb:.2f}" == "-46.41"
    print(f"  Legacy gain for action {w} (1e-6): {mean:.2f}, "
          f"95% CI [{mean-half_width:.2f}, {mean+half_width:.2f}], one-sided 95% UCB {ucb:.2f}")
    for level in study["levels"]:
        draws = level["samples_per_scramble"]
        x = raw[draws]
        assert all(len(v) == study["scrambles"] for v in x.values())
        baseline = x[f"leg_{a}"] - x[f"leg_{b}"]
        close([baseline.mean(), bounds(baseline)[0]], [level["legacy_gap"], level["legacy_gap_lcb95"]])
        assert bounds(baseline)[0] > 0
        for code in ("leg", "locked", "neu", "w"):
            u, v, z = (x[f"{code}_{j}"] for j in (a, b, w))
            gap = u - v
            if code != "leg":
                row = level["comparisons_best_l2_vs_chosen"][code]
                close([gap.mean(), *bounds(gap)], [row["gap"], row["gap_lcb95"], row["gap_ucb95"]])
                assert row["rank_reversal"] and bounds(gap)[1] < 0
                verify_ratio(baseline-gap, baseline, row["fraction_removed"])
            lead = level["comparisons_best_w_vs_chosen"][code]
            close([z.mean(), v.mean(), (z-v).mean(), *bounds(z-v)],
                  [lead[k] for k in ("gain_best_w", "gain_chosen", "diff", "lcb95", "ucb95")])
            if draws == max(raw):
                print(f"  {code}: legacy leader gap {gap.mean()*1e6:+.2f}, "
                      f"W leader gain {z.mean()*1e6:+.2f}, gap {(z-v).mean()*1e6:+.2f}")
        weight = 1/named["chosen"]["b"] - 1/named["best_l2"]["b"]
        pre = weight * (state["locked"] - state["leg"])
        change = (x[f"locked_{a}"] - x[f"locked_{b}"] - baseline).mean()
        if draws == max(raw):
            print(f"  Locked change {change*1e6:+.2f} = {pre*1e6:+.2f} pre + {(change-pre)*1e6:+.2f} post")

    for objective, code in (("legacy_l2", "leg"), ("neutral_l2", "neu"), ("sharp_w", "w")):
        menu = read("full_menu_MG_B1000_frac1_" + objective)
        assert menu["objective"] == objective
        assert all(menu[k] == study[k] for k in ("problem", "budget", "seed", "seed_tag", "scrambles"))
        fraction, = menu["fractions"]
        assert fraction["actions"] == study["n_actions"] and fraction["paid_sites"] == study["n_paid"]
        assert fraction["spent"] == study["spent"] and fraction["fraction"] == study["fraction"]
        close(fraction["current"], state[code])
        assert {v["samples_per_scramble"] for v in fraction["levels"]} == set(raw)
        final = max(fraction["levels"], key=lambda v: v["samples_per_scramble"])
        ranking = ranks[objective]
        top = ranking["top20"]
        assert [r["rank"] for r in top] == list(range(1, 21))
        assert len({r["action"] for r in top}) == len(top)
        assert top[0]["action"] == final["best"]["action"] == (a if code == "leg" else w)
        assert final["chosen"]["action"] == b
        if code == "w":
            assert final["single_site"]["action"] == named["single_w"]["action"]
        ordered = {r["rank"]: r for r in top}
        for action in named.values():
            r = ranking["tracked"][str(action["action"])]
            assert all(r[k] == action[k] for k in ("action", "site", "b"))
            assert 1 <= r["rank"] <= study["n_actions"]
            assert ordered.setdefault(r["rank"], r) == r
            key = f"{code}_{r['action']}"
            if key in raw[max(raw)]:
                close(r["coupled_gain"], raw[max(raw)][key].mean())
            for k in ("best", "chosen", "single_site"):
                if final[k]["action"] == r["action"]:
                    close(r["coupled_gain"], final[k]["gain"])
        assert np.all(np.diff([ordered[i]["coupled_gain"] for i in sorted(ordered)]) <= 0)
        print(f"  {objective} tracked ranks: " + ", ".join(
            f"{k} #{r['rank']:,}" for k, r in ranking["tracked"].items()))
        verify_regret(menu, raw, code)


def verify_holm(data, cells, seeds):
    families = {}
    flips = rejected = 0
    for r in data["contrasts"]:
        p, n, other = r["problem"], r["budget"], r["comparator"]
        families.setdefault((p, n), []).append(r)
        assert r["seeds"] == list(seeds) and r["n_paired"] == len(seeds)
        for u in ("u_excl", "u_cov"):
            diff = cells[p, n, "SHetKG"][u+"_mean"] - cells[p, n, other][u+"_mean"]
            close(r[u+"_diff"], diff)
        flip = r["u_excl_diff"] * r["u_cov_diff"] < 0
        assert r["sign_flip"] == flip
        flips += flip
    for (p, n), family in families.items():
        assert sorted(r["comparator"] for r in family) == sorted(METHODS[1:])
        decisions = []
        for u in ("u_excl", "u_cov"):
            order = sorted(family, key=lambda r: r[u+"_p"])
            running = 0.
            significant = set()
            for i, row in enumerate(order):
                prob = row[u+"_p"]
                assert 0 < prob <= 1
                running = min(1., max(running, (len(order)-i)*prob))
                close(row[u+"_holm"], running)
                if running <= .05:
                    assert not row["sign_flip"] and p == ED
                    significant.add(row["comparator"])
            decisions.append(significant)
        assert decisions[0] == decisions[1] and not any(r["significance_flip"] for r in family)
        rejected += len(decisions[0])
    print(f"  {data['dataset']}: {len(data['contrasts'])} paired contrasts, {flips} sign flips, "
          f"{rejected} common Holm rejections, no rejection changes")
    return set(families)


def verify_utilities(prod, dev, beta):
    cells = {cell_key(r): r for r in prod["cells"]}
    with (VERIF / "shetkg_prod.csv").open(encoding="utf-8", newline="") as src:
        rows = list(csv.DictReader(src))
    assert len(rows) == len(cells) and {cell_key(r) for r in rows} == cells.keys()
    for row in rows:
        stored = cells[cell_key(row)]
        for k, value in stored.items():
            if isinstance(value, (int, float)):
                close(float(row[k]), value)
        close(float(Fraction(row["cvr_exact"])), stored["cvr_mean"])
        assert stored["n_runs"] == 20
        close(stored["u_excl_mean"] - stored["u_cov_mean"], stored["redundancy_bonus_mean"])
        hits = stored["n_runs"] * stored["b_ge2_positive_rate"]
        close(hits, round(hits))

    # Operational hypervolumes are in physical units. Normalize by the
    # simulator reference rectangles before reconstructing failed area.
    areas = {ED: 1.55*1.50, MG: 1.30*1.15}
    price = (1-beta)/beta
    total_hits = total_runs = 0
    changes = []
    botorch_beta = {}
    for p, area in areas.items():
        hits = runs = 0
        for n in BUDGETS:
            primary = [cells[p, n, m] for m in METHODS]
            leaders = [max(primary, key=lambda r: r[u+"_mean"])["method"] for u in ("u_excl", "u_cov")]
            if leaders[0] != leaders[1]:
                changes.append((p, n))
            crossings = []
            for r in primary:
                runs += r["n_runs"]
                hits += round(r["b_ge2_positive_rate"] * r["n_runs"])
                h, before, after = r["hv_mean"]/area, r["u_excl_mean"], r["u_cov_mean"]
                e, b = (h-before)/price, r["redundancy_bonus_mean"]/price
                assert h >= 0 and e >= 0 and b >= 0
                close(h-price*(e+b), after)
                if before:
                    close((before-after)/before, r["u_excl_minus_u_cov_share"])
                if h > 0:
                    low, high = e/(h+e), (e+b)/(h+e+b)
                    close([h-(1-low)*e/low, h-(1-high)*(e+b)/high], [0., 0.])
                    assert (low < beta < high) == (before > 0 > after)
                    if p == ED and r["method"] == "BoTorch-qLogNEHVI":
                        botorch_beta[n] = low, high
                        print(f"  {p} N={n} {r['method']} beta ({low:.6f}, {high:.6f}), "
                              f"score loss {(before-after)/before:.1%}")
                if before > 0 > after:
                    crossings.append(r["method"])
            print(f"  {p} N={n}: {len(crossings)}/{len(primary)} crossings {', '.join(crossings)}")
        print(f"  {p}: {hits}/{runs} = {hits/runs:.1%} ({runs//len(METHODS)} per method)")
        total_hits += hits
        total_runs += runs
    assert set(botorch_beta) == set(BUDGETS)
    lo_300, hi_1000 = botorch_beta[300][0], botorch_beta[1000][1]
    assert lo_300 > hi_1000  # These two intervals alone rule out a common beta.
    assert (f"{lo_300:.6f}", f"{hi_1000:.6f}") == ("0.235437", "0.221645")
    print(f"Primary: {total_hits}/{total_runs} = {total_hits/total_runs:.1%}; leader changes {changes}")
    assert verify_holm(prod, cells, range(200, 220)) == {(p, n) for p in areas for n in BUDGETS}
    verify_holm(dev, {cell_key(r): r for r in dev["cells"]}, range(100, 105))


def verify_selectors(archive):
    snapshots = archive["snapshots"]
    keys = {(v["problem"], v["budget"], v["fraction"]) for v in snapshots}
    assert len(keys) == len(snapshots)
    assert keys == {(p, n, f) for p in (MG, ED, RZ) for n in archive["budgets"]
                    for f in (0., .25, .50, .75, .95)}
    for row in snapshots:
        mp, leg, sharp = (row["selectors"][k] for k in ("mean_pareto", "l2", "w"))
        assert mp["dominated_eligible"] == mp["dominated_safer"] == 0
        for s in (mp, leg, sharp):
            assert len(set(s["indices"])) == s["size"] <= row["n_eligible"]
            assert len(set(s["dominated_eligible_indices"])) == s["dominated_eligible"]
            assert len(set(s["dominated_indices"])) == s["dominated_safer"]
            assert set(s["dominated_indices"]) <= set(s["dominated_eligible_indices"]) <= set(s["indices"])
            assert s["wall_ms"] >= 0
        close(sharp["w"] - mp["w"], row["w_gap"])
        close(leg["l2"] - mp["l2"], row["l2_gap"])
        assert sharp["w"] >= max(mp["w"], leg["w"]) - 1e-14
        assert leg["l2"] >= max(mp["l2"], sharp["l2"]) - 1e-14
        if (row["problem"], row["budget"], row["fraction"]) == (RZ, 1000, .75):
            # The legacy portfolio is feasible for the nondominated restriction.
            assert leg["dominated_eligible"] == 0
            gap = sharp["w"] - leg["w"]
            improvement = sharp["w"] - mp["w"]
            assert f"{improvement:.9f}" == "0.004162650"
            # Subtract the printed scores exactly, but bound the share before rounding.
            best, witness = (f"{s['w']:.9f}" for s in (sharp, leg))
            assert (best, witness) == ("0.312103057", "0.311692834")
            assert Fraction(best) - Fraction(witness) == Fraction("0.000410223")
            assert 0 <= gap <= 0.000410224 and 0 <= gap / improvement <= .09855
            assert (leg["w"] - mp["w"]) / improvement >= .90145
            print(f"  {RZ} N=1,000 f=0.75: nondominated witness gap {gap:.12f}, "
                  f"{gap/improvement:.3%} of improvement, {1-gap/improvement:.3%} attainable")
        if row["problem"] == MG and row["fraction"] == .75:
            print(f"  MG N={row['budget']} f={row['fraction']}: W/Mean-Pareto {sharp['w']/mp['w']:.2f}x, "
                  f"W minus legacy {sharp['w']-leg['w']:.9g}")
    for n in [*archive["budgets"], None]:
        group = [r["selectors"] for r in snapshots if n is None or r["budget"] == n]
        wins = [sum(s["w"]["w"] > s[k]["w"] + 1e-14 for s in group) for k in ("mean_pareto", "l2")]
        larger = sum(s["w"]["size"] > s["mean_pareto"]["size"] for s in group)
        counts = {k: tuple(sum(s[k][j] for s in group) for j in ("dominated_eligible", "dominated_safer"))
                  for k in ("mean_pareto", "l2", "w")}
        print(f"  N={n or 'pooled'}, {len(group)} snapshots: W improvements (MP, L2) {wins}, "
              f"larger than MP {larger}, dominated/safer {counts}")


def verify_prequential(archive):
    fits = predictions = failures = trajectories = 0
    for n in archive["budgets"]:
        subtotal = 0
        for code, problem in (("MG", MG), ("RZ", RZ), ("ED", ED)):
            path = VERIF / f"A0_4_p0zero_profile_{code}_B{n}.jsonl"
            records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
            setup, item = records[0]["setup"], records[-1]["A11"]
            assert setup["problem"] == problem and setup["seed"] == archive["seed"]
            assert setup["budget"] == item["total_evals"] == n
            assert item["n_tail_fits"] == n-item["n_init"]+1
            assert item["n_seq_explore"] + item["n_seq_rep"] == n-item["n_init"]
            g, tilt, mix = (item["expert_logloss_"+k] for k in ("G", "T", "agg"))
            close(mix, math.log(2)-np.logaddexp(-g, -tilt))
            assert tilt < g and mix <= min(g, tilt)+math.log(2)+1e-10
            print(f"  {problem} N={n}: T minus G {tilt-g:+.4f} nats")
            subtotal += item["n_tail_fits"]
            predictions += n-item["n_init"]
            failures += item["fit_nonconverged_count"]
            trajectories += 1
        fits += subtotal
        print(f"  N={n}: {subtotal:,} fits")
    assert failures == 0 and fits == predictions + trajectories
    print(f"Prequential: {trajectories} trajectories, {fits:,} fits, {predictions:,} predictions, "
          f"{failures} nonconverged.")


if __name__ == "__main__":
    sys.dont_write_bytecode = True  # Keep imports of the two solver sources read-only.
    verify_first_discount()
    verify_reconciliation_and_study1_bounds()
    verify_moving_geometry_and_cht()
    archive = read("terminal_selectors")
    datasets = {k: read(k) for k in ("shetkg_prod", "fh_dev", "v72_mech")}
    verify_merge(archive, datasets)
    verify_missing_runs(datasets)
    verify_matched_study(archive)
    verify_utilities(datasets["shetkg_prod"], datasets["fh_dev"], archive["beta_risk"])
    verify_selectors(archive)
    verify_prequential(archive)
    print("PASS: first discount, MG reconciliation and outward bounds, moving geometry, "
          "CHT instrumentation, merged studies and prequential forecasts.")
