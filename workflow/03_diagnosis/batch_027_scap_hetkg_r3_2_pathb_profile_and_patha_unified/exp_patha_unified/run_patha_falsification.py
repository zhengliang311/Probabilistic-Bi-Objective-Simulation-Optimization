"""Round 27 A. Run locally after B with python -B run_patha_falsification.py."""
import os
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "exp_pathb_contq_profile"))
import round27 as R
from round27 import P, B, C, LABEL, json
from profile_report import profile, scorecard, contrasts, losses, provenance, table, verdict

os.environ["SCAP_ROOT"] = str(R.ROOT)
sys.path.insert(0, str(R.R26 / "attachments/SCAP_Round26_Evidence_extracted"))
import R26_PathA as A
from patha_observe import observe, smoke

ARM = "Path A"
SHA = "9a64440f4b222d1024f4e733a40c8ee019dbad7d3d1494faf9b2fb1a0a98c328"
RESULTS = HERE / "patha_unified_results.json"
REPORT = HERE / "patha_unified_report.md"
ED = R.tasks(ARM, (5,))
RZ = R.tasks(ARM, (1,))
A2 = R.controls_panel(ARM)


def preflight():
    original = C.configure
    C.configure = A.config
    try:
        iv = C.invariance(ARM)
    finally:
        C.configure = original
    assert iv["passed"] and len(iv["checks"]) == 7 and all(iv["checks"].values())
    print("Fixed-action NoCross 7/7", flush=True)
    checks = smoke(A)
    print("B=46 s100 smoke", checks, flush=True)
    return iv, checks


def run_one(task, unit):
    assert task in ED + RZ + A2
    r = A.config(ARM, task[2] == "NoSplit")
    return R.measured(task, unit, r, SHA, observe(r))


def decide(data, cell):
    rows = B.panel(data, ARM, cell)
    result = B.cell_summary(data, ARM, cell)
    if cell == 5:
        passed = mean(r["u_cov"] for r in rows) >= .17 and sum(r["pos_hv"] for r in rows) == 5
    else:
        passed = mean(r["hv_disp"] for r in rows) >= .960 and sum(r["dual"] for r in rows) >= 4
    result["screen_passed"] = passed
    result["counts"] = {k: sum(r[k] for r in rows) for k in (
        "decisions", "paid_first_actions", "fresh_first_actions", "full_depth_hits", "depth_calls",
        "zero_bound_fallbacks", "exact_count_ties", "menu_prices", "winning_count_ties",
        "switchable", "switches", "challenger_switchable", "challenger_switches")}
    data["summary"][LABEL[cell]] = result
    return passed


def finish(data, expected, status, profiles):
    assert R.identities(data["runs"]) == set(expected)
    data["runs"].sort(key=lambda r: expected.index(C.identity(r)))
    data["verdict"] = status
    text = report(data, profiles)
    REPORT.write_text(text, encoding="utf8")
    data["complete"] = True
    R.save(RESULTS, data)
    print(status, len(data["runs"]), "scored histories", flush=True)


