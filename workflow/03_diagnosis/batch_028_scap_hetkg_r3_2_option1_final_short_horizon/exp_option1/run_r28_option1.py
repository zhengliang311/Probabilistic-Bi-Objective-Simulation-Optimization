"""Round 28 local freeze. Only --preflight-only is output-free.

R28_Option1.py is the verbatim Round 27 evidence file. The registered
evaluator, controls and paired summaries come from the same checkout.
"""
import argparse
import json
import os
import platform
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
from statistics import mean

if not __debug__:
    raise RuntimeError("Run with assertions enabled (python -B).")
HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
os.environ["SCAP_ROOT"] = str(REPO_ROOT)
sys.dont_write_bytecode = True
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
            "NUMEXPR_NUM_THREADS", "PYTHONDONTWRITEBYTECODE"):
    os.environ[key] = "1"

import R28_Option1
R27 = HERE.parents[1] / "batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified"
sys.path.insert(0, str(R27 / "exp_pathb_contq_profile"))
import round27 as R
import profile_report as reports
from round27 import B, C, P, CELLS, LABEL, SEEDS, np

ARM = "R28_Option1"
MANIFEST = "fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b"
ENV = dict(R.environment(), manifest_sha256=MANIFEST,
           runner_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
RESULTS = HERE / "r28_option1_results.json"
REPORT = HERE / "r28_option1_report.md"
STAGE1 = R.tasks(ARM, (5,))
STAGE2 = R.tasks(ARM, (1,))
STAGE3 = R.controls_panel(ARM)
ALL = STAGE1 + STAGE2 + STAGE3
assert len(set(ALL)) == 55 and len(STAGE3) == 45 and P is R28_Option1.P
assert tuple(b for _, b in CELLS) == (800, 300, 500, 500, 800, 300)
EPS = 1e-12


def nomination(opt, first, X, H, base, inside):
    """Recover the paid nominee and its membership in the original menu."""
    ids = np.flatnonzero(opt.paid)
    if H < 2 or not len(ids):
        return None, False
    u = opt.p[ids]
    win = inside(opt.f[ids], np.maximum(u, np.eye(len(u))))
    prize = np.where(opt.selected[ids], 0., u * (win - base))
    j = min(range(len(ids)), key=lambda j: (-prize[j], tuple(X[ids[j]])))
    if prize[j] <= EPS:
        return None, False
    label = int(opt.m + ids[j])
    ordinary = {first}
    for offset, gains in opt.nominees:
        for paid in (False, True):
            subset = np.flatnonzero(opt.paid == paid)
            if len(subset):
                i = min(subset, key=lambda i: (-gains[i], tuple(X[i])))
                ordinary.add(int(i + offset))
    return label, label not in ordinary


def observe(r, budget):
    """Observe a private configuration. Each original method runs exactly once."""
    policy = r["Policy"]
    scope = policy.choose.__globals__
    plan = scope["Plan"]
    kg, compare, choose = plan.kg, plan.compare, policy.choose
    menus, priced = [], []

    def price(self, seq, normals, base):
        priced.append((int(seq[0]), len(seq)))
        return kg(self, seq, normals, base)

    def decision(self, greedy, rng, base, X, H):
        priced.clear()
        result = compare(self, greedy, rng, base, X, H)
        action, scores, _ = result
        m, first = self.m, greedy[0]
        label, novel = nomination(self, first, X, H, base, scope["inside"])
        order = [h for h, k in priced]
        assert order == sorted(set(order), key=lambda h: (tuple(X[h % m]), 1 + h//m))
        entries, positive = [], []
        for index, ((h, k), score) in enumerate(zip(priced, scores, strict=True)):
            i, cost = h % m, 1 + h//m
            paid = bool(self.paid[i])
            depth = min(2, H//cost)
            # In the frozen compare(), only A_i > 1e-12 can shorten a fresh price.
            if k != depth:
                assert not paid and depth == 2 and k == 1
                positive.append(index)
            entries.append([X[i].tolist(), cost, paid, k, score])

        def winner(indices):
            best = max(indices, key=scores.__getitem__)
            return order.index(first) if scores[best] < EPS else best

        chosen = winner(range(len(order)))
        assert order[chosen] == action[0]
        nominee = order.index(label) if label is not None else None
        other = winner(i for i in range(len(order)) if i != nominee) if novel else chosen
        menus.append(dict(H=H, entries=entries, greedy=order.index(first), chosen=chosen,
                          fallback=max(scores) < EPS, paid_label=nominee, novel=novel,
                          without_label=other, flip=chosen != other, pos_access=positive))
        return result

    def selected(self, archive, *args):
        before = len(menus)
        result = choose(self, archive, *args)
        x, cost, diag = result
        assert len(menus) == before + 1
        menu = menus[-1]
        menu["step"] = int(archive.n.sum())
        entry = menu["entries"][menu["chosen"]]
        assert entry[:3] == [x.tolist(), cost, tuple(x) in archive.index]
        assert [e[4] for e in menu["entries"]] == diag["kg"]
        return result

    terminal, report = {}, r["report"]

    def record(a, model, var, event):
        if a.n.sum() == budget:
            terminal.update(splits=[len(t) for t in var.trees],
                            slope_counts=[len(ch.theta)-len(ch.labels) for ch in var.channels])
        return report(a, model, var, event)

    plan.kg, plan.compare, policy.choose, r["report"] = price, decision, selected, record
    return menus, terminal


def decision_totals(menus, actions):
    optional = [a for a in actions if a["kind"] in ("open", "repeat")]
    counts = Counter()
    for q, a in zip(menus, optional, strict=True):
        x, cost, paid, k, _ = q["entries"][q["chosen"]]
        assert (q["step"], x, cost, paid) == (a["step"], a["x"], a["cost"], a["kind"] == "repeat")
        counts[f"chosen_k{k}"] += 1
        counts[f"chosen_{'paid' if paid else 'fresh'}{cost}"] += 1
    sizes = [len(q["entries"]) for q in menus]
    assert len(menus) == counts["chosen_k1"] + counts["chosen_k2"] > 0
    assert len(menus) == sum(counts[f"chosen_{kind}{r}"] for kind in ("paid", "fresh") for r in (1, 2))
    nominated = sum(q["paid_label"] is not None for q in menus)
    novel = sum(q["novel"] for q in menus)
    chosen = sum(q["chosen"] == q["paid_label"] for q in menus)
    flips = sum(q["flip"] for q in menus)
    assert flips <= chosen <= nominated and flips <= novel <= nominated
    return dict(decisions=len(menus), fallback=sum(q["fallback"] for q in menus),
                menu_prices_total=sum(sizes), menu_min=min(sizes), menu_max=max(sizes), menu_mean=mean(sizes),
                paid_label_nominated=nominated, paid_label_novel=novel, paid_label_duplicate=nominated-novel,
                paid_label_chosen=chosen, paid_label_counterfactual_flips=flips,
                pos_access_fresh_entries=sum(len(q["pos_access"]) for q in menus),
                pos_access_fresh_menus=sum(bool(q["pos_access"]) for q in menus),
                pos_access_fresh_chosen=sum(q["chosen"] in q["pos_access"] for q in menus),
                chosen_k1=counts["chosen_k1"], chosen_k2=counts["chosen_k2"],
                chosen_fresh1=counts["chosen_fresh1"], chosen_fresh2=counts["chosen_fresh2"],
                chosen_paid1=counts["chosen_paid1"], chosen_paid2=counts["chosen_paid2"],
                repeat_calls=counts["chosen_paid1"] + 2*counts["chosen_paid2"],
                fresh_pairs=counts["chosen_fresh2"], unique_sites=len({tuple(a["x"]) for a in actions}))


def path_and_hash(out):
    path = [[list(map(int, a["x"])), int(a["cost"])] for a in out["actions"]]
    assert sum(cost for x, cost in path) == out["total_evals"] == out["budget"]
    return path, sha256(json.dumps(path, separators=(",", ":")).encode("ascii")).hexdigest()


def evaluate(cell, seed, prob, out):
    name, budget = CELLS[cell]
    historical = B.SUMMARY["cells"][f"{name}|B{budget}"]["methods"]["SCAP-C"]
    return B.evaluate(cell, seed, prob, out, historical)


def preflight():
    loc, digest = P.manifest(R28_Option1.sources())
    assert sum(loc.values()) == 1096 <= 1100 and digest == MANIFEST
    tests = R28_Option1.checks()
    assert tests["manifest"] == digest and tests["files"] == loc and tests["total"] == 1096
    assert tests["synthetic_menu_fixtures"] == 18 and tests["synthetic_full_comparisons"] == 130
    assert tests["unselected_zero_error"] == 0.0 and tests["benchmark_trajectories"] == 0
    original = C.configure
    try:
        C.configure = lambda arm, unsplit=False: R28_Option1.configure(unsplit)
        iv = C.invariance(ARM)
    finally:
        C.configure = original
    assert iv["passed"] and sum(iv["checks"].values()) == len(iv["checks"]) == 7

    def smoke(r):
        prob = B.build_synthetic_suite()[CELLS[1][0]]
        out = r["optimize"](r["BlackBoxProblem"](prob), 46, "SCAP-C", 100)
        assert out["total_evals"] == 46
        path, digest = path_and_hash(out)
        return out, path, digest, evaluate(1, 100, prob, out)["u_cov"]

    raw, path0, hash0, u0 = smoke(R28_Option1.configure())
    r = R28_Option1.configure()
    menus, terminal = observe(r, 46)
    out, path, digest1, u = smoke(r)
    assert path == path0 and digest1 == hash0 and u == u0
    assert sum(terminal["splits"]) == out["n_splits_accepted"]
    audit = decision_totals(menus, out["actions"])
    assert audit["unique_sites"] == out["n_unique"] == raw["n_unique"]
    return dict(manifest=digest, total_loc=sum(loc.values()), environment=ENV, checks=tests,
                nocross=iv, benchmark_trajectories=0,
                smoke=dict(cell=CELLS[1][0], seed=100, budget=46, total_evals=out["total_evals"],
                           raw_action_hash=hash0, observer_action_hash=digest1,
                           raw_u_cov=u0, observer_u_cov=u, audit=audit))


def synthetic_details(row, prob, out, unit):
    cell = row["cell"]
    sites = list(dict.fromkeys(tuple(x) for x, _ in row["action_path"]))
    p = out["report_inputs"][-1][1]
    selected = set(map(tuple, out["recommended_x"]))
    assert len(p) == len(sites) == row["unique_sites"]
    assert all(sites[a["site"]] == tuple(a["x"]) for a in out["actions"])
    loss = R.coverage(cell, sites, p, selected, unit)
    assert abs(row["hv_raw"]/unit - loss["H_S"]) < EPS
    row.update(coverage_loss=loss, eligible=int((p >= .75).sum()), gate_a_divisor=reports.gate_unit(cell))
    if cell == 1:
        X = np.asarray(out["recommended_x"], int).reshape(-1, prob.dim)
        F = prob.true_means(X)[prob.is_truly_feasible(X), :2]
        left = F[:, 0] < .5
        row["left_hv_gain"] = row["hv_raw"] - B.compute_hv_2d(F[~left], prob.hv_ref)
        row["right_hv_gain"] = row["hv_raw"] - B.compute_hv_2d(F[left], prob.hv_ref)
        assert row["dual"] == (min(row["left_hv_gain"], row["right_hv_gain"]) > 0)


def microgrid_components(row, prob, out):
    """Extend the terminal CRN bank to the sampled archive for D_X only."""
    sites = list(dict.fromkeys(tuple(x) for x, _ in row["action_path"]))
    F, violations, _ = prob.evaluate_oos(np.asarray(sites), n_oos=1000, seed=row["oos_seed"])
    ok = violations <= prob.alpha + 1e-9
    selected = set(map(tuple, out["recommended_x"]))
    reported = ok & np.array([x in selected for x in sites])
    assert abs(B.compute_hv_2d(F[reported], prob.hv_ref) - row["hv_raw"]) < EPS
    area = np.prod(prob.hv_ref)
    row["discovered"] = B.compute_hv_2d(F[ok], prob.hv_ref) / area
    row["omission"] = row["discovered"] - row["hv_raw"] / area


def run_one(task, unit):
    assert task in ALL
    arm, cell, mode, seed = task
    name, budget = CELLS[cell]
    if cell in B.BANKS:
        factory, det, bank = B.BANKS[cell]
        prob = factory()
    else:
        prob, det = B.build_synthetic_suite()[name], None
    r = R28_Option1.configure(unsplit=mode == "NoSplit")
    menus, terminal = observe(r, budget)
    method = "SCAP-C-NoCrossSiteVar" if mode == "NoCross" else "SCAP-C"
    out = r["optimize"](r["BlackBoxProblem"](prob, det), budget, method, seed)
    actions = out["actions"]
    path, digest = path_and_hash(out)
    audit = decision_totals(menus, actions)
    assert out["total_evals"] == budget and audit["unique_sites"] == out["n_unique"]
    assert sum(terminal["splits"]) == out["n_splits_accepted"]
    if mode == "NoSplit":
        assert out["n_splits_accepted"] == out["pending_splits"] == 0
    drift = [a["other_variance_l1"] for a in actions if "other_variance_l1" in a]
    assert len(drift) == audit["chosen_paid2"] + audit["fresh_pairs"]
    gaps = [a["conv_gap"] for a in actions if "conv_gap" in a]
    assert len(gaps) == audit["decisions"] and min(gaps) >= -1e-10

    row = dict(arm=arm, cell=cell, mode=mode, seed=seed, problem=name, budget=budget,
               environment=ENV, manifest_sha256=MANIFEST, action_seq_sha256=digest, action_path=path,
               **evaluate(cell, seed, prob, out), **terminal, **audit, menus=menus,
               splits_G=terminal["splits"][2], cross=out["cross_site_var_updates"],
               pair_checks=len(drift), nonzero_drift=sum(d != 0 for d in drift),
               max_other_variance_l1=max(drift, default=0.), unique=out["n_unique"],
               pairs=out["n_fresh_pairs"], kg_flips=out["kg_flips"], min_gap=min(gaps),
               blocks=dict(Counter(a["kind"] + str(a["cost"]) for a in actions)),
               wall_sec=out["wall_time_sec"])
    if cell in B.BANKS:
        row.update(oos_seed=bank + seed, oos_draws_per_site=1000)
        if cell == 0:
            microgrid_components(row, prob, out)
    else:
        synthetic_details(row, prob, out, unit)
    return row


def atomic_write(path, text):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text + "\n", encoding="utf8")
    os.replace(tmp, path)


def compact(data):
    return json.dumps(data, allow_nan=False, default=lambda x: x.tolist(), separators=(",", ":"))


def execute(data, work):
    done = R.identities(data["runs"])
    todo = [t for t in work if t not in done]
    if not todo:
        return
    units = data["reference_hv"]
    needed = sorted({c for _, c, _, _ in todo if c not in B.BANKS and str(c) not in units})
    if needed:
        units.update(R.reference_hv(needed))
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = {pool.submit(run_one, t, units.get(str(t[1]))): t for t in todo}
        errors = []
        for future in as_completed(jobs):
            # Drain successful siblings before propagating a failed job to the driver.
            if future.cancelled():
                continue
            if (error := future.exception()) is not None:
                error.add_note(f"Task {jobs[future]}")
                errors.append(error)
                for pending in jobs:
                    pending.cancel()
                continue
            row = future.result()
            assert C.identity(row) == jobs[future] and row["environment"] == ENV
            data["runs"].append(row)
            atomic_write(RESULTS, compact(data))
            print(len(data["runs"]), *jobs[future], row["u_cov"], row["hv_disp"], flush=True)
        if errors:
            raise BaseExceptionGroup("Incomplete stage", errors)


def screen(data, cell):
    rows = B.panel(data, ARM, cell)
    x = B.cell_summary(data, ARM, cell)["Full"]
    if cell == 5:
        data["ed_official_015"] = x["u_cov"] >= .150 and x["pos_hv"] == 5
        data["stage1_passed"] = x["u_cov"] >= .170 and x["pos_hv"] == 5
    else:
        data["stage2_passed"] = x["hv_disp"] >= .960 and x["dual"] >= 4
    x["paid_label_counterfactual_flips"] = sum(r["paid_label_counterfactual_flips"] for r in rows)
    data["summary"][LABEL[cell]] = x


def resumed(pre):
    meta = dict(arm=ARM, environment=ENV, manifest_sha256=MANIFEST, total_loc=pre["total_loc"],
                loc=pre["checks"]["files"], seeds=list(SEEDS))
    data = R.resume(RESULTS, meta, ALL)
    data.setdefault("reference_hv", {})
    data.setdefault("preflight", pre)
    done = R.identities(data["runs"])
    if done.intersection(STAGE2 + STAGE3):
        assert set(STAGE1) <= done
        screen(data, 5)
        assert data["stage1_passed"]
    if done.intersection(STAGE3):
        assert set(STAGE2) <= done
        screen(data, 1)
        assert data["stage2_passed"]
    return data


def compare_c64(data):
    baseline = json.loads(P.ref.OUTPUT.read_bytes())
    g = reports.profile(data["runs"], ARM)
    ref = reports.profile(baseline["runs"], P.ref.ARM, paths=False)
    g["global_checks"]["core_loc"] = data["total_loc"] <= 1100
    g["gate_a"] = g["passes"] == 6 and all(g["global_checks"].values())
    data["stage3_passed"] = g["gate_a"]

    # Store actual differences, not the signed contributions in C.summarize.
    components = {}
    for field in ("discovered", "omission", "charge"):
        vectors = [B.contrast(data, ARM, c, field) for c in R.HET]
        for c, vector in zip(R.HET, vectors):
            components.setdefault(LABEL[c], {})[field] = B.paired(vector)
        components.setdefault("pooled", {})[field] = B.paired([mean(v) for v in zip(*vectors)])
    for label, parts in components.items():
        d, o, q = (parts[k]["by_seed"] for k in ("discovered", "omission", "charge"))
        for a, b, c, u in zip(d, o, q, g["D_X"][label]["by_seed"], strict=True):
            assert abs(a - b - c - u) < EPS
    g["D_X_components"] = components

    deltas = {}
    for c, mode in dict.fromkeys((c, mode) for _, c, mode, _ in ALL):
        a, b = B.panel(data, ARM, c, mode), B.panel(baseline, P.ref.ARM, c, mode)
        deltas[f"{LABEL[c]}/{mode}"] = {
            k: B.paired([r[k] - s[k] for r, s in zip(a, b, strict=True)])
            for k in ("u_cov", "hv_disp", "arch", "cvr", "unique", "repeat_calls") if b[0][k] is not None}
    data["summary"].update(profile=g, c64=ref, delta_vs_c64=deltas,
                           c64_file=P.ref.OUTPUT.relative_to(REPO_ROOT).as_posix())


def report_text(data):
    s = data["summary"]
    ed, rz = s["ED"], s.get("RZDT2")
    verdict, table = P.verdict, P.table
    lines = ["# Round 28 · R28_Option1", "",
             f"**{data['outcome']}** · {len(data['runs'])} completed histories on seeds 100–104.", "",
             "## Sequential screens", "",
             f"ED-Staff-24 mean U {ed['u_cov']}, positive HV {ed['pos_hv']}/5. "
             f"Stage 1 (≥ 0.170 and 5/5) **{verdict(data['stage1_passed'])}**. "
             f"Official Gate A (≥ 0.150 and 5/5) **{verdict(data['ed_official_015'])}**.", ""]
    if rz:
        lines.extend([f"Het-RZDT2 mean HVr {rz['hv_disp']}, dual {rz['dual']}/5. "
                      f"Stage 2 (≥ 0.960 and ≥ 4/5) **{verdict(data['stage2_passed'])}**. "
                      "Each island gain is the raw feasible HV lost on removing that island."])
        table(lines, ["Seed", "HVr", "Arch", "Left gain", "Right gain", "Dual", "Deletion flips"],
              [[r["seed"], r["hv_disp"], r["arch"], r["left_hv_gain"], r["right_hv_gain"],
                r["dual"], r["paid_label_counterfactual_flips"]] for r in B.panel(data, ARM, 1)])
    if data["stage3_executed"]:
        g = s["profile"]
        panels = {ARM: g, "Windows c64": s["c64"]}
        lines.extend([f"Local Gate A **{verdict(g['gate_a'])}**, {g['passes']}/6 cells. "
                      f"Windows c64 passed {s['c64']['passes']}/6 cells. "
                      f"Reference file `{s['c64_file']}`.", ""])
        table(lines, ["Joint condition", "Result"], [[k, verdict(v)] for k, v in g["global_checks"].items()])
        reports.scorecard(lines, panels)
        reports.contrasts(lines, panels)
        lines.append("Microgrid uses the same 1,000-draw terminal bank for sampled and reported sites. "
                     "The c64 archive lacks Microgrid discovery and omission measurements.")
        table(lines, ["R28_Option1", "Δdiscovered", "Δomission", "Δcharge", "ΔU"],
              [[label, *(v[k]["mean"] for k in ("discovered", "omission", "charge")),
                g["D_X"][label]["mean"]] for label, v in g["D_X_components"].items()])
        lines.append("Mean paired differences from Windows c64 on all matched histories.")
        table(lines, ["Cell/mode", "ΔU", "ΔHV or HVr", "ΔArch", "ΔCVR", "Δsites", "Δrepeat calls"],
              [[label, *(v[k]["mean"] if k in v else None for k in
                         ("u_cov", "hv_disp", "arch", "cvr", "unique", "repeat_calls"))]
               for label, v in s["delta_vs_c64"].items()])
    rows = data["runs"]
    lines.extend(["## Outcomes and decision audit", "",
                  "Fresh pairs count two-call openings. Repeat calls include both calls of a paid pair. "
                  "The action sequences include scheduled blocks."])
    table(lines, ["Cell", "Mode", "Seed", "U", "HV or HVr", "Arch", "CVR", "Positive", "Size",
                  "Splits", "Sites", "Repeats", "Fresh pairs", "Seconds"],
          [[LABEL[r["cell"]], r["mode"], r["seed"], r["u_cov"], r["hv_disp"], r["arch"], r["cvr"],
            r["pos_hv"], r["size"], r["splits"], r["unique_sites"], r["repeat_calls"],
            r["fresh_pairs"], r["wall_sec"]] for r in rows])
    lines.append("Flips remove only a novel paid nominee, preserving all remaining prices, tie order "
                 "and greedy fallback. Access counts only fresh prices shortened from two blocks to one.")
    table(lines, ["Cell", "Mode", "Seed", "Decisions", "Fallback", "Prices", "Nominated", "Novel",
                  "Chosen", "Flips", "Access entries", "Menus", "Wins", "k1", "k2", "Fresh1", "Fresh2",
                  "Paid1", "Paid2"],
          [[LABEL[r["cell"]], r["mode"], r["seed"], *(r[k] for k in (
              "decisions", "fallback", "menu_prices_total", "paid_label_nominated", "paid_label_novel",
              "paid_label_chosen", "paid_label_counterfactual_flips", "pos_access_fresh_entries",
              "pos_access_fresh_menus", "pos_access_fresh_chosen", "chosen_k1", "chosen_k2",
              "chosen_fresh1", "chosen_fresh2", "chosen_paid1", "chosen_paid2"))] for r in rows])
    reports.losses(lines, data)
    lines.extend(["## Execution record", "",
                  "Menu entries store [integer design, cost, paid, depth, score] in tie order. "
                  "Menu indices start at zero. The action digest covers compact JSON [design, cost] pairs.",
                  f"Core {data['total_loc']}/1100 lines. Environment `{compact(ENV)}`."])
    return "\n".join(lines)


def finish(data, outcome):
    data["runs"].sort(key=C.identity)
    data.update(complete=True, outcome=outcome)
    atomic_write(RESULTS, compact(data))
    atomic_write(REPORT, report_text(data))
    print(outcome, flush=True)


def benchmark(pre):
    assert sys.platform == "win32" and platform.machine().lower() in ("amd64", "x86_64")
    assert platform.python_implementation() == "CPython"
    assert (ENV["python"], ENV["numpy"], ENV["scipy"]) == ("3.13.12", "2.4.3", "1.17.1")
    data = resumed(pre)
    if data["complete"]:
        if not REPORT.exists():
            atomic_write(REPORT, report_text(data))
        print(data["outcome"])
        return
    data.setdefault("stage2_executed", False)
    data.setdefault("stage3_executed", False)
    data.setdefault("stage2_passed", None)
    data.setdefault("stage3_passed", None)
    execute(data, STAGE1)
    screen(data, 5)
    if not data["stage1_passed"]:
        return finish(data, "STOP after Stage 1. Stages 2 and 3 withheld.")

    data["stage2_executed"] = True
    execute(data, STAGE2)
    screen(data, 1)
    if not data["stage2_passed"]:
        return finish(data, "STOP after Stage 2. Stage 3 withheld.")

    data["stage3_executed"] = True
    execute(data, STAGE3)
    compare_c64(data)
    finish(data, "Local pass" if data["stage3_passed"] else "STOP after Stage 3")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight-only", action="store_true", help="Verify the freeze and print JSON only.")
    args = parser.parse_args()
    pre = preflight()
    if args.preflight_only:
        print(compact(pre))
        return
    benchmark(pre)


if __name__ == "__main__":
    main()
