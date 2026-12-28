"""Warning-strict offline checks. All archives below are fixed, with no policy replay."""
import json
from itertools import combinations, product
import os
from pathlib import Path
import re
import shutil
import subprocess

import numpy as np
import pytest
from threadpoolctl import threadpool_limits

from s_hetmoo_v2.runner_v2 import _build_problem
from s_hetmoo_v3.fh_chv_kg import realized_utility
from s_hetmoo_v8.pareto_dp_v8 import solve_robust_pareto_all_deletions as legacy
from . import _coverage_dp_c as native
from . import offline_studies as studies
from . import structural_theorems as structural
from .coverage_dp import (
    evaluate_neutral_l2, evaluate_sharp_w, realized_utilities, solve_coverage_all_deletions,
    solve_coverage_cubic_ref, solve_neutral_l2,
)

HERE = Path(__file__).resolve().parent


@pytest.fixture(scope="module", autouse=True)
def one_thread():
    with threadpool_limits(1):
        yield


def test_729_assignments_and_mg_jump():
    result = structural.verify_theorem1()
    assert result["assignments"] == 729
    assert result["max_error"] <= 1.e-14
    assert abs(result["mg"]["bonus"] - .0055687104) < 1.e-14
    assert abs(result["jump"] - .075) < 1.e-14
    assert abs(result["weak_signal_limit"] + .0375) < 1.e-14


@pytest.mark.parametrize("beta", [1.e-6, 1.e-5, 1.e-4, .001, .01, .037, .25, .583, 1.])
def test_realized_edge_cases(beta):
    for points in ([], [[.2, .2]], [[.2, .2], [.7, .7]], [[1., .3], [.1, 1.1]],
                   [[.1, .4], [.2, .2], [.4, .1]],
                   [[.1, .3], [.2, .2], [.3, .1]],
                   [[.2, .4], [.4, .5], [.2, .4], [.2, 1.], [-.1, .75]]):
        f = np.asarray(points).reshape(-1, 2)
        for flags in product((False, True), repeat=len(f)):
            u = realized_utilities(f, flags, beta)
            assert abs(u.u_excl - realized_utility(f, flags, beta)) <= 1e-14
            assert abs(u.u_excl - (u.u_cov + u.redundancy_bonus)) <= 1e-14
            assert abs(u.h_all - u.h_pos - u.b_excl - u.b_ge2) <= 1e-14
    twins = realized_utilities([[.5, .5]] * 2, [False, False], beta)
    assert twins.b_excl == 0. and twins.b_ge2 == .25
    assert twins.u_excl == 0. and twins.u_cov == -(1-beta) / beta * .25
    singleton = realized_utilities([[.2, .2]], [False], beta)
    dominated = realized_utilities([[.2, .2], [.7, .7]], [False, False], beta)
    assert dominated.u_cov - singleton.u_cov == 0.
    assert dominated.u_cov == (dominated.h_pos - (1. - beta) * dominated.h_all) / beta


def test_sharp_fixed_negative_density_and_non_antichains():
    f = [[0., 0.], [.5, .5], [.5, .5], [1., -.1], [.75, .5]]
    p = [.5, .875, 1., 1., .1]
    assert evaluate_sharp_w(f, p, []) == 0.
    assert evaluate_sharp_w(f, p, [0]) == -1.
    assert evaluate_sharp_w(f, p, [1, 0, 3]) == -.625
    assert evaluate_sharp_w(f, p, range(5)) == -.5
    assert evaluate_sharp_w(f, p, [3, 4, 1, 2]) == .25


def test_neutral_ignores_out_of_reference_sites():
    assert evaluate_neutral_l2([[1.1, .2]], [1.], [0]) == 0.
    f = [[.1, 1.], [.2, .7], [.6, .3], [1.1, .2]]
    p = [1., .8, .9, 1.]
    assert evaluate_neutral_l2(f, p, [3, 2, 0, 1]) == evaluate_neutral_l2(f, p, [1, 2])


