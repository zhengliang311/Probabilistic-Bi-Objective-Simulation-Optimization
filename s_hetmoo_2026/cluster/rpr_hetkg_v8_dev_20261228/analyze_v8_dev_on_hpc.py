"""Validate Stage A1 on the shared Slurm filesystem. A11 is the sole flagship."""

import argparse
from collections import defaultdict
from fractions import Fraction
import json
from math import fsum
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
from cluster.fh_hetkg_v7_2_dev_20261227 import analyze_v7_2_dev_on_hpc as history
from cluster.rpr_hetkg_v8_dev_20261228 import build_v8_stageA1_pilot as build
from s_hetmoo_v8 import runner_v8 as worker

PARENT, EXTERNAL = history.PARENT, tuple(history.EXTERNAL)
FROZEN = history.v72.frozen
COUNTS = ("support_failure_count", "admission_unresolved_count", "fit_nonconverged_count", "cache_rebuilds")
FACTORIAL = ("A00", "A10", "A01", "A11")


def _load_new(manifest, folder):
    panel = build.load_panel(manifest)
    if panel["phase"] != "stageA1":
        raise ValueError("A canary cannot certify Stage A1")
    rows, tags, errors = [], set(), []
    valid = 0
    for i in range(build.SHARDS):
        tag = worker.shard_tag(panel, i, build.SHARDS)
        tags.add(tag)
        try:
            part = worker.read_shard(panel, i, build.SHARDS, folder)
        except (OSError, KeyError, TypeError, ValueError, IndexError) as exc:
            errors.append(f"{tag} {exc}")
            continue
        valid += 1
        for r in part:
            del r["extra"]
            rows.append(r)
    errors.extend(f"Unexpected {p.name}" for p in folder.glob("shard_*")
                  if p.name.split(".")[0] not in tags and p.suffix in (".jsonl", ".json"))
    return rows, dict(expected=130, valid=len(rows), required_receipts=build.SHARDS,
                      valid_receipts=valid, errors=errors, complete=not errors and len(rows) == 130)


def _mean(values):
    return fsum(values) / len(values)


def _cell(rows):
    cvr = history.exact_cvr(rows)
    out = dict(hv=float(np.mean([r["hv"] for r in rows])), u_beta=float(np.mean([r["u_beta"] for r in rows])),
               cvr=float(cvr), cvr_exact=str(cvr), n=len(rows))
    if "fallback" in rows[0]:
        out.update(u_beta_certified=_mean([r["u_beta_certified"] for r in rows]),
                   fallbacks=sum(r["fallback"] for r in rows))
    if rows[0].get("both_islands") is not None:
        out.update(both_islands=sum(r["both_islands"] for r in rows),
                   above_095=sum(r["hv"] > .95 for r in rows),
                   above_099=sum(r["hv"] > .99 for r in rows))
    return out


def _paired(a, b, loo=False):
    diff = {k: [x[k]-y[k] for x, y in zip(a, b)] for k in ("hv", "u_beta")}
    cvr = history.exact_cvr(a) - history.exact_cvr(b)
    out = {k: _mean(d) for k, d in diff.items()}
    out.update(cvr=float(cvr), cvr_exact=str(cvr))
    if loo:
        u = diff["u_beta"]
        out["loo_u_beta"] = {str(s): _mean(u[:i]+u[i+1:]) for i, s in enumerate(worker.DEV_SEEDS)}
    return out


def _factorial(means):
    weights = dict(law=[-.5, .5, -.5, .5], switch=[-.5, -.5, .5, .5],
                   interaction=[1, -1, -1, 1], A11_A10=[0, -1, 0, 1],
                   A01_A00=[-1, 0, 1, 0], A11_A01=[0, 0, -1, 1], A10_A00=[-1, 1, 0, 0])
    rows = [means[m] for m in FACTORIAL]
    effects = {}
    for name, coeff in weights.items():
        cv = sum(Fraction(m["cvr_exact"])*Fraction(c) for m, c in zip(rows, coeff))
        effects[name] = {k: fsum(m[k]*c for m, c in zip(rows, coeff)) for k in ("hv", "u_beta")}
        effects[name].update(cvr=float(cv), cvr_exact=str(cv))
    return effects


