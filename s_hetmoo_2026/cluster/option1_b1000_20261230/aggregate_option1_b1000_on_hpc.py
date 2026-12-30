"""Remote HPC aggregator for Option 1 N in {300, 500, 800, 1000} combined ledgers.

Reads archived Dec 26-28 JSONL shards (`N in {300, 500, 800}`) AND newly completed
`N = 1000` JSONL shards without modifying either source directory, scores every saved
report using the exact frozen `s_hetmoo_cov.offline_studies` primitives, verifies
complete coverage, zero conflicts, exact `u_beta` reconciliation (`<= 1e-9`), and
`< 1e-12` invariance of all previously published `{300, 500, 800}` cells, and writes
compact JSON/CSV summaries suitable for local pull.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, Tuple

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from threadpoolctl import threadpool_limits

from s_hetmoo_cov.offline_studies import (
    FRACTIONS,
    PROBLEMS,
    _contrasts,
    _score_record,
    _selectors,
    _summarize,
    _write_json,
)
from s_hetmoo_v2.runner_v2 import _build_problem


def dual_utility_audit_multi(
    results_dirs: Iterable[Path],
    dataset: str,
    out_json: Path,
    out_csv: Path,
    expected_new_manifest_paths: Iterable[Path] = (),
) -> Dict:
    seeds = range(200, 220) if dataset == "shetkg_prod" else range(100, 105)
    problems, groups = {}, defaultdict(dict)
    duplicates = checked = incomplete = 0
    max_error = 0.0
    missing, verified = set(), set()
    fields = ("problem", "budget", "method", "seed")

    for rdir in results_dirs:
        for path in sorted(Path(rdir).rglob("*.jsonl")):
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if not line.strip():
                        continue
                    rec = json.loads(line)
                    if not all(k in rec for k in fields) or rec["seed"] not in seeds:
                        continue
                    key = tuple(rec[k] for k in fields)
                    problem, budget, method, seed = key
                    if rec.get("total_evals", budget) != budget or rec.get("error"):
                        incomplete += 1
                        continue
                    if rec.get("recommended_x") is None:
                        missing.add(key)
                        continue
                    if problem not in problems:
                        problems[problem] = _build_problem(problem)
                    scored = _score_record(rec, problems[problem])
                    if "u_beta" in rec:
                        err = abs(scored[0].u_excl - float(rec["u_beta"]))
                        if not err <= 1.0e-9:
                            raise ValueError(f"u_beta mismatch for {key} in {path}: {err:g}")
                        max_error = max(max_error, err)
                        verified.add(key)
                        checked += 1
                    runs = groups[key[:3]]
                    if seed in runs:
                        if runs[seed] != scored:
                            raise ValueError(f"Conflicting completed reports for {key}")
                        duplicates += 1
                    runs[seed] = scored

    recorded_failures = []
    for rdir in results_dirs:
        for fpath in sorted(Path(rdir).rglob("*.failures.json")):
            for item in json.loads(fpath.read_text(encoding="utf-8")):
                recorded_failures.append(
                    dict(
                        file=fpath.name,
                        item_key=item.get("item_key"),
                        error=item.get("error"),
                    )
                )

    expected_keys = set()
    key_by_tuple = {}
    for mpath in expected_new_manifest_paths:
        mdata = json.loads(Path(mpath).read_text(encoding="utf-8"))
        for it in mdata["items"]:
            tup = (it["problem"], int(it["budget"]), it["method"], int(it["seed"]))
            expected_keys.add(tup)
            key_by_tuple[tup] = it["item_key"]
    present_keys = {(*cell, s) for cell, runs in groups.items() for s in runs}
    failed_item_keys = {f["item_key"] for f in recorded_failures}
    missing_new = sorted(expected_keys - present_keys)
    unaccounted_new = [k for k in missing_new if key_by_tuple[k] not in failed_item_keys]
    if unaccounted_new:
        raise RuntimeError(
            f"{dataset}: {len(unaccounted_new)} unaccounted missing B=1000 runs, sample={unaccounted_new[:5]}"
        )
    if dataset in ("shetkg_prod", "v72_mech") and missing_new:
        raise RuntimeError(f"{dataset}: expected 0 failures, got {len(missing_new)}: {missing_new[:5]}")

    cells = [_summarize(key, runs) for key, runs in sorted(groups.items())]
    incomplete_cells = [
        dict(problem=p, budget=b, method=m, missing_seeds=sorted(set(seeds) - runs.keys()))
        for (p, b, m), runs in sorted(groups.items())
        if len(runs) < len(seeds)
    ]
    absent = Counter((p, b, m) for p, b, m, s in missing if s not in groups.get((p, b, m), {}))
    result = dict(
        dataset=dataset,
        n_runs=sum(r["n_runs"] for r in cells),
        duplicate_rows=duplicates,
        incomplete_rows=incomplete,
        incomplete_cells=incomplete_cells,
        missing_reports=[
            dict(problem=p, budget=b, method=m, count=n) for (p, b, m), n in sorted(absent.items())
        ],
        stored_u_beta_checked=len(verified),
        stored_rows_checked=checked,
        max_stored_error=max_error if checked else None,
        recorded_b1000_failures=recorded_failures,
        cells=cells,
        contrasts=_contrasts(groups),
        hv_units="Physical feasible HV for operational cases, reference HV ratio for synthetic cases",
        share_definition="Mean redundancy bonus divided by mean U_excl, null at zero",
        inference="Exact two-sided signed ranks, Holm within problem, budget and utility across five baselines",
    )
    _write_json(out_json, result)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(cells[0]))
        writer.writeheader()
        writer.writerows(cells)
    return result


def terminal_selector_audit_multi(snapshot_dirs: Dict[int, Path], out_json: Path) -> Dict:
    snapshots = []
    for budget, sdir in sorted(snapshot_dirs.items()):
        for problem in PROBLEMS:
            for i, fraction in enumerate(FRACTIONS):
                path = Path(sdir) / f"{problem}_s100_frac{i}.npz"
                with np.load(path) as data:
                    f, p = data["f"], data["p"]
                    fields = ("problem", "seed", "budget", "fraction_idx", "fraction", "n_paid")
                    if tuple(data[k].item() for k in fields) != (problem, 100, budget, i, fraction, len(p)):
                        raise ValueError(f"Wrong paid archive identity in {path}")
                    result = _selectors(f, p)
                    if (
                        result["n_eligible"] != data["n_eligible"].item()
                        or abs(result["selectors"]["l2"]["l2"] - data["lower"].item()) > 1e-12
                    ):
                        raise ValueError(f"Paid archive differs from frozen solution in {path}")
                    snapshots.append(
                        dict(
                            problem=problem,
                            budget=budget,
                            fraction=fraction,
                            spent=data["spent"].item(),
                            **result,
                        )
                    )
    report = dict(
        seed=100,
        budgets=sorted(snapshot_dirs.keys()),
        beta_risk=0.25,
        mean_pareto_min_excl_hv=1.0e-4,
        snapshots=snapshots,
    )
    _write_json(out_json, report)
    return report


def _verify_archived_invariance(new_res: Dict, old_json: Path) -> Tuple[int, float]:
    old = json.loads(old_json.read_text(encoding="utf-8"))
    old_cells = {(c["problem"], int(c["budget"]), c["method"]): c for c in old["cells"]}
    new_cells = {(c["problem"], int(c["budget"]), c["method"]): c for c in new_res["cells"]}
    max_diff = 0.0
    for k, oc in old_cells.items():
        if k not in new_cells:
            raise AssertionError(f"Archived cell {k} disappeared!")
        nc = new_cells[k]
        if int(nc["n_runs"]) != int(oc["n_runs"]) or nc["cvr_exact"] != oc["cvr_exact"]:
            raise AssertionError(f"Archived cell count/CVR changed for {k}: {nc} vs {oc}")
        for f in ("hv_mean", "cvr_mean", "u_excl_mean", "u_cov_mean", "redundancy_bonus_mean", "redundancy_bonus_max", "b_ge2_positive_rate"):
            max_diff = max(max_diff, abs(float(nc[f]) - float(oc[f])))
    if max_diff > 1e-12:
        raise AssertionError(f"Archived cell invariance drift {max_diff:g} > 1e-12 for {old_json.name}")
    return len(old_cells), max_diff


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--new-root", type=Path, default=Path("/home/zhengliang01/option1_b1000_20261230_results"))
    parser.add_argument("--manifest-dir", type=Path, default=ROOT / "cluster/option1_b1000_20261230/manifests")
    parser.add_argument("--archived-verif-dir", type=Path, default=ROOT / "s_hetmoo_cov/verification")
    args = parser.parse_args()

    with threadpool_limits(1):
        out = args.out_dir
        out.mkdir(parents=True, exist_ok=True)
        cert: Dict[str, Dict] = {}

        prod = dual_utility_audit_multi(
            [
                Path("/home/zhengliang01/shetkg_prod_20261226_results"),
                args.new_root / "prod_main",
                args.new_root / "prod_abl",
            ],
            "shetkg_prod",
            out / "shetkg_prod.json",
            out / "shetkg_prod.csv",
            [args.manifest_dir / "prod_main_b1000_240.json", args.manifest_dir / "prod_abl_b1000_200.json"],
        )
        n_old, drift = _verify_archived_invariance(prod, args.archived_verif_dir / "shetkg_prod.json")
        cert["shetkg_prod"] = dict(n_runs=prod["n_runs"], n_cells=len(prod["cells"]), n_contrasts=len(prod["contrasts"]), archived_cells_checked=n_old, archived_max_drift=drift, incomplete_cells=prod["incomplete_cells"])

        fh = dual_utility_audit_multi(
            [
                Path("/home/zhengliang01/fh_hetkg_dev_20261227_results/dev_panel"),
                args.new_root / "fh_dev",
            ],
            "fh_dev",
            out / "fh_dev.json",
            out / "fh_dev.csv",
            [args.manifest_dir / "fh_dev_b1000_200.json"],
        )
        n_old, drift = _verify_archived_invariance(fh, args.archived_verif_dir / "fh_dev.json")
        cert["fh_dev"] = dict(n_runs=fh["n_runs"], n_cells=len(fh["cells"]), n_contrasts=len(fh["contrasts"]), archived_cells_checked=n_old, archived_max_drift=drift, max_stored_error=fh["max_stored_error"], incomplete_cells=fh["incomplete_cells"])

        mech = dual_utility_audit_multi(
            [
                Path("/home/zhengliang01/fh_hetkg_v7_2_dev_20261227_results/mech_panel"),
                args.new_root / "v72_mech",
            ],
            "v72_mech",
            out / "v72_mech.json",
            out / "v72_mech.csv",
            [args.manifest_dir / "v72_mech_b1000_165.json"],
        )
        n_old, drift = _verify_archived_invariance(mech, args.archived_verif_dir / "v72_mech.json")
        cert["v72_mech"] = dict(n_runs=mech["n_runs"], n_cells=len(mech["cells"]), archived_cells_checked=n_old, archived_max_drift=drift, max_stored_error=mech["max_stored_error"], incomplete_cells=mech["incomplete_cells"])

        sel = terminal_selector_audit_multi(
            {
                800: Path("/home/zhengliang01/scheduleurm_work/rpr_hetkg_v8_stageA0_p6_20261228/snapshots"),
                1000: args.new_root / "v8_b1000/snapshots",
            },
            out / "terminal_selectors.json",
        )
        cert["terminal_selectors"] = dict(n_snapshots=len(sel["snapshots"]), budgets=sel["budgets"])

        cert["complete"] = True
        cert["total_saved_reports"] = prod["n_runs"] + fh["n_runs"] + mech["n_runs"]
        _write_json(out / "MERGE_CERTIFICATE_B1000.json", cert)
        print(json.dumps(cert, indent=2))


if __name__ == "__main__":
    main()
