"""Aggregate SCAP-HetKG Gate A and Stage-2A/2B results against frozen fh_dev.json."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmarks.synthetic_suite import build_synthetic_suite
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from phase0_tan_errata.problems import compute_hv_2d
from s_hetmoo_scap.runner import DEV_SEED_ALLOWLIST

OPS = {"ED-Staff-24": EDStaffing24Problem, "Microgrid-BESS-24": MicrogridBESS24Problem}

PUBLISHED_BASELINES = (
    "BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "SK-MOO-MOCBA", "SHetKG",
)


def _expected_shards(manifest: dict) -> dict[str, dict]:
    """Reconstruct exact manifest-defined shard tags, ranges, and ordered keys."""
    items = manifest["items"]
    num_shards = int(manifest["num_shards"])
    shards = {}
    for j in range(num_shards):
        chunk = [it for it in items if int(it["shard_id"]) == j]
        if not chunk:
            continue
        start = int(chunk[0]["idx"])
        end = int(chunk[-1]["idx"]) + 1
        tag = f"shard_{j:03d}_{start:04d}_{end:04d}"
        shards[tag] = dict(
            start=start,
            end=end,
            n_expected=len(chunk),
            item_keys=[it["item_key"] for it in chunk],
        )
    return shards


def load_and_verify(manifest_path: Path, results_dir: Path) -> tuple[dict, list[dict], dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_keys = {it["item_key"]: it for it in manifest["items"]}
    expected_shards = _expected_shards(manifest)
    expected_sha = manifest["scap_source_sha256"]
    expected_phase = manifest["phase"]

    rows: list[dict] = []
    seen: set[str] = set()
    errors: list[str] = []
    receipts = sorted(results_dir.glob("shard_*.receipt.json"))
    valid_receipts = 0
    seen_shards: set[str] = set()

    for rp in receipts:
        rc = json.loads(rp.read_text(encoding="utf-8"))
        tag = rc.get("shard_tag")
        exp_sh = expected_shards.get(tag)
        if exp_sh is None:
            errors.append(f"Unexpected shard receipt {rp.name} (tag={tag})")
            continue
        if tag in seen_shards:
            errors.append(f"Duplicate shard tag {tag}")
            continue
        seen_shards.add(tag)

        # Strict receipt metadata validation against manifest
        if rc.get("phase") != expected_phase:
            errors.append(f"Phase mismatch in {rp.name}: {rc.get('phase')} != {expected_phase}")
            continue
        if rc.get("scap_source_sha256") != expected_sha:
            errors.append(f"Source SHA mismatch in {rp.name}")
            continue
        if (int(rc.get("start", -1)) != exp_sh["start"]
            or int(rc.get("end", -1)) != exp_sh["end"]
            or int(rc.get("n_expected", -1)) != exp_sh["n_expected"]
            or int(rc.get("n_completed", -1)) != exp_sh["n_expected"]
            or rc.get("item_keys") != exp_sh["item_keys"]):
            errors.append(f"Receipt range/count/keys mismatch in {rp.name}")
            continue

        jp = results_dir / rc["jsonl_file"]
        if not jp.exists():
            errors.append(f"Missing JSONL {rc['jsonl_file']}")
            continue
        raw = jp.read_bytes()
        if rc.get("jsonl_bytes") != len(raw):
            errors.append(f"Byte count mismatch for {rc['jsonl_file']}")
            continue
        if hashlib.sha256(raw).hexdigest() != rc["jsonl_sha256"]:
            errors.append(f"SHA mismatch for {rc['jsonl_file']}")
            continue
        shard_rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
        if len(shard_rows) != exp_sh["n_expected"]:
            errors.append(f"Row count mismatch in {rp.name}: {len(shard_rows)} vs {exp_sh['n_expected']}")
            continue
        if [r.get("item_key") for r in shard_rows] != exp_sh["item_keys"]:
            errors.append(f"Row key ordering mismatch in {rp.name}")
            continue

        shard_ok = True
        for r in shard_rows:
            k = r["item_key"]
            exp = expected_keys[k]
            if k in seen:
                errors.append(f"Duplicate item_key {k}")
                shard_ok = False
                continue
            if (r.get("shard_tag") != tag
                or r.get("scap_source_sha256") != expected_sha
                or int(r.get("idx", -1)) != int(exp["idx"])
                or r.get("problem") != exp["problem"]
                or int(r.get("budget", -1)) != int(exp["budget"])
                or r.get("method") != exp["method"]
                or int(r.get("seed", -1)) != int(exp["seed"])
                or int(r.get("n_oos", -1)) != int(exp["n_oos"])
                or int(r["seed"]) not in DEV_SEED_ALLOWLIST
                or int(r["total_evals"]) != int(exp["budget"])):
                errors.append(f"Row identity/budget mismatch in {k}")
                shard_ok = False
                continue
            seen.add(k)
            rows.append(r)
        if shard_ok:
            valid_receipts += 1

    missing_shards = sorted(set(expected_shards) - seen_shards)
    if missing_shards:
        errors.append(f"Missing {len(missing_shards)} shards (first 5: {missing_shards[:5]})")
    missing = sorted(set(expected_keys) - seen)
    if missing:
        errors.append(f"Missing {len(missing)} items (first 5: {missing[:5]})")

    cert = dict(
        phase=expected_phase,
        scap_source_sha256=expected_sha,
        expected_shards=len(expected_shards),
        valid_receipts=valid_receipts,
        receipts_found=len(receipts),
        expected_items=len(expected_keys),
        valid_items=len(rows),
        missing_count=len(missing),
        errors=errors,
        complete=(not errors and len(rows) == len(expected_keys) and valid_receipts == len(expected_shards)),
    )
    return manifest, rows, cert


def load_frozen_baselines() -> tuple[dict[tuple[str, int, str], dict], str]:
    fh_path = ROOT / "s_hetmoo_cov" / "verification" / "fh_dev.json"
    if not fh_path.exists():
        return {}, "unavailable"
    fh = json.loads(fh_path.read_text(encoding="utf-8"))
    hv_units = str(fh.get("hv_units", "Physical feasible HV (ops) / HV ratio (synthetic)"))
    out = {}
    for c in fh.get("cells", []):
        m = c.get("method")
        if m in PUBLISHED_BASELINES:
            u_cov = c.get("u_cov_mean", c.get("u_cov"))
            hv = c.get("hv_mean", c.get("hv"))
            cvr = c.get("cvr_mean", c.get("cvr"))
            u_excl = c.get("u_excl_mean", c.get("u_excl", np.nan))
            out[(c["problem"], int(c["budget"]), m)] = dict(
                u_cov=float(u_cov),
                hv_disp=float(hv),
                cvr=float(cvr),
                u_excl=float(u_excl),
            )
    return out, hv_units


@lru_cache
def _problem(name):
    return OPS[name]() if name in OPS else build_synthetic_suite().get(name)


def _terminal_mechanisms(row: dict) -> dict:
    """Evaluate closed reports only. Operational HV already includes the OOS feasibility test."""
    name = row["problem"]
    prob = _problem(name)
    stats = dict(failed_only_coverage_area=None, infeasible_singletons=None, dual_island=None)
    if prob is None:
        return stats
    h = row["hv"] / (prob.hv_ref[0] * prob.hv_ref[1])
    stats["failed_only_coverage_area"] = (h - row["u_cov"]) / 3
    if name in OPS or row.get("recommended_x") is None:
        return stats
    X = np.asarray(row["recommended_x"], dtype=int).reshape(-1, prob.dim)
    feasible = prob.is_truly_feasible(X)
    visits = row.get("recommended_visit_counts")
    if visits is not None:
        if len(visits) != len(X):
            raise ValueError("Visit counts must align with the terminal report")
        stats["infeasible_singletons"] = int(np.count_nonzero((np.asarray(visits) == 1) & ~feasible))
    if name == "Het-RZDT2":
        F = prob.true_means(X[feasible])[:, :2]
        left = F[:, 0] < .5
        hv = compute_hv_2d(F, prob.hv_ref)
        stats["dual_island"] = all(compute_hv_2d(F[keep], prob.hv_ref) < hv for keep in (left, ~left))
    return stats


def _mechanism_summary(rows: list[dict]) -> dict:
    """Pool only applicable runs. Missing legacy telemetry stays unavailable."""
    def aggregate(key, sample=rows, reduce=np.mean):
        values = [r.get(key) for r in sample]
        return reduce(values) if values and None not in values else None

    ops = [r for r in rows if r["problem"] in OPS]
    synth = [r for r in rows if r["problem"] not in OPS]
    rzdt = [r for r in synth if r["problem"] == "Het-RZDT2"]
    return dict(
        n=len(rows),
        null_splits_total=sum(r["n_splits_accepted"] for r in rows if r["problem"] == "Homo-Null-20"),
        non_null_splits_total=sum(r["n_splits_accepted"] for r in rows if r["problem"] != "Homo-Null-20"),
        optional_repeat_actions_mean=aggregate("n_optional_repeat_actions"),
        optional_repeat_calls_mean=aggregate("n_optional_repeat_calls"),
        funded_repeat_mean=aggregate("n_funded_repeat"),
        kg_compares_mean=aggregate("n_kg_compares"),
        max_mix_loss_identity_err=aggregate("mix_loss_identity_err", reduce=max),
        archive_oracle_hv_ratio=aggregate("archive_oracle_hv_ratio", synth, mean),
        max_slate_size_max=aggregate("max_slate_size", reduce=max),
        failed_only_coverage_area=aggregate("failed_only_coverage_area"),
        empty_report_seeds=sum(r["n_reported"] == 0 for r in ops) if ops else None,
        nonempty_infeasible_seeds=sum(r["n_reported"] > 0 and r["hv"] == 0 for r in ops) if ops else None,
        positive_hv_seeds=sum(r["hv"] > 0 for r in ops) if ops else None,
        infeasible_singletons_per_run=aggregate("infeasible_singletons", synth),
        dual_island_seeds=aggregate("dual_island", rzdt, sum),
    )


def _mechanism_lines(telemetry: dict) -> list[str]:
    lines = [
        "## 3. Mechanism telemetry",
        "",
        "Split counts separate Homo-Null-20 from all other runs. Repeat actions and calls, funded "
        "repeats, KG comparisons and synthetic infeasible singletons are means per applicable run.",
        "Mean failed-only area b = (feasible HV / reference rectangle area − U_cov) / 3. "
        "Operational counts separate empty reports, nonempty reports with zero HV, and positive HV. "
        "Both islands must contribute strictly positive feasible HV on Het-RZDT2. "
        "A dash indicates unavailable or inapplicable measurements.",
        "",
        "| Cell | Method | Runs | Splits null / other | Repeat actions / calls | Funded repeats | "
        "KG compares | Max mix error | b | Ops empty / zero / positive | Infeasible singletons | Dual-island runs | "
        "Mean paid-archive HVr | Max slate size |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cell, methods in [("All", telemetry["routes"]), *telemetry["cells"].items()]:
        for method, st in methods.items():
            v = {k: "—" if val is None else f"{val:.6g}" for k, val in st.items()}
            lines.append(
                f"| {cell.replace('|B', ' B=')} | {method} | {v['n']} | "
                f"{v['null_splits_total']} / {v['non_null_splits_total']} | "
                f"{v['optional_repeat_actions_mean']} / {v['optional_repeat_calls_mean']} | "
                f"{v['funded_repeat_mean']} | {v['kg_compares_mean']} | {v['max_mix_loss_identity_err']} | "
                f"{v['failed_only_coverage_area']} | {v['empty_report_seeds']} / "
                f"{v['nonempty_infeasible_seeds']} / {v['positive_hv_seeds']} | "
                f"{v['infeasible_singletons_per_run']} | {v['dual_island_seeds']} | "
                f"{v['archive_oracle_hv_ratio']} | {v['max_slate_size_max']} |"
            )
    return lines


def _gate_a(cells: dict, telemetry: dict) -> tuple[dict, list[str]]:
    """Evaluate the six SCAP-C outcomes and paired utility contrasts in §6.1."""
    nonlin, spectral = "HD-Nonlin-20|B500", "HD-Spectral-30|B500"
    null, micro = "Homo-Null-20|B800", "Microgrid-BESS-24|B800"
    ed, rzdt = "ED-Staff-24|B300", "Het-RZDT2|B300"
    full, control = "SCAP-C", "SCAP-C-NoCrossSiteVar"
    seeds = [str(s) for s in DEV_SEED_ALLOWLIST]
    for cell in cells.values():
        for method in cell["methods"].values():
            if method["n"] != len(seeds) or set(method["per_seed"]) != set(seeds):
                raise ValueError("Gate A requires five distinct development seeds per cell and method")

    outcomes = {}
    lines = [
        "## 1. Gate A outcomes for SCAP-C",
        "",
        "| Cell | Required | Observed | Outcome |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for key in (nonlin, spectral, null, micro, ed, rzdt):
        m = cells[key]["methods"][full]
        t = telemetry["cells"][key][full]
        u, cvr, positive = m["u_cov"], m["cvr"], t["positive_hv_seeds"]
        if key in (nonlin, spectral):
            floor = .980 if key == nonlin else .955
            archive = m["archive_oracle_hv_ratio"]
            required = f"Archive HVr ≥ {floor:.3f}, CVR ≤ 0.10"
            observed = f"Archive HVr {archive}, CVR {cvr}"
            passed = archive is not None and archive >= floor and cvr <= .10
        elif key == null:
            required, observed, passed = "CVR ≤ 0.10", f"CVR {cvr}", cvr <= .10
        elif key == micro:
            required = "U > 0, CVR ≤ 0.25, positive HV ≥ 4/5"
            observed = f"U {u}, CVR {cvr}, positive HV {positive}/5"
            passed = u > 0 and cvr <= .25 and positive >= 4
        elif key == ed:
            required = "U ≥ 0.15, positive HV 5/5"
            observed = f"U {u}, positive HV {positive}/5"
            passed = u >= .15 and positive == 5
        else:
            hv, dual = m["hv_ratio"], t["dual_island_seeds"]
            required = "Report HVr ≥ 0.96, dual-island ≥ 4/5"
            observed = f"Report HVr {hv}, dual-island {dual}/5"
            passed = hv >= .96 and dual is not None and dual >= 4
        outcomes[key] = dict(required=required, observed=observed, passed=passed)
        lines.append(f"| {key.replace('|B', ' B=')} | {required} | {observed} | {'PASS' if passed else 'FAIL'} |")

    paired = {}
    for key in (nonlin, spectral, micro, null):
        methods = cells[key]["methods"]
        paired[key] = [methods[full]["per_seed"][s]["u_cov"] - methods[control]["per_seed"][s]["u_cov"]
                       for s in seeds]
    hetero = mean(d for k, ds in paired.items() if k != null for d in ds)
    controlled = mean(d for ds in paired.values() for d in ds)
    lines.extend([
        "",
        "Mean paired U (SCAP-C minus SCAP-C-NoCrossSiteVar)",
        "",
        f"- Three heterogeneous cells (15 pairs) {hetero:+.12g}, required > 0 ({'PASS' if hetero > 0 else 'FAIL'})",
        f"- All four controlled cells (20 pairs) {controlled:+.12g}",
        "",
        "The constraint-channel split criterion requires separate evidence by output.",
        "",
    ])
    return dict(cells=outcomes, full_minus_nocross_u_cov=dict(
        heterogeneous=hetero, all_controlled=controlled, heterogeneous_positive=hetero > 0,
        by_cell={k: mean(ds) for k, ds in paired.items()},
    )), lines


def summarize(manifest: dict, rows: list[dict], cert: dict, baselines: dict, hv_units: str) -> tuple[dict, str]:
    groups = defaultdict(list)
    by_method = defaultdict(list)
    for r in rows:
        enriched = dict(r, **_terminal_mechanisms(r))
        groups[(r["problem"], int(r["budget"]), r["method"])].append(enriched)
        by_method[r["method"]].append(enriched)

    cells = sorted({(r["problem"], int(r["budget"])) for r in rows})
    methods = sorted({r["method"] for r in rows})

    telemetry = dict(routes={m: _mechanism_summary(by_method[m]) for m in methods}, cells={})
    cell_table = {}
    for prob, bud in cells:
        ckey = f"{prob}|B{bud}"
        telemetry["cells"][ckey] = {}
        entry = {}
        for m in methods:
            rs = groups.get((prob, bud, m), [])
            if not rs:
                continue
            stats = _mechanism_summary(rs)
            telemetry["cells"][ckey][m] = stats
            is_synth = rs[0]["hv_ratio"] is not None
            hv_disp_vals = [r["hv_ratio"] if is_synth else r["hv"] for r in rs]
            entry[m] = dict(
                n=len(rs),
                u_cov=float(np.mean([r["u_cov"] for r in rs])),
                u_cov_sd=float(np.std([r["u_cov"] for r in rs], ddof=1)) if len(rs) > 1 else 0.0,
                hv_disp=float(np.mean(hv_disp_vals)),
                hv_disp_unit="hv_ratio" if is_synth else "physical_hv",
                hv_raw=float(np.mean([r["hv"] for r in rs])),
                hv_ratio=float(np.mean([r["hv_ratio"] for r in rs])) if is_synth else None,
                archive_oracle_hv_ratio=stats["archive_oracle_hv_ratio"],
                max_slate_size_max=stats["max_slate_size_max"],
                cvr=float(np.mean([r["cvr"] for r in rs])),
                gd_feas=float(np.mean([r["gd_feas"] for r in rs])) if rs[0]["gd_feas"] is not None else None,
                igd_feas=float(np.mean([r["igd_feas"] for r in rs])) if rs[0]["igd_feas"] is not None else None,
                wall_sec=float(np.mean([r["wall_time_sec"] for r in rs])),
                splits=float(np.mean([r["n_splits_accepted"] for r in rs])),
                cross=float(np.mean([r["cross_site_var_updates"] for r in rs])),
                pairs=float(np.mean([r["n_fresh_pairs"] for r in rs])),
                kg_flips=float(np.mean([r["kg_flips"] for r in rs])),
                n_rep=float(np.mean([r["n_reported"] for r in rs])),
                per_seed={
                    str(r["seed"]): dict(
                        u_cov=r["u_cov"],
                        hv_disp=r["hv_ratio"] if is_synth else r["hv"],
                        hv_raw=r["hv"],
                        cvr=r["cvr"],
                    )
                    for r in rs
                },
            )
        base_entry = {bm: baselines[(prob, bud, bm)] for bm in PUBLISHED_BASELINES if (prob, bud, bm) in baselines}
        cell_table[ckey] = dict(
            problem=prob,
            budget=bud,
            methods=entry,
            frozen_baselines=base_entry,
            has_all_6_baselines=(len(base_entry) == len(PUBLISHED_BASELINES)),
        )

    # Full competing-route ranking & LOSO stability strictly on complete multi-route panels
    route_summary = {}
    routes = [m for m in ("SCAP-A", "SCAP-B", "SCAP-C") if m in methods]
    all_seeds_present = all(
        all(len(groups.get((p, b, r), [])) == len(DEV_SEED_ALLOWLIST) for r in routes)
        for p, b in cells
    )
    if len(routes) >= 2 and all_seeds_present:
        ranks = defaultdict(list)
        loso_means = {s: defaultdict(list) for s in DEV_SEED_ALLOWLIST}
        beats_all_ext_u = defaultdict(int)
        beats_all_ext_cells = 0
        for prob, bud in cells:
            ct = cell_table[f"{prob}|B{bud}"]
            ordered = sorted([(ct["methods"][r]["u_cov"], r) for r in routes], key=lambda x: -x[0])
            for pos, (_, r) in enumerate(ordered, 1):
                ranks[r].append(pos)
            if ct["has_all_6_baselines"]:
                beats_all_ext_cells += 1
                best_ext_u = max(v["u_cov"] for v in ct["frozen_baselines"].values())
                for r in routes:
                    if ct["methods"][r]["u_cov"] > best_ext_u:
                        beats_all_ext_u[r] += 1
            for s in DEV_SEED_ALLOWLIST:
                for r in routes:
                    vals = [v["u_cov"] for sk, v in ct["methods"][r]["per_seed"].items() if int(sk) != s]
                    loso_means[s][r].append(float(np.mean(vals)))
        for r in routes:
            all_u = [cell_table[f"{p}|B{b}"]["methods"][r]["u_cov"] for p, b in cells]
            all_cvr = [cell_table[f"{p}|B{b}"]["methods"][r]["cvr"] for p, b in cells]
            all_t = [cell_table[f"{p}|B{b}"]["methods"][r]["wall_sec"] for p, b in cells]
            ops_u = [cell_table[f"{p}|B{b}"]["methods"][r]["u_cov"] for p, b in cells if p in OPS]
            route_summary[r] = dict(
                mean_u_cov=float(np.mean(all_u)),
                ops_mean_u_cov=float(np.mean(ops_u)) if ops_u else None,
                mean_cvr=float(np.mean(all_cvr)),
                mean_wall_sec=float(np.mean(all_t)),
                max_wall_sec=float(max(r_row["wall_time_sec"] for r_row in rows if r_row["method"] == r)),
                mean_within_cell_rank=float(np.mean(ranks[r])),
                beats_all_6_frozen_baselines_u_cov=f"{beats_all_ext_u[r]}/{beats_all_ext_cells}",
                loso_u_cov={str(s): float(np.mean(loso_means[s][r])) for s in DEV_SEED_ALLOWLIST},
            )

    summary = dict(certificate=cert, hv_disp_units=hv_units, route_summary=route_summary, cells=cell_table,
                   mechanism_telemetry=telemetry)

    lines = [
        f"# SCAP-HetKG {manifest['phase'].upper()} HPC Verified Summary",
        "",
        f"- **Source SHA-256**: `{cert['scap_source_sha256']}`",
        f"- **Merge Certificate**: `complete={cert['complete']}` (`{cert['valid_items']}/{cert['expected_items']}` items, `{cert['valid_receipts']}/{cert['expected_shards']}` expected shards valid, errors={len(cert['errors'])})",
        f"- **HV Display Units**: {hv_units}",
        "",
    ]
    if manifest["phase"] in ("gate_a_r3_imm", "gate_a_r3_hor"):
        summary["gate_a"], gate_lines = _gate_a(cell_table, telemetry)
        lines.extend(gate_lines)
    if route_summary:
        lines.extend([
            "## 1. Competing-Route Summary (Dev Seeds 100..104)",
            "",
            "| Route | Mean $U_{\\mathrm{cov}}$ | Ops Mean $U_{\\mathrm{cov}}$ | Mean CVR | Mean Rank (1=best) | Beats Best of All 6 Frozen Baselines ($U_{\\mathrm{cov}}$) | Mean Wall (s) | Max Wall (s) |",
            "| :--- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |",
        ])
        for r, st in route_summary.items():
            ops_str = f"{st['ops_mean_u_cov']:+.5f}" if st["ops_mean_u_cov"] is not None else "—"
            lines.append(
                f"| `{r}` | {st['mean_u_cov']:+.5f} | {ops_str} | {st['mean_cvr']:.4f} | "
                f"{st['mean_within_cell_rank']:.2f} | **{st['beats_all_6_frozen_baselines_u_cov']}** | "
                f"{st['mean_wall_sec']:.1f} | {st['max_wall_sec']:.1f} |"
            )
        lines.append("")

    lines.extend([
        "## 2. Per-Cell Breakdown vs Frozen Baselines (`fh_dev.json`)",
        "",
        "| Cell | " + " | ".join(methods) + " | Best Frozen Base ($U_{\\mathrm{cov}}$) | SHetKG ($U_{\\mathrm{cov}}$) |",
        "| :--- | " + " | ".join(["---:"] * len(methods)) + " | ---: | ---: |",
    ])
    for prob, bud in cells:
        ct = cell_table[f"{prob}|B{bud}"]
        row_cells = []
        for m in methods:
            if m in ct["methods"]:
                st = ct["methods"][m]
                tag = "HVr" if st["hv_disp_unit"] == "hv_ratio" else "HV"
                row_cells.append(f"{st['u_cov']:+.4f} ({tag}={st['hv_disp']:.3f}, CVR={st['cvr']:.2f})")
            else:
                row_cells.append("—")
        if ct["has_all_6_baselines"]:
            best_m, best_v = max(ct["frozen_baselines"].items(), key=lambda kv: kv[1]["u_cov"])
            best_str = f"{best_v['u_cov']:+.4f} (`{best_m}`)"
            sh = ct["frozen_baselines"]["SHetKG"]
            sh_str = f"{sh['u_cov']:+.4f} (HV={sh['hv_disp']:.3f}, CVR={sh['cvr']:.2f})"
        elif ct["frozen_baselines"]:
            best_str = f"*(partial {len(ct['frozen_baselines'])}/6 baselines)*"
            sh_str = "—"
        else:
            best_str, sh_str = "*(no frozen baseline cell)*", "—"
        lines.append(f"| `{prob} B={bud}` | " + " | ".join(row_cells) + f" | {best_str} | {sh_str} |")
    lines.extend(["", *_mechanism_lines(telemetry)])
    return summary, "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--results-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    manifest, rows, cert = load_and_verify(ROOT / args.manifest, Path(args.results_dir))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    phase = manifest["phase"]
    (out_dir / f"MERGE_CERTIFICATE_{phase.upper()}.json").write_text(json.dumps(cert, indent=2) + "\n", encoding="utf-8")
    if not cert["complete"]:
        print(json.dumps(cert, indent=2))
        sys.exit(2)

    baselines, hv_units = load_frozen_baselines()
    summary, md = summarize(manifest, rows, cert, baselines, hv_units)
    (out_dir / f"{phase}_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (out_dir / f"{phase}_report.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