def _evaluate(records):
    groups = defaultdict(dict)
    for r in records:
        worker.check_seed(r["seed"])
        values = groups[r["problem"], r["budget"], r["method"]]
        if r["seed"] in values:
            raise ValueError(f"Duplicate run {r['_item_key']}")
        values[r["seed"]] = r
    expected = {(p, b, m) for p, b in build.CELLS for m in (*FACTORIAL, PARENT, *EXTERNAL)}
    expected.update((p, 800, "A11-Commit") for p in build.OPS_PROBLEMS)
    if set(groups) != expected or any(set(g) != set(worker.DEV_SEEDS) for g in groups.values()):
        raise ValueError("Expected the full 310-run paired design")
    cells, gated, factorial, offline = {}, {}, {}, {}
    for p, b in build.CELLS:
        name = f"{p} B={b}"
        arms = {m: [g[s] for s in worker.DEV_SEEDS] for (prob, budget, m), g in groups.items()
                if (prob, budget) == (p, b)}
        cells[name] = means = {m: _cell(rows) for m, rows in arms.items()}
        factorial[name] = _factorial(means)
        offline[name] = {}
        for m in worker.ARMS:
            if m in arms:
                reports = [r["offline_rescore_parent_selector"] for r in arms[m]]
                live, parent = ([r[k] for r in reports] for k in ("two_cover", "parent"))
                offline[name][m] = dict(two_cover=_cell(live), parent=_cell(parent),
                                        difference=_paired(live, parent))
        full = arms["A11"]
        a = means["A11"]
        paired = {m: _paired(full, rows, p in build.OPS_PROBLEMS and b == 800
                              and m in (PARENT, "A11-Commit")) for m, rows in arms.items() if m != "A11"}
        checks = {}
        # Section 6 prints approximate thresholds. Derive their full precision
        # from the verified reference means, including MORBO on MG-300.
        refs = [means[m] for m in (PARENT, *EXTERNAL)]
        target = dict(u_beta=max(r["u_beta"] for r in refs))
        checks["utility"] = a["u_beta"] > target["u_beta"]
        if p in build.OPS_PROBLEMS:
            target.update(hv=max(r["hv"] for r in refs), cvr_exact=means[PARENT]["cvr_exact"])
            checks.update(hv=a["hv"] > target["hv"] if b == 800 else a["hv"] >= target["hv"],
                          cvr=Fraction(a["cvr_exact"]) < Fraction(target["cvr_exact"]),
                          no_fallback=a["fallbacks"] == 0)
            if b == 800:
                for rival in (PARENT, *EXTERNAL, "A11-Commit"):
                    delta = paired[rival]
                    checks[f"vs_{rival}"] = (delta["hv"] > 0 and delta["u_beta"] > 0
                                             and Fraction(delta["cvr_exact"]) <= 0)
                for rival in (PARENT, "A11-Commit"):
                    checks[f"loo_{rival}"] = min(paired[rival]["loo_u_beta"].values()) > 0.
                checks["switch"] = paired["A10"]["u_beta"] >= 0.
        else:
            target.update(hv=.98 if b == 300 else .99, cvr_exact="0")
            checks.update(hv=a["hv"] >= target["hv"], cvr=a["cvr"] == 0.,
                          both_islands=a["both_islands"] == 5, switch=paired["A10"]["u_beta"] > 0.)
            # At B=300 the historical s101 missed an island. Preserve the
            # specified contrast and expose the observed success subset too.
            parent = arms[PARENT]
            losses = {r["seed"]: r["hv"]-x["hv"] for r, x in zip(parent, full)}
            actual = [r["seed"] for r in parent if r["both_islands"]]
            registered = [101, 102, 103, 104]
            paired[PARENT]["island_loss"] = loss = dict(
                seeds=registered, mean=_mean([losses[s] for s in registered]),
                success_seeds=actual, success_mean=_mean([losses[s] for s in actual]) if actual else None)
            checks["paired_hv_loss"] = loss["mean"] <= .01
            checks["parent_success_hv_loss"] = bool(actual) and loss["success_mean"] <= .01
        gated[name] = dict(checks=checks, thresholds=target, paired=paired, passed=all(checks.values()))
    new = [r for r in records if r["method"] in worker.ARMS]
    integrity = {k: sum(r[k] for r in new) for k in COUNTS}
    pooled = [r for r in new if r["method"] == "A11" and r["budget"] == 800]
    times = [r["wall_time_sec"] for r in pooled]
    slow = {r["_item_key"]: r["wall_time_sec"] for r in pooled if r["wall_time_sec"] > 250.}
    runtime = dict(n=len(times), mean=_mean(times), p95=float(np.percentile(times, 95)),
                   over_250_count=len(slow), over_250=slow, under_100=_mean(times) < 100.,
                   under_60=_mean(times) < 60.)
    passed = all(g["passed"] for g in gated.values()) and runtime["under_100"] and not any(integrity.values())
    return dict(cells=cells, gates=gated, pooled_A11_B800=runtime, integrity=integrity,
                factorial=factorial, offline_rescore_parent_selector=offline,
                STAGE_A1_SURVIVAL_VERDICT="PASS" if passed else "FAIL")