def test_both_ranking_curves():
    r = structural.verify_theorem2()
    fixed, weak = r["fixed_correlation"], r["vanishing_correlation"]
    assert [row["r"] for row in fixed] == [.005, .001, .0001, .00001, .000001]
    assert [row["r"] for row in weak] == [.01, .001, .0001]
    assert abs(fixed[-1]["relative_loss"] - .98739407176) < 1e-10
    assert abs(weak[-1]["relative_loss"] - .87399662596) < 1e-10
    assert weak[0]["relative_loss"] == 0. and weak[-1]["paid_loading"] == 1e-8


def test_clone_lipschitz_and_martingale():
    r = structural.verify_theorem3()
    assert r["trials"] == 1000
    assert max(r["max_clone_error"], r["max_lipschitz_excess"], -r["min_expected_gain"]) < 1e-12


def test_both_inside_outside_solvers_and_all_pairs_and_scaling():
    r = structural.verify_theorem4_and_scaling(quick=True)
    assert (r["archives"], r["reports"], r["deletions"]) == (2187, 73629, 13122)
    assert r["pair_archives"] == 50 and r["pair_queries"] > 0
    assert {(v["geometry"], v["m"]) for v in r["scaling"]} == set(
        product(("chain", "cloud"), (25, 50, 100, 200, 400, 600)))
    for row in r["scaling"]:
        assert row["l2_cubic_ms"] > 0 and row["l2_fast_ms"] > 0
        assert row["max_l2_deletion_error"] <= 1e-12
        if row["m"] < 600:
            assert row["w_ms"] > 0


@pytest.mark.parametrize("solve", [solve_coverage_cubic_ref, solve_coverage_all_deletions])
def test_original_ids_ties_and_ineligible_deletions(solve):
    assert solve([], []).value == 0.
    f = np.array([[.3, .9], [1., .2], [.2, .5], [.2, .5], [.7, .25], [.3, .5], [.4, 1.]])
    p = np.array([.749, 1., .8, .98, 1., .75, .95])
    sol = solve(f, p)
    assert list(sol.indices) == [3, 4]
    assert np.all(sol.deletion_values[[0, 1, 2, 5, 6]] == sol.value)
    for r in range(len(f)):
        keep = np.arange(len(p)) != r
        assert abs(sol.deletion_values[r] - solve(f[keep], p[keep]).value) <= 1e-14


def _two_witness_oracle(f, p, path, beta):
    result = 0.
    for pos, j in enumerate(path):
        right = f[path[pos+1], 0] if pos+1 < len(path) else 1.
        y = f[path[pos-1], 1] if pos else 1.
        overlap = max(p[j], p[path[pos-1]]) if pos else p[j]
        result += (right - f[j, 0]) * (
            (y - f[j, 1]) * (p[j] - (1-beta)) + (1-y) * (overlap - (1-beta))) / beta
    return result


def test_neutral_triples_against_all_strict_subsets():
    rng = np.random.default_rng(1740)
    for beta in (.17, .25, 1.):
        for _ in range(45):
            f = rng.integers(-1, 11, (8, 2)) / 10
            p = rng.uniform(1-1.1*beta, 1., len(f)).clip(0)
            ids = [i for i in f[:, 0].argsort() if p[i] >= 1-beta and max(f[i]) < 1.]
            values = {}
            for k in range(len(ids)+1):
                for path in combinations(ids, k):
                    if all(f[i, 0] < f[j, 0] and f[i, 1] > f[j, 1] for i, j in zip(path, path[1:])):
                        values[path] = _two_witness_oracle(f, p, path, beta)
            sol = solve_neutral_l2(f, p, beta)
            assert abs(sol.value - max(values.values())) < 1e-13
            assert abs(sol.value - values[tuple(sol.indices)]) < 1e-13
            assert abs(sol.value - evaluate_neutral_l2(f, p, sol.indices, beta)) < 1e-13


def _parity(f, p, beta):
    for batch, scalar in ((native.solve_batch_coverage_w, solve_coverage_all_deletions),
                          (native.solve_batch_neutral_l2, solve_neutral_l2)):
        actual = batch(f, p, beta)
        expected = [scalar(x, y, beta).value for x, y in zip(f, p)]
        assert actual.shape == (len(f),)
        np.testing.assert_allclose(actual, expected, atol=1e-13, rtol=0.)


