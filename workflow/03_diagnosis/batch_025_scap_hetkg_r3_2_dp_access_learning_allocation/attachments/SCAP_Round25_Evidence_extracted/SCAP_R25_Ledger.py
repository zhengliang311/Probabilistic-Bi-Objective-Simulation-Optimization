"""Read-only audit of the four Round 25 JSON ledgers at fd00c45.

Run python -B -W error SCAP_R25_Ledger.py /path/to/repo > ledger.json
Accepts the batch directory instead of the repository root. Standard library only.
Reaggregates recorded data. It cannot verify unrecorded traces, seeds or runs.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import exp, isclose
from pathlib import Path
from statistics import NormalDist, mean

BATCH = "workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation"
FILES = {
    "exp_dp_allocation/exp_dp_results.json": 150,
    "exp_dp_r2_refinement/exp_dp_r2_results.json": 270,
    "exp_dp_r2_refinement/dp4c_64anti_results.json": 55,
    "exp_dp_r2_refinement/dp4j_splitnom_results.json": 55,
}
SEEDS = range(100, 105)
HD, HET = (2, 3), (0, 2, 3)
CELLS = (("Microgrid-BESS-24", 800), ("Het-RZDT2", 300), ("HD-Nonlin-20", 500),
         ("HD-Spectral-30", 500), ("Homo-Null-20", 800), ("ED-Staff-24", 300))
REF_BOX = (1.495, 1.8, 2.08, 2.7, 2.08, 2.325)
REF_HV = (1., .974393, 1.2954556348417365, 1.463586500201018, 1.1495418454442432, 1.)


def close(a, b):
    assert isclose(a, b, abs_tol=1e-12, rel_tol=1e-12), (a, b)


def validate(r):
    c, b = r["cell"], Counter(r["blocks"])
    assert r["seed"] in SEEDS and (r["problem"], r["budget"]) == CELLS[c]
    assert sum(int(k[-1])*v for k, v in b.items()) == r["budget"]
    assert b["init3"] == 6 and b["init1"] == 12
    assert r["repeat_calls"] == b["repeat1"] + 2*b["repeat2"]
    assert r["pair_checks"] == b["repeat2"] + b["open2"] == r["pairs"] - b["mandatory2"]
    assert r["plans"] == b["repeat1"] + b["open1"] + r["pair_checks"]
    assert r["min_gap"] >= -1e-10 and 0 <= r["mix_error"] < 1e-9
    assert r["pos_hv"] == int(r["hv_raw"] > 0) and 0 <= r["cvr"] <= 1
    assert r["size"] or r["cvr"] == 1
    assert r["splits_G"] == r["splits"][2]
    close(r["hv_raw"], r["hv_disp"] * REF_HV[c])
    close(r["u_cov"] + r["charge"], r["hv_raw"] / REF_BOX[c])
    if c in (1, 2, 3, 4):
        assert r["arch"] + 1e-12 >= r["hv_disp"]
        close(r["discovered"], r["arch"] * REF_HV[c] / REF_BOX[c])
        close(r["u_cov"], r["discovered"] - r["omission"] - r["charge"])
    if r["mode"] == "NoCross":
        assert r["cross"] == r["nonzero_drift"] == r["max_other_variance_l1"] == 0
    if r["mode"] == "NoSplit":
        assert r["splits"] == [0, 0, 0] and r["slope_counts"] == [4, 4, 4]


def paired(d):
    folds = [mean(d[:i] + d[i+1:]) for i in range(len(d))]
    return dict(mean=mean(d), min_loso=min(folds), by_seed=d, loso=folds)


def score(rows, arm):
    def panel(c, mode="Full"):
        return [rows[arm, mode, c, s] for s in SEEDS]

    metrics = []
    for c, (name, budget) in enumerate(CELLS):
        r = panel(c)
        m = {k: mean(a[k] for a in r) for k in ("u_cov", "hv_disp", "cvr", "arch") if r[0][k] is not None}
        m.update(problem=name, budget=budget, dual=sum(a["dual"] or 0 for a in r),
                 positive=sum(a["pos_hv"] for a in r), splits=sum(sum(a["splits"]) for a in r),
                 G=sum(a["splits_G"] for a in r), G_runs=sum(a["splits_G"] > 0 for a in r),
                 fallback=sum(a["audit"]["fallback"] for a in r),
                 decisions=sum(a["audit"]["decisions"] for a in r))
        metrics.append(m)
    mg, rz, nl, sp, null, ed = metrics
    gates = [mg["u_cov"] > 0 and mg["cvr"] <= .25 and mg["positive"] >= 4,
             rz["hv_disp"] >= .96 and rz["dual"] >= 4,
             nl["arch"] >= .98 and nl["cvr"] <= .1,
             sp["arch"] >= .955 and sp["cvr"] <= .1,
             null["cvr"] <= .1 and null["splits"] == 0,
             ed["u_cov"] >= .15 and ed["positive"] == 5]
    result = dict(cells=metrics, gates=gates, passes=sum(gates),
                  full_wall_s=mean(r["wall_sec"] for c in range(6) for r in panel(c)))
    hv = [r["hv_disp"] for r in panel(1)]
    rz.update(report_by_seed=hv, archive_by_seed=[r["arch"] for r in panel(1)],
              best_if_one_perfect=(sum(hv) - min(hv) + 1) / 5)
    for label, mode, cells in (("D_X", "NoCross", HET), ("D_P", "NoSplit", HD)):
        d = {CELLS[c][0]: [a["u_cov"]-b["u_cov"] for a, b in zip(panel(c), panel(c, mode), strict=True)]
             for c in cells}
        result[label] = {k: paired(v) for k, v in d.items()}
        result[label]["pooled"] = paired([mean(v) for v in zip(*d.values(), strict=True)])
    result["passes_requested_data_checks"] = (
        all(gates) and nl["G"] + sp["G"] >= 1 and
        all(result[k]["pooled"][t] > 0 for k in ("D_X", "D_P") for t in ("mean", "min_loso")))
    return result


def oracle(d):
    forks = d["forks"]
    assert len(forks) == 12 and all(f["seed"] in SEEDS and f["match"] for f in forks)
    for f in forks:
        assert len(f["actions"]) == 2 * f["m"] == 2 * len(f["sites"])
        for h, a in enumerate(f["actions"]):
            assert (a["h"], a["j"], a["r"]) == (h, h % f["m"], 1+h//f["m"])
        for s in f["sites"]:
            close(s["A"], s["now"] - f["base"])
            close(s["I"], s["p"]*s["win"]+(1-s["p"])*s["lose"]-s["now"])
        for k in ("KG1", "KG4"):
            close(f["choices"][k]["score"], max(a[k] for a in f["actions"]))
    regrets = {}
    for name, ref in d["oracle_comparison"].items():
        regrets[name] = {}
        for k in ("KG1", "KG4"):
            v = mean(max(a[k] for a in f["actions"]) - f["actions"][f["choices"][name]["h"]][k]
                     for f in forks)
            close(v, ref[k]["mean_regret"])
            regrets[name][k] = v
    u = d["unit"]
    return dict(actions=sum(len(f["actions"]) for f in forks), forks=len(forks),
                distinct_cell_seed=len({(f["cell"], f["seed"]) for f in forks}),
                reported_fork_draw_checks=sum(f["draw_checks"] for f in forks),
                reported_unit_draw_checks=u["draws"], reported_max_draw_error=max(
                    u["inside_error"], max(f["max_kg_draw_error"] for f in forks)),
                max_info_discrepancy=max(abs(s["I"]-s["I_V"]) for f in forks for s in f["sites"]),
                commitment={k: sum(r[k] for r in d["commitment"]) for k in ("executed", "flips")},
                mean_regret=regrets, five_probe_choice=d["checks"]["dp1_choice"],
                raw_clone_totals=u["raw_row_totals"], deduplicated_error=u["max_clone_error"],
                first_150_plans=sum(r["plans"] for r in d["runs"]),
                first_150_min_gap=min(r["min_gap"] for r in d["runs"]),
                first_150_max_value_plus_info=max(r["audit"]["max_V_plus_info"] for r in d["runs"]))


def rz_diagnostics(rows):
    # Independent analytic benchmark calculation on the zero-tail Pareto grid.
    z = NormalDist().inv_cdf(.95)
    grid = [x/100 for x in range(101) if .04-(x/100-.5)**2 + z*.015*exp(2*(1-x/100)) <= 0]
    def area(a):
        return sum((y-x)*(.5+x*x) for x, y in zip(a, a[1:]+[1.2]))
    close(area(grid), REF_HV[1])
    d = dict(front=grid, left_ceiling=area([x for x in grid if x < .5])/area(grid),
             right_ceiling=area([x for x in grid if x > .5])/area(grid))
    for split in (False, True):
        sub = [r for (a, m, c, s), r in rows.items() if m == "Full" and c == 1 and bool(r["splits_G"]) == split]
        d["G_split" if split else "no_G_split"] = dict(n=len(sub), dual=sum(r["dual"] for r in sub),
                    at_least_096=sum(r["hv_disp"] >= .96 for r in sub))
    return d


def main():
    if not __debug__:
        raise RuntimeError("Run without -O so validation assertions are enabled.")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, nargs="?", default=Path("."))
    root = p.parse_args().root
    base = root/BATCH if (root/BATCH).is_dir() else root
    rows, result = {}, {"seeds": list(SEEDS), "sha256": {}}
    for path, n in FILES.items():
        raw = (base/path).read_bytes()
        result["sha256"][path] = sha256(raw).hexdigest()
        data = json.loads(raw)
        assert len(data["runs"]) == n
        if n == 150:
            result["oracle"] = oracle(data)
            result["recorded_versions"] = [data[k] for k in ("python", "numpy", "scipy")]
        for r in data["runs"]:
            key = tuple(r[k] for k in ("arm", "mode", "cell", "seed"))
            assert key not in rows, key
            validate(r)
            rows[key] = r
    counts = Counter(k[0] for k in rows)
    assert Counter(counts.values()) == {20: 10, 55: 6}
    result["arm_counts"] = counts
    result["complete"] = {}
    for arm, count in sorted(counts.items()):
        if count == 55:
            result["complete"][arm] = score(rows, arm)
        else:
            assert all((arm, "Full", c, s) in rows for c in (0, 1, 2, 5) for s in SEEDS)
    result.update(rows=len(rows), modes=Counter(k[1] for k in rows), rz=rz_diagnostics(rows),
                  total_calls=sum(r["budget"] for r in rows.values()),
                  total_plans=sum(r["plans"] for r in rows.values()),
                  min_gap=min(r["min_gap"] for r in rows.values()),
                  max_mix_error=max(r["mix_error"] for r in rows.values()),
                  no_cross_checks=sum(r["pair_checks"] for r in rows.values() if r["mode"] == "NoCross"))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
