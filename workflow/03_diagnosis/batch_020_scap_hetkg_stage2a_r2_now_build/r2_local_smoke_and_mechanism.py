"""Single-threaded SCAP R2 development smoke and paired terminal diagnostics."""
import os
import sys

sys.dont_write_bytecode = True
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import json
from pathlib import Path
from statistics import median
from time import perf_counter
from unittest.mock import patch

import numpy as np
from threadpoolctl import threadpool_info, threadpool_limits

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "batch_019_scap_hetkg_stage2a_competing_routes"
REFERENCE = PREVIOUS / "stage2a_results/stage2a_summary.json"
sys.path.insert(0, str(HERE.parents[2] / "s_hetmoo_2026"))

from benchmarks.synthetic_suite import build_synthetic_suite
from cluster.scap_hetkg_dev_20261229 import build_stage2_pilot as pilot
from cluster.scap_hetkg_dev_20261229.run_scap_shard import _compact_record
from s_hetmoo_scap import runner, variance_event as ve

HD = ("HD-Nonlin-20", "HD-Spectral-30")
COMMON = (("A", 100), ("A", 101), ("C", 100))
PANEL = (
    ("Homo-Null-20", 500, COMMON),
    (HD[0], 300, COMMON),
    (HD[1], 300, COMMON),
    ("ED-Staff-24", 300, (("A", 100), ("C", 103))),
    ("Microgrid-BESS-24", 500, (("A", 100), ("A", 101), ("C", 101))),
)