@pytest.mark.parametrize("beta", [.15, .25, 1.])
def test_native_parity_random_dense_tied_and_degenerate(beta, capsys):
    compiler = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
    if compiler:
        assert native._load() is not None
    else:
        assert native._load() is None
    rng = np.random.default_rng(1772)
    for m in (0, 1, 9, 36):
        f = rng.uniform(-.1, 1.15, (15, m, 2))
        p = rng.uniform(max(0., .9-beta), 1., (15, m))
        f[0] = 1.
        f[1] = .1
        f[2:, :, :] = np.round(f[2:, :, :], 1)
        p[2] = 1-beta
        _parity(f, p, beta)
    _parity(np.empty((0, 6, 2)), np.empty((0, 6)), beta)
    x = np.arange(80)/80
    _parity(np.array([np.column_stack((x, x[::-1]))]), rng.uniform(1-beta, 1., (1, 80)), beta)
    with capsys.disabled():
        backend = f"native C active ({compiler})" if compiler else "Python fallback"
        print(f"\nSharp W and neutral L2 parity, beta={beta}, {backend}")


@pytest.mark.parametrize("beta", [np.float32(.15), np.float32(.25), np.float32(.17)],
                         ids=["float32-0.15", "float32-0.25", "float32-0.17"])
def test_float32_risk_singleton_parity(beta):
    f, p = [[0., 0.]], [1.]
    assert realized_utilities(f, [False], beta) == realized_utilities(f, [False], float(beta))
    assert solve_coverage_cubic_ref(f, p, beta).value == 1.
    for evaluate, solve, batch in (
        (evaluate_sharp_w, solve_coverage_all_deletions, native.solve_batch_coverage_w),
        (evaluate_neutral_l2, solve_neutral_l2, native.solve_batch_neutral_l2),
    ):
        value = solve(f, p, beta).value
        assert evaluate(f, p, [0], beta) == value == 1.
        assert batch([f], [p], beta)[0] == value


def test_invalid_risk():
    for beta in (0., -1., 1.1, np.nan, np.inf):
        with pytest.raises(ValueError, match="beta_risk"):
            solve_coverage_all_deletions([[0., 0.]], [1.], beta)
        with pytest.raises(ValueError, match="beta_risk"):
            native.solve_batch_coverage_w([[[0., 0.]]], [[1.]], beta)


def test_mg_paid_witness_and_ineligible_neighbors(monkeypatch):
    # MG fraction .25, paid IDs 207, 205, 128, 209, 210, 211.
    f = np.array([[[.9623343679287004, .8931300369692771], [.9627500158240795, .8929902115200599],
                   [.9702897458982905, .8855471090479503], [.9783864335864989, .8790362404675607],
                   [.9466343706763607, .8514926982995725], [.9436354907643685, .8502077367330825]]])
    p = np.array([[.8339059709643518, .8087696399668988, .8273485246400696,
                   .8350404183213576, .5452575132781142, .5413827344894392]])
    _parity(f, p, .25)
    assert abs(legacy(f[0], p[0]).lower - .00353611154085966) < 1e-14
    monkeypatch.setattr(native, "_load", lambda: None)
    _parity(f, p, .25)


def _snapshot(path, f, p, problem="Microgrid-BESS-24", i=1, **kwargs):
    sol = legacy(f, p)
    np.savez(path, problem=problem, seed=100, budget=800, fraction_idx=i,
             fraction=studies.FRACTIONS[i], spent=227, score=0., power=9, scrambles=16,
             n_paid=len(p), n_eligible=len(sol.eligible), lower=sol.lower, f=f, p=p,
             witness_ids=sol.indices, **kwargs)


def _small_menu(path):
    f = np.array([[.2, .5], [.6, .2]])
    p = np.array([.81, .76])
    _snapshot(path, f, p, site_ids=[0, 2, 3], chosen=2, b=[1, 1, 2], n_actions=3,
              means=[f[0], [.1, .6], [.5, .15]], sds=np.full((3, 2), .1),
              admission=[.81, .86, .94], rho=[.5, .6, .2],
              objective_load=np.tile([[.01, 0.], [0., .01], [.005, .004], [.002, 0.]], (2, 1, 1)),
              noise=np.zeros((4, 2)), v=np.full((4, 2), .01),
              corr=[[1., .2], [.2, 1.], [.9, -.1], [.1, .3]])