def _markdown(data):
    lines = ["# RPR-HetKG Stage A1", "", "STAGE_A1_SURVIVAL_VERDICT: " + data["STAGE_A1_SURVIVAL_VERDICT"],
             "", f"Validated {data['valid']}/310 development runs."]
    for group, cert in data["cohorts"].items():
        lines.append(f"- {group} returned {cert['valid']}/{cert['expected']} valid results and "
                     f"{cert['valid_receipts']}/{cert['required_receipts']} valid shard receipts.")
        if not cert["complete"]:
            lines.append("    " + json.dumps(cert))
    if "gates" not in data:
        lines.extend(["", data.get("error", "Incomplete receipts prevent evaluation.")])
        return "\n".join(lines)
    t = data["pooled_A11_B800"]
    lines.extend(["", f"A11 B=800 mean {t['mean']:.6f} s over {t['n']} runs, p95 {t['p95']:.6f} s, "
                  f"{t['over_250_count']} above 250 s. Below 100 s {t['under_100']}. "
                  f"Below 60 s {t['under_60']}."])
    lines += [f"- {key} took {sec:.6f} s" for key, sec in t["over_250"].items()]
    lines += [f"- {k} = {v}" for k, v in data["integrity"].items()]
    lines += ["", "## A11 survival tests", "",
              "Operational HV uses strict held-out feasibility. Synthetic HV is a ratio. "
              "CVR gives each seed equal weight. Utility comparisons use full returns.", "",
              "| Cell | HV | U | U with fallbacks zeroed | CVR | Fallbacks | Result |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for cell, gate in data["gates"].items():
        a = data["cells"][cell]["A11"]
        result = "PASS" if gate["passed"] else "FAIL " + ", ".join(k for k, v in gate["checks"].items() if not v)
        lines.append(f"| {cell} | {a['hv']:.10g} | {a['u_beta']:.10g} | {a['u_beta_certified']:.10g} | "
                     f"{a['cvr_exact']} | {a['fallbacks']} | {result} |")
    lines += ["", "### Paired utility and island diagnostics", ""]
    for cell, gate in data["gates"].items():
        a = data["cells"][cell]["A11"]
        for rival, d in gate["paired"].items():
            if "loo_u_beta" in d:
                loo = ", ".join(f"{v:+.9g}" for v in d["loo_u_beta"].values())
                lines.append(f"- {cell} against {rival} has ΔHV {d['hv']:+.9g}, ΔU {d['u_beta']:+.9g}, "
                             f"ΔCVR {d['cvr_exact']}. Omitting seeds 100 through 104 gives ΔU {loo}.")
            if "island_loss" in d:
                loss = d["island_loss"]
                lines.append(f"- {cell} recovered both islands in {a['both_islands']}/5, "
                             f"with {a['above_095']} above .95 and {a['above_099']} above .99. "
                             f"Mean parent HV loss on seeds 101–104 was {loss['mean']:.10g}. "
                             f"On observed parent successes {loss['success_seeds']} it was {loss['success_mean']}.")
    lines += ["", "## Matched arm and reference means", "",
              "| Cell | Method | HV | U | CVR |", "|---|---|---:|---:|---:|"]
    for cell, arms in data["cells"].items():
        for arm, a in arms.items():
            lines.append(f"| {cell} | {arm} | {a['hv']:.10g} | {a['u_beta']:.10g} | {a['cvr_exact']} |")
    lines += ["", "## Factorial effects", "",
              "| Cell | Effect | ΔHV | ΔU | ΔCVR |", "|---|---|---:|---:|---:|"]
    for cell, effects in data["factorial"].items():
        for effect, d in effects.items():
            lines.append(f"| {cell} | {effect} | {d['hv']:+.9g} | {d['u_beta']:+.9g} | {d['cvr_exact']} |")
    lines += ["", "## Offline terminal selectors on identical paid archives", "",
              "| Cell | Arm | Two-cover HV | Legacy HV | Two-cover U | Legacy U | Two-cover CVR | Legacy CVR |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for cell, arms in data["offline_rescore_parent_selector"].items():
        for arm, d in arms.items():
            a, b = d["two_cover"], d["parent"]
            lines.append(f"| {cell} | {arm} | {a['hv']:.9g} | {b['hv']:.9g} | {a['u_beta']:.9g} | "
                         f"{b['u_beta']:.9g} | {a['cvr_exact']} | {b['cvr_exact']} |")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=build.MANIFEST)
    parser.add_argument("--shards-dir", type=Path, default=Path(build.REMOTE_RESULTS))
    parser.add_argument("--baseline-manifest", type=Path, default=FROZEN.MANIFEST)
    parser.add_argument("--baseline-shards-dir", type=Path, default=Path(FROZEN.REMOTE_RESULTS))
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args(argv)
    cohorts = {}
    data = dict(STAGE_A1_SURVIVAL_VERDICT="FAIL", flagship="A11", dev_seeds=worker.DEV_SEEDS,
                v8_source_sha256=worker.V8_SOURCE_SHA256, cohorts=cohorts,
                expected=310, valid=0, complete=False)
    try:
        new, cohorts["v8"] = _load_new(args.manifest, args.shards_dir)
        prior, cohorts["frozen"] = history._load_records(
            args.baseline_manifest, args.baseline_shards_dir, phase="frozen", cells=build.CELLS)
        data["valid"] = len(new) + len(prior)
        if (all(cert["complete"] for cert in cohorts.values()) and len(new) == 130 and len(prior) == 180):
            data.update(_evaluate(new + prior), complete=True)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        data["valid"] = sum(v["valid"] for v in cohorts.values())
        data["error"] = str(exc)
    folder = args.out_dir or args.shards_dir / "analysis"
    folder.mkdir(parents=True, exist_ok=True)
    summary = folder / "stageA1_certified_summary"
    summary.with_suffix(".json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    summary.with_suffix(".md").write_text(_markdown(data) + "\n", encoding="utf-8")
    print(f"STAGE_A1_SURVIVAL_VERDICT: {data['STAGE_A1_SURVIVAL_VERDICT']}")
    if not data["complete"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