def main():
    b = json.loads(R.B_RESULTS.read_bytes())
    assert b["complete"] and R.B_REPORT.is_file() and b["environment"] == R.environment()
    assert R.identities(b["runs"]) == set(R.controls_panel(P.ARM))
    assert A.P is P
    meta = R.metadata(ARM, A.sources, SHA)
    data = R.resume(RESULTS, meta, ED + RZ + A2)
    if "invariance" not in data:
        iv, checks = preflight()
        data.update(invariance=iv, smoke=checks, reference_hv={}, stage_a1a_executed=True,
                    stage_a1a_passed=None, stage_a1b_executed=False, stage_a1b_passed=None,
                    stage_a2_executed=False, stage_a2_passed=None)
        R.save(RESULTS, data)
    assert data["invariance"]["passed"] and data["smoke"]["rng_isolated"]
    done = R.identities(data["runs"])
    if done.intersection(RZ):
        assert set(ED) <= done and data["stage_a1a_passed"] and data["stage_a1b_executed"]
    if done.intersection(A2):
        assert set(RZ) <= done and data["stage_a1b_passed"] and data["stage_a2_executed"]
    profiles = {"Windows c64": b["summary"]["c64"], "ContQ": b["summary"]["profile"]}
    R.execute(RESULTS, data, ED, run_one)
    data["stage_a1a_passed"] = decide(data, 5)
    print("A1a", data["summary"]["ED"]["Full"], flush=True)
    if not data["stage_a1a_passed"]:
        assert not data["stage_a1b_executed"] and not data["stage_a2_executed"]
        return finish(data, ED, "STOP at A1a", profiles)

    if not data["stage_a1b_executed"]:
        data["reference_hv"].update(R.reference_hv((1,)))
        data["stage_a1b_executed"] = True
        R.save(RESULTS, data)
    R.execute(RESULTS, data, RZ, run_one)
    data["stage_a1b_passed"] = decide(data, 1)
    print("A1b", data["summary"]["RZDT2"]["Full"], flush=True)
    if not data["stage_a1b_passed"]:
        assert not data["stage_a2_executed"]
        return finish(data, ED + RZ, "STOP at A1b", profiles)

    if not data["stage_a2_executed"]:
        data["stage_a2_executed"] = True
        data["reference_hv"].update(b["reference_hv"])
        R.save(RESULTS, data)
    R.execute(RESULTS, data, A2, run_one)
    g = profile(data["runs"], ARM)
    g["global_checks"].update(ed_research=data["stage_a1a_passed"], loc=data["total_loc"] <= 1100)
    data["stage_a2_passed"] = g["passes"] == 6 and all(g["global_checks"].values())
    data["summary"]["profile"] = g
    status = "A2 local qualification " + verdict(data["stage_a2_passed"])
    finish(data, ED + RZ + A2, status, profiles)


def fraction(a, b):
    return f"{a}/{b} ({a/b:.2%})" if b else "0/0"