@pytest.mark.parametrize("objective", ["neutral_l2", "sharp_w"])
def test_full_menu_heldout_tiles_and_repeats(tmp_path, objective):
    path, report = tmp_path / "snapshot.npz", tmp_path / "summary.json"
    _small_menu(path)
    s = studies._load_snapshot(path)
    for single in (False, True):
        f, p = studies._posterior(s, 0, studies._normals(s, 0, 1), single=single)
        assert np.all(p[:, s.n_paid] == 0.)
        assert np.allclose(f[:, 0], f[:, -1])
    args = ["--objective", objective, "--snapshot-file", str(path), "--power", "1"]
    merge = ["full-menu-merge", *args, "--shard-dir", str(tmp_path), "--out-json", str(report)]
    coupled, local = np.empty((16, 2, 3)), np.empty((16, 2, 3))
    for start, end in ((0, 8), (8, 16)):
        for first, last in ((0, 1), (1, 3)):
            tile = tmp_path / f"part_{first}_{start}.npz"
            studies.main(["full-menu-shard", *args, "--action-start", str(first),
                          "--action-end", str(last), "--scramble-start", str(start),
                          "--scramble-end", str(end), "--out-file", str(tile)])
            with np.load(tile) as data:
                coupled[start:end, :, first:last] = data["estimates"]
                local[start:end, :, first:last] = data["single_estimates"]
        if not start:
            with pytest.raises(ValueError, match="Missing coverage"):
                studies.main(merge)
    studies.main(merge)
    r = json.loads(report.read_text(encoding="utf-8"))
    assert r["objective"] == objective
    for j, level in enumerate(r["fractions"][0]["levels"]):
        a = coupled[:8, j].mean(0).argmax()
        b = local[:8, j].mean(0).argmax()
        assert level["heldout_challenger"]["action"] == a
        assert level["heldout_single_site"]["action"] == b
        for key, action in (("chosen", s.chosen), ("single_site", b)):
            raw = r["regret"][key]["levels"][j]["heldout"]
            loss = coupled[8:, j, a] - coupled[8:, j, action]
            positive = coupled[8:, j, a] * (coupled[:8, j, a].mean() > 0.)
            np.testing.assert_array_equal(raw["positive_gain"], positive)
            np.testing.assert_array_equal(raw["loss_" + key], loss)
            np.testing.assert_array_equal(raw["contrast_" + key], loss - .1*positive)
    shutil.copyfile(tile, tmp_path / "duplicate.npz")
    with pytest.raises(ValueError, match="Overlapping"):
        studies.main(merge)


def test_selection_and_evaluation_are_disjoint():
    draws = np.repeat([[4., 1., 2.], [-3., 2., 6.]], 8, axis=0)
    single = np.repeat([[1., 4., 2.], [7., 0., 1.]], 8, axis=0)
    menu = studies.SimpleNamespace(chosen=2, site_ids=np.arange(3), b=np.ones(3))
    row = studies._menu_level(menu, draws, single, 512)
    assert row["single_site"]["action"] == 0 and row["heldout_single_site"]["action"] == 1
    assert row["best"]["action"] == 2 and row["heldout_challenger"]["action"] == 0
    split = len(draws) // 2
    for key in ("best", "chosen", "single_site"):
        entry = row[key]
        a = entry["action"]
        assert entry["gain"] == pytest.approx(draws[:, a].mean())
        assert entry["single_gain"] == pytest.approx(single[:, a].mean())
    for key in ("heldout_challenger", "heldout_single_site"):
        entry = row[key]
        a = entry["action"]
        assert entry["selection_gain"] == pytest.approx(draws[:split, a].mean())
        assert entry["gain"] == entry["heldout_gain"] == pytest.approx(draws[split:, a].mean())
        assert entry["all_scramble_gain"] == pytest.approx(draws[:, a].mean())
        assert entry["selection_single_gain"] == pytest.approx(single[:split, a].mean())
        assert entry["single_gain"] == entry["heldout_single_gain"] == pytest.approx(single[split:, a].mean())
        assert entry["all_scramble_single_gain"] == pytest.approx(single[:, a].mean())
    assert np.all(row["heldout"]["loss_single_site"] == -5.)
    assert np.all(row["heldout"]["loss_chosen"] == -9.)


