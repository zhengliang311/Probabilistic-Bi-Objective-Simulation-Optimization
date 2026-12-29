"""Shared local execution and terminal measurement for the two registered panels."""
import os
import sys

sys.dont_write_bytecode = True
THREADS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
for key in (*THREADS, "PYTHONDONTWRITEBYTECODE"):
    os.environ[key] = "1"
if not __debug__:
    raise RuntimeError("Assertions are required. Run with python -B.")

import json
import platform
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
R26 = HERE.parents[1] / "batch_026_scap_hetkg_r3_2_equal_budget_continuation"
sys.path.insert(0, str(R26 / "exp_cont"))
import run_part2_contq as P
from run_part2_contq import B, C, HD, HET, CELLS, LABEL, SEEDS, np, scipy

assert SEEDS == tuple(range(100, 105)) and HD == (2, 3) and HET == (0, 2, 3)
B_RESULTS = HERE / "pathb_contq_profile_results.json"
B_REPORT = HERE / "pathb_contq_profile_report.md"
B_SHA = "5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909"


def environment():
    return dict(platform=sys.platform, python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__, workers=5,
                threads={k: os.environ[k] for k in THREADS}, bytecode=not sys.dont_write_bytecode)


def metadata(arm, sources, expected):
    loc, digest = P.manifest(sources())
    total = sum(loc.values())
    print(arm, total, digest, environment(), flush=True)
    assert total == 1100 and digest == expected
    return dict(arm=arm, loc=loc, total_loc=total, manifest_sha256=digest, environment=environment())


def tasks(arm, cells, mode="Full"):
    return [(arm, c, mode, s) for c in cells for s in SEEDS]


def controls_panel(arm):
    return (tasks(arm, (0, 2, 3, 4)) + tasks(arm, HET, "NoCross")
            + tasks(arm, HD, "NoSplit"))


def identities(rows):
    keys = set(map(C.identity, rows))
    assert len(keys) == len(rows)
    return keys


def references():
    raw = P.RESULTS.read_bytes()
    saved = json.loads(raw)
    assert saved["environment"] == environment() and sys.platform == "win32"
    assert saved["arm"] == P.ARM and saved["total_loc"] == 1100 and saved["manifest_sha256"] == B_SHA
    assert saved["part2_passed"] is False and saved["part3_executed"] is False
    assert identities(saved["runs"]) == set(tasks(P.ARM, (5, 1)))
    ref = json.loads(P.ref.OUTPUT.read_bytes())
    a = P.ref.ARM
    assert identities(ref["runs"]) == set(tasks(a, (5, 1)) + controls_panel(a))
    return raw, saved, ref


def reference_hv(cells):
    suite = B.build_synthetic_suite()
    return {str(c): suite[CELLS[c][0]].reference_front()[2] for c in cells}


def save(path, data):
    tmp = path.with_suffix(".json.tmp")
    # Keep ordered action arrays compact, even when checkpointing after each row.
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, default=lambda v: v.tolist(),
                      separators=(",", ":"))
    tmp.write_text(text + "\n", encoding="utf8")
    tmp.replace(path)


def resume(path, meta, allowed):
    if not path.exists():
        return dict(**meta, runs=[], summary={}, complete=False)
    data = json.loads(path.read_bytes())
    assert all(data[k] == v for k, v in meta.items())
    assert identities(data["runs"]) <= set(allowed)
    for row in data["runs"]:
        assert row["environment"] == meta["environment"] and row["manifest_sha256"] == meta["manifest_sha256"]
    return data


def execute(path, data, work, worker):
    done = identities(data["runs"])
    todo = [t for t in work if t not in done]
    if not todo:
        return
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = {pool.submit(worker, t, data["reference_hv"].get(str(t[1]))): t for t in todo}
        for job in as_completed(jobs):
            row = job.result()
            assert C.identity(row) == jobs[job]
            assert row["environment"] == data["environment"] and row["manifest_sha256"] == data["manifest_sha256"]
            data["runs"].append(row)
            save(path, data)
            print(len(data["runs"]), *jobs[job], "U", row["u_cov"], "HV", row["hv_disp"],
                  "seconds", round(row["wall_sec"], 2), flush=True)