def quiet_quartile(name, archive, var):
    """Hold the final R2 tree, residual basis, blocks and site weights fixed."""
    ids = np.arange(len(archive.n))
    truth = build_synthetic_suite()[name].true_stds(archive.x_int)[:, 2] ** 2
    quiet = np.lexsort((ids, truth))[:(len(ids) + 3) // 4]
    channel = var.channels[2]
    design = channel.design(var._map(archive.u))
    cells = len(channel.labels)
    # Within a site all fresh blocks have the same design row. Sum their sufficient statistics.
    k, t = var.K[ids], var.T[ids, 2]
    K, T = design[:, :cells].T @ k, design[:, :cells].T @ t
    root = max(t.sum() / k.sum(), 1e-12)
    harmonic = (T + 2 * ve._center(T, K, root)) / (K + 2)
    u = T / K
    ok = u >= 1e-12
    assert np.all(abs(harmonic[ok] / u[ok] - 1) <= 2 / (K[ok] + 2) + 1e-14)
    theta = np.zeros(design.shape[1])
    theta[:cells] = np.log((T + 2 * root) / (K + 2))
    if var.route == "C":
        theta, _ = ve._newton(lambda x: ve.contrast(x, design, k, t, cells, root), theta)
    else:
        np.testing.assert_allclose(np.exp(channel.theta), harmonic, rtol=1e-12)
    shared = np.exp(np.clip(design @ theta, np.log(1e-12), np.log(1e12)))
    arithmetic = (t + 16 * shared) / (k + 16)
    actual = var.predict(archive.u, ids)[:, 2]
    def error(v):
        return float(np.median(abs(np.log(v[quiet] / truth[quiet]))))
    return len(quiet), len(ids), cells, int((~ok).sum()), error(arithmetic), error(actual)


def trajectory(item, reference):
    name, budget, route, seed = (item[k] for k in ("problem", "budget", "method", "seed"))
    prior = reference["cells"][f"{name}|B{budget}"]["methods"][route]["per_seed"][str(seed)]
    # Observe only references to the last completed state and the evaluator's aligned labels.
    report, utilities = runner.report, runner.realized_utilities
    def observe_state(a, model, var, event):
        nonlocal archive, variance
        archive, variance = a, var
        return report(a, model, var, event)

    def observe_labels(f, ok):
        nonlocal feasible
        feasible = ok
        return utilities(f, ok)

    archive = variance = feasible = None
    with patch.object(runner, "report", observe_state), patch.object(runner, "realized_utilities", observe_labels):
        out = runner.run_single_experiment(name, budget, route, seed, n_oos=item["n_oos"])
    assert out["total_evals"] == int(archive.n.sum()) == sum(b["cost"] for b in out["actions"]) == budget
    assert all(p["num_threads"] == 1 for p in threadpool_info() if p["user_api"] == "blas")
    r = _compact_record(item, out, "local", "smoke")
    counts = np.array(r["recommended_visit_counts"], dtype=int)
    assert counts.tolist() == [archive.n[archive.index[tuple(x)]] for x in r["recommended_x"]]
    assert len(feasible) == r["n_reported"] and r["mix_loss_identity_err"] <= 1e-9
    r["infeasible_singletons"] = int(np.count_nonzero((counts == 1) & ~feasible))
    r["hv_disp"] = r["hv"] if r["hv_ratio"] is None else r["hv_ratio"]
    r["prior"] = prior
    if name in HD:
        r["quiet"] = quiet_quartile(name, archive, variance)
    print(f"{item['item_key']} U={r['u_cov']:+.6f} CVR={r['cvr']:.4f} splits={r['n_splits_accepted']} "
          f"wall={r['wall_time_sec']:.2f}s total={r['total_time_sec']:.2f}s", flush=True)
    return r


def reduction(old, new):
    return f"{100 * (1 - new / old):+z.2f}%" if old else "undefined"


def report_text(rows, elapsed):
    def label(r):
        return f"{r['problem']} {r['budget']} / {r['method'][-1]}{r['seed']}"

    def paired(r, key):
        old, new = r["prior"][key], r[key]
        return f"{old:.6f} → {new:.6f} ({new-old:+.6f})"

    null = [r for r in rows if r["problem"] == "Homo-Null-20"]
    other = [r for r in rows if r["problem"] != "Homo-Null-20"]
    def splits(group):
        return sum(r["n_splits_accepted"] for r in group)

    gains = sum(r["u_cov"] > r["prior"]["u_cov"] for r in rows)
    declines = sum(r["u_cov"] < r["prior"]["u_cov"] for r in rows)
    lower_cvr = sum(r["cvr"] < r["prior"]["cvr"] for r in rows)
    lower_null = sum(r["cvr"] < r["prior"]["cvr"] for r in null)
    lines = [
        "# SCAP-HetKG R2 Now local development smoke", "",
        f"{len(rows)} single-threaded runs, {sum(r['total_evals'] for r in rows):,} online calls, "
        f"{elapsed:.2f} s end to end. Operational evaluation used the runner’s paired 1,000-draw banks. "
        f"Accepted splits totalled {splits(null)} over {len(null)} null runs and {splits(other)} over "
        f"{len(other)} non-null runs.", "",
        f"Utility rose in {gains} pairs, fell in {declines} and tied in {len(rows)-gains-declines}. "
        f"CVR fell in {lower_cvr}/{len(rows)} pairs, including {lower_null}/{len(null)} null pairs.", "",
        "## Paired terminal outcomes", "",
        "Each entry gives R1 → R2 (R2 minus R1) for the same cell, route and seed in "
        f"the [R1 summary](../{PREVIOUS.name}/stage2a_results/stage2a_summary.json). "
        "HV is physical for ED and Microgrid. "
        "The other rows use the feasible HV ratio. Empty reports have CVR 1.", "",
        "| Cell / route and seed | U_cov | HV or HVr | CVR |",
        "|---|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(f"| {label(r)} | {paired(r, 'u_cov')} | {paired(r, 'hv_disp')} | {paired(r, 'cvr')} |")
    lines += ["", "## R2 mechanism observations", "",
              "Report size is n_rep. Repeat actions and calls exclude initialization and mandatory blocks. "
              "Funded repeats count comparison steps before KG. Singleton failures use terminal feasibility "
              "and one simulator visit across all blocks. Wall time excludes evaluation.", "",
              "| Cell / route and seed | n_rep | Splits | Repeat actions | Repeat calls | Funded repeats | "
              "KG compares | KG flips | Infeasible singletons | Mixture error | Wall s |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f"| {label(r)} | {r['n_reported']} | {r['n_splits_accepted']} | "
                     f"{r['n_optional_repeat_actions']} | {r['n_optional_repeat_calls']} | {r['n_funded_repeat']} | "
                     f"{r['n_kg_compares']} | {r['kg_flips']} | {r['infeasible_singletons']} | "
                     f"{r['mix_loss_identity_err']:.3e} | {r['wall_time_sec']:.3f} |")
    lines += ["", "## Paired quiet-quartile constraint variance", "",
              "After each trajectory, rank distinct sites by physical constraint variance then arrival ID. "
              "Take the first ⌈n/4⌉ and compare median absolute log variance ratios. "
              "Both fits share the R2 terminal blocks, partition, axes, clipping and 16-df site blend. "
              "The arithmetic fit uses the pooled root. C refits the residual coefficients on the same basis. "
              "A single leaf makes the two centers identical when the floor is inactive.", "",
              "| Cell / route and seed | Quiet / visited | Constraint leaves | Floor hits | Arithmetic | Harmonic | Reduction |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        if "quiet" in r:
            q, n, leaves, hits, old, new = r["quiet"]
            lines.append(f"| {label(r)} | {q}/{n} | {leaves} | {hits} | {old:.6f} | {new:.6f} | {reduction(old,new)} |")
    lines.append("")
    for name in HD:
        sample = [r["quiet"] for r in rows if r["problem"] == name and r["method"] == "SCAP-A"]
        old, new = (median(q[j] for q in sample) for j in (-2, -1))
        result = "met" if old and new <= .5 * old else "missed"
        lines.append(f"- {name}, A seeds 100 and 101, median {old:.6f} → {new:.6f}, "
                     f"reduction {reduction(old,new)}. The 50% smoke target was {result}.")
    lines += ["", "## Scope", "",
              "The pinned R1 summary supplies per-seed utility, raw and displayed HV, and CVR. "
              "It gives only cell means for splits and report size. The variance comparison changes the center "
              "on the same R2 archives. The five-seed mechanism test on archived R1 states and the "
              "200-run pilot remain separate.", ""]
    return "\n".join(lines)


def smoke():
    start = perf_counter()
    ref = json.loads(REFERENCE.read_bytes())
    items = {i["item_key"]: i for i in pilot.build_stage2a_r2_items()}
    rows = []
    with threadpool_limits(limits=1):
        for name, budget, cases in PANEL:
            for route, seed in cases:
                item = items[f"{name}|B{budget}|SCAP-{route}|s{seed}"]
                rows.append(trajectory(item, ref))
    elapsed = perf_counter() - start
    path = HERE / "r2_local_smoke_report.md"
    path.write_text(report_text(rows, elapsed), encoding="utf-8")
    print(f"Local smoke: {len(rows)} runs in {elapsed:.2f}s, report {path}")
    assert elapsed < 300, "Five-minute smoke target exceeded"


if __name__ == "__main__":
    smoke()