def test_mg_exclusions_locked_reports_and_raw_scrambles(tmp_path):
    path, out = tmp_path / "mg.npz", tmp_path / "mg.json"
    n = 212
    f, p = np.zeros((n, 2)), np.zeros(n)
    f[-2:], p[-2:] = [[.15, .55], [.1, .5]], [.78, .8]
    _snapshot(path, f, p, n_actions=2, site_ids=[226, 1755], chosen=1, b=[1, 2],
              means=[[.5, .1], [.6, .05]], sds=np.zeros((2, 2)), admission=[.81, .95],
              rho=[0., 0.], v=np.zeros((1756, 2)), noise=np.zeros((1756, 2)),
              corr=np.zeros((1756, n)), objective_load=np.zeros((2, 1756, n)))
    studies.attribution_mg(path, out, scrambles=4, power=1)
    record = json.loads(out.read_text(encoding="utf-8"))
    assert record["seed_tag"] == 99
    after_f, after_p = np.vstack((f[-2:], [.5, .1])), np.r_[p[-2:], .81]
    pre, post = legacy(f, p), legacy(after_f, after_p)
    locked = evaluate_neutral_l2(after_f, after_p, post.indices) - evaluate_neutral_l2(f, p, pre.indices)
    pair = post.lower - max(pre.lower, legacy(after_f[[0, 2]], after_p[[0, 2]]).lower)
    cluster = post.lower - max(pre.lower, legacy(after_f[[2]], after_p[[2]]).lower)
    assert cluster > pair > 0
    for draws, level in zip((2, 4), record["levels"]):
        assert level["samples_per_scramble"] == draws
        raw = level["raw"]
        assert set(raw) == {f"{key}_{sid}" for key in ("leg", "neu", "w", "locked")
                            for sid in (226, 1755)} | {"pair_226", "cluster_226"}
        assert all(len(v) == 4 for v in raw.values())
        for key, expected in (("pair_226", pair), ("cluster_226", cluster), ("locked_226", locked)):
            np.testing.assert_allclose(raw[key], expected, rtol=0., atol=1e-14)


def test_fieller_inverts_paired_student():
    rng = np.random.default_rng(1741)
    denominator = rng.uniform(.1, .2, size=16)
    numerator = .7*denominator + rng.normal(0., .02, 16)
    endpoint = studies._ratio(numerator, denominator)["fieller_lcb95"]
    assert abs(studies._lcb(numerator - endpoint*denominator)) < 1e-14
    assert studies._ratio(numerator, -denominator)["fieller_lcb95"] is None


def test_dual_outcomes_exact_cvr_and_mismatch(tmp_path):
    out, csv_path = tmp_path / "out.json", tmp_path / "out.csv"
    path = tmp_path / "shard_0000.jsonl"
    runs = []
    problem = "ED-Staff-24"
    ref = np.asarray(_build_problem(problem).hv_ref)
    for seed, flags in ((100, [.05, .06]), (101, [.05, .06, .07])):
        f = np.array([[.6, .1], [.3, .3], [.3, .3]])[:len(flags)]
        u = realized_utility(f, np.array(flags) <= .05)
        runs.append(dict(problem=problem, budget=800, method="SHetKG", seed=seed,
                         recommended_x=[[k] for k in range(len(flags))], oos_f12=(f * ref).tolist(),
                         oos_viol_probs=flags, u_beta=float(u)))
    prob = _build_problem("Het-RZDT2")
    x = np.array([prob.x_lower, prob.x_upper])
    syn = realized_utility(prob.true_means(x)[:, :2] / prob.hv_ref, prob.is_truly_feasible(x))
    runs.append(dict(problem=prob.name, budget=800, method="SHetKG", seed=100,
                     recommended_x=x.tolist(), hv_ratio=.2, u_beta=float(syn)))
    path.write_text("\n".join(map(json.dumps, [*runs, runs[1]])), encoding="utf-8")
    result = studies.dual_utility_audit(tmp_path, "fh_dev", out, csv_path)
    assert result["n_runs"] == result["stored_u_beta_checked"] == 3
    assert result["duplicate_rows"] == 1
    assert result["cells"][0]["cvr_exact"] == "7/12"
    assert result["cells"][0]["b_ge2_positive_rate"] == .5
    assert len(csv_path.read_text(encoding="utf-8").splitlines()) == 3
    path.write_text(json.dumps(dict(runs[1], u_beta=runs[1]["u_beta"] + 1.1e-9)), encoding="utf-8")
    with pytest.raises(ValueError, match="u_beta mismatch"):
        studies.dual_utility_audit(tmp_path, "fh_dev", out, csv_path)