def report(data, profiles):
    summary, rows = data["summary"], data["runs"]
    ed = summary["ED"]["Full"]
    ran_rz, ran_a2 = data["stage_a1b_executed"], data["stage_a2_executed"]
    lines = ["# Protocol A · Untuned Path A falsification", "",
             f"**{data['verdict']}** after {len(rows)} scored histories. "
             "All comparisons used the unrounded five-seed means.", "",
             f"ED utility was {ed['u_cov']} with {ed['pos_hv']}/5 positive reports. "
             f"A1a (≥ .17 and 5/5) **{verdict(data['stage_a1a_passed'])}**. "
             f"Official ED cell (≥ .15 and 5/5) **{verdict(summary['ED']['pass'])}**."]
    if ran_rz:
        rz = summary["RZDT2"]["Full"]
        lines.extend(["", f"RZDT2 HVr was {rz['hv_disp']} against .960 with {rz['dual']}/5 dual reports "
                      f"against four required. A1b {verdict(data['stage_a1b_passed'])}."])
    if not ran_a2:
        skipped = "A2 was" if ran_rz else "A1b and A2 were"
        lines.extend(["", f"{skipped} withheld. Path A D_X and D_P are unmeasured."])
    lines.extend(["", "## Sequential screen", ""])
    cells = ["ED"] + (["RZDT2"] if ran_rz else [])
    screens = {ARM: summary, **{k: v["cells"] for k, v in profiles.items()}}
    table(lines, ["Cell", "Method", "Mean U", "HV or HVr", "Arch", "CVR", "Positive", "Dual", "G"],
          [[cell, tag, *(x[k] for k in ("u_cov", "hv_disp", "arch", "cvr", "pos_hv", "dual", "splits_G"))]
           for cell in cells for tag, z in screens.items()
           for x in [z[cell]["Full"]]])
    for cell in cells:
        z = summary[cell]["counts"]
        lines.extend([f"### {cell}", "",
                      f"Paid first actions numbered {z['paid_first_actions']} of {z['decisions']}. "
                      f"Full depth was selected in {fraction(z['full_depth_hits'], z['depth_calls'])} nominations, "
                      f"including {z['zero_bound_fallbacks']} with all lower bounds zero. "
                      f"Duplicate count vectors accounted for {fraction(z['exact_count_ties'], z['menu_prices'])} prices. "
                      f"The winning counts allowed another first action in {z['winning_count_ties']} decisions.", "",
                      f"Across menus with distinct first actions, {z['switches']}/{z['switchable']} choices differed "
                      f"from the greedy leader. The paid challenger won {z['challenger_switches']}/"
                      f"{z['challenger_switchable']} times when nominated with a distinct first action."])
        sample = [r for r in rows if LABEL[r["cell"]] == cell]
        table(lines, ["Seed", "U", "HV or HVr", "Arch", "CVR", "Size", "Pos", "Dual", "G", "Eligible",
                      "Unique", "Repeat calls", "Seconds"],
              [[r[k] for k in ("seed", "u_cov", "hv_disp", "arch", "cvr", "size", "pos_hv", "dual",
                               "splits_G", "eligible", "unique", "repeat_calls", "wall_sec")] for r in sample])
        primary = "u_cov" if cell == "ED" else "hv_disp"
        lo, hi = min(sample, key=lambda r: r[primary]), max(sample, key=lambda r: r[primary])
        lines.append(f"The lowest {'U' if cell == 'ED' else 'HVr'} was {lo[primary]} on seed {lo['seed']} "
                     f"and the highest was {hi[primary]} on seed {hi['seed']}.")
        if cell == "ED":
            for r in sample:
                if not r["pos_hv"]:
                    lines.append(f"Seed {r['seed']} had zero feasible HV. Its {r['eligible']} eligible "
                                 f"sites yielded a report of size {r['size']} with CVR {r['cvr']}. "
                                 f"The highest terminal probability was {r['max_p']}.")
        else:
            table(lines, ["Seed", "Origin p", "Origin calls", "Reported"],
                  [[r["seed"], r["origin_p"], r["origin_n"], r["origin_reported"]] for r in sample])
    if ran_a2:
        panels = {ARM: summary["profile"], **profiles}
        scorecard(lines, panels)
        contrasts(lines, panels)
    lines.extend(["", "## Allocation by run", "",
                  "Full depth includes the single-pair case. Ties count prices beyond the first occurrence of "
                  "each exact allocation vector within a menu. Paid and fresh count executed discretionary blocks."])
    table(lines, ["Cell", "Mode", "Seed", "Paid", "Fresh", "Full depth / calls", "Zero bound", "Ties / prices",
                  "Switch / possible", "Challenger / possible"],
          [[LABEL[r["cell"]], r["mode"], r["seed"], r["paid_first_actions"], r["fresh_first_actions"],
            fraction(r["full_depth_hits"], r["depth_calls"]), r["zero_bound_fallbacks"],
            fraction(r["exact_count_ties"], r["menu_prices"]), fraction(r["switches"], r["switchable"]),
            fraction(r["challenger_switches"], r["challenger_switchable"])] for r in rows])
    losses(lines, data)
    iv, s = data["invariance"], data["smoke"]
    lines.extend(["## Preflight", "",
                  f"Fixed-action NoCross passed {sum(iv['checks'].values())}/7 checks with pair spreads 11 and 15. "
                  f"All {s['completions']} completions spent exactly H calls at B = 46, RZDT2 seed 100. "
                  f"The maximum anchor error was {s['max_anchor_error']} over {s['anchor_checks']} checks "
                  f"(< 1e-12). The minimum of {s['centered_draws']} centered scores was {s['min_centered_score']} "
                  f"(≥ −1e-10). All {s['draw_blocks']} antithetic blocks matched an independent copy of "
                  "the spawned child stream. Comparison left the parent RNG unchanged.", ""])
    provenance(lines, data)
    return "\n".join(lines)


if __name__ == "__main__":
    main()