def coverage(cell, sites, p, selected, unit):
    """Truth is evaluated after the last decision. Use the benchmark's own reference_front."""
    prob = B.build_synthetic_suite()[CELLS[cell][0]]
    X = np.asarray(sites, dtype=int)
    ok = prob.is_truly_feasible(X)
    F = prob.true_means(X)[:, :2]
    eligible = p >= .75
    chosen = np.array([x in selected for x in sites], bool)
    assert chosen.sum() == len(selected) and np.all(eligible[chosen])

    def hv(mask):
        return B.compute_hv_2d(F[mask], prob.hv_ref) / unit

    d, e, s = hv(ok), hv(ok & eligible), hv(ok & chosen)
    losses = [1-d, d-e, e-s]
    assert min(losses[1:]) >= -1e-12 and abs(sum(losses)-(1-s)) < 1e-12
    return dict(reference_hv=unit, H_D=d, H_E=e, H_S=s, discovery_loss=1-d,
                eligibility_loss=d-e, selection_loss=e-s, total_loss=1-s)


def measured(task, unit, r, digest, telemetry):
    """Delegate the unchanged optimizer and Gate A scoring to the original Round 24 evaluator."""
    arm, cell, mode, seed = task
    original = r["optimize"]
    result = {}

    def record(*args):
        out = original(*args)
        result.update(out)
        return out

    r["optimize"] = record
    config = C.configure
    C.configure = lambda arm, unsplit=False: r
    try:
        row = C.run(task)
    finally:
        C.configure = config
    actions = result["actions"]
    path = [(tuple(a["x"]), int(a["cost"])) for a in actions]
    encoded = json.dumps(path, separators=(",", ":")).encode("ascii")
    row.update(environment=environment(), manifest_sha256=digest,
               action_seq_sha256=sha256(encoded).hexdigest())
    if cell in HET:
        row["action_path"] = json.loads(encoded)
    if cell in B.BANKS:
        row["oos_seed"] = B.BANKS[cell][2] + seed
    optional = [a for a in actions if a["kind"] in ("open", "repeat")]
    assert len(optional) == row["plans"] and all("kg" in a for a in optional)
    paid = sum(a["kind"] == "repeat" for a in optional)
    if arm == P.ARM:
        flips = [a for a in optional if a["cont_flip"]]
        assert all(a["kind"] == "repeat" and a["cost"] == 2 for a in flips)
        telemetry.update(decisions=len(optional), paid_first_actions=paid,
                         fresh_first_actions=len(optional)-paid, cont_flips=len(flips),
                         cont_checked=sum(a["cont_delta"] is not None for a in optional),
                         cont_degen=sum(a["cont_degen"] for a in optional))
    assert telemetry["decisions"] == len(optional) and telemetry["paid_first_actions"] == paid
    assert telemetry["fresh_first_actions"] == len(optional)-paid
    row.update(telemetry)
    sites = list(dict.fromkeys(x for x, cost in path))
    p = result["report_inputs"][-1][1]
    assert len(sites) == row["unique"] == len(p)
    assert all(sites[a["site"]] == tuple(a["x"]) for a in actions)
    selected = set(map(tuple, result["recommended_x"]))
    row.update(eligible=int((p >= .75).sum()), max_p=float(p.max()))
    if cell not in B.BANKS:
        loss = coverage(cell, sites, p, selected, unit)
        assert abs(row["hv_raw"]/unit - loss["H_S"]) < 1e-12
        row["coverage_loss"] = loss
    if cell == 1:
        origin = (0,)*len(sites[0])
        row.update(origin_p=float(p[sites.index(origin)]) if origin in sites else None,
                   origin_n=sum(cost for x, cost in path if x == origin),
                   origin_reported=origin in selected)
    return row