def test_wilcoxon_holm_and_flips():
    # Identical absolute ranks and one zero difference.
    assert studies._signed_rank(np.array([0., 1., 1., 1., -1.])) == 10/16
    groups = {}
    for k, method in enumerate(("SHetKG", *studies._EXTERNAL)):
        samples = {}
        for seed in range(200, 220):
            excl = 2. if not k else 1.
            cov = .5 if not k else (1. if k == 1 else .5)
            samples[seed] = (studies.SimpleNamespace(u_excl=excl, u_cov=cov),)
        groups["ED-Staff-24", 800, method] = samples
    rows = studies._contrasts(groups)
    assert len(rows) == 5 and rows[0]["sign_flip"]
    assert not rows[0]["significance_flip"] and rows[1]["significance_flip"]
    assert rows[0]["u_excl_holm"] == 5 * 2**-19


def test_dominated_sites_strictly_safer_than_eligible_dominators():
    f = np.array([[.1, .1], [.2, .3], [.3, .2]])
    p = np.array([.80, .79, .99])
    rows = studies._selectors(f, p)["selectors"]
    for name in ("w", "l2"):
        assert rows[name]["dominated_eligible"] == 2
        assert rows[name]["dominated_eligible_indices"] == [1, 2]
        assert rows[name]["dominated_safer"] == 1
        assert rows[name]["dominated_indices"] == [2]


def test_terminal_selector_audit_same_archive(tmp_path):
    f, p = np.array([[.1, .1], [.2, .2], [.05, .05]]), np.array([.76, 1., .74])
    for problem, i in product(studies.PROBLEMS, range(5)):
        _snapshot(tmp_path / f"{problem}_s100_frac{i}.npz", f, p, problem, i)
    r = studies.terminal_selector_audit(tmp_path, tmp_path / "terminal.json")
    assert len(r["snapshots"]) == 15
    for row in r["snapshots"]:
        for name in ("w", "l2"):
            entry = row["selectors"][name]
            assert entry["size"] == entry["dominated_safer"] == 1
            assert entry["wall_ms"] > 0 and row[name + "_gap"] > 0.
            assert abs(entry[name] - .64) < 1e-14
        assert list(row["selectors"]["mean_pareto"]["indices"]) == [0]


def test_lean_437_kernel():
    source = HERE / "lean" / "StructuralOR.lean"
    code = source.read_text(encoding="utf-8")
    assert not re.search(r"\b(sorry|admit|axiom)\b", code)
    assert re.findall(r"^import (.*)$", code, re.M) == ["Init"]
    if not shutil.which("lean"):
        pytest.skip("Lean is not installed")
    run = subprocess.run(["lean", str(source)], capture_output=True, text=True, encoding="utf-8",
                         env=dict(os.environ, ELAN_TOOLCHAIN="leanprover/lean4:v4.37.1"))
    output = run.stdout + run.stderr
    assert run.returncode == 0 and not re.search(r"warning|error|sorry", output, re.I), output
    for name in ("proposition1_pathwise_identity", "corollary1_redundancy_premium_and_jump",
                 "proposition3_lipschitz_and_martingale_voi", "proposition4_pair_forbidding_and_pivot_decomp"):
        assert name in output
    for deps in re.findall(r"\[([^\]]*)\]", output):
        assert set(deps.split(", ")) <= {"propext", "Quot.sound"}
