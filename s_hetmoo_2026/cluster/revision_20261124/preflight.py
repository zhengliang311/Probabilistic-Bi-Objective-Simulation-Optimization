"""Check shared worker inputs and imports; optionally run the focused node001 regressions.

Run on each compute node through Scheduleurm. This module does not start a worker,
install packages, fetch data, or evaluate any experimental item.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import sys
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[2]
DEPENDENCIES = {
    "numpy": "numpy", "scipy": "scipy", "torch": "torch",
    "botorch": "botorch", "gpytorch": "gpytorch", "pyro": "pyro-ppl",
    "pytest": "pytest",
}
WORKER_IMPORTS = {
    "cluster.shard_worker": "_exec_item",
    "experiments.run_phase4_main": "_run_one",
    "engineering_cases.run_microgrid24_full": "_run_one",
    "engineering_cases.run_ed24_full": "_run_one",
    "experiments.run_p1_4_5_full": "_run_ed_gamma_one",
    "experiments.run_ablations_sensitivity": "_run_one",
    "s_hetmoo.optimizer": "SHetMOOOptimizer",
    "s_hetmoo.surrogate": "StructuredHetSurrogate",
    "s_hetmoo.acquisition": "select_next_explore_or_replicate",
    "s_hetmoo.skeleton": "StructuralSkeleton",
    "benchmarks.synthetic_suite": "build_synthetic_suite",
    "baselines.sota_baselines": "wrap_s_hetmoo",
    "engineering_cases.ed_staffing_24": "EDStaffing24Problem",
    "engineering_cases.microgrid_bess_24": "load_caiso_2024_splits",
    "phase0_tan_errata.problems": "compute_hv_2d",
    "phase0_tan_errata.tan_gpr_kg": "poly_features",
}
WAVES = ("wave1_eng_and_abl", "wave2_synth_n300_n500", "wave3_synth_n800")
TESTS = [
    "s_hetmoo/test_s_hetmoo.py::test_stage3_first_exceedance_uses_updated_seventh_observation",
    "s_hetmoo/test_s_hetmoo.py::test_stage3_priority_uses_current_replication_count_before_refit",
    "s_hetmoo/test_s_hetmoo.py::test_hybrid_empirical_exceedance_veto_blocks_violating_boundary_designs",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Shared s_hetmoo_2026 source directory")
    parser.add_argument("--test", action="store_true", help="Run focused regressions, on node001 only")
    parser.add_argument("--out", type=Path, required=True, help="Node-specific environment receipt JSON")
    args = parser.parse_args()
    root, out = args.root.resolve(), args.out.resolve()
    host = socket.gethostname()
    receipt = {
        "host": host, "started_utc": datetime.now(timezone.utc).isoformat(),
        "source_root": str(root), "python": platform.python_version(),
        "python_executable": sys.executable, "platform": platform.platform(),
        "files": {}, "dependencies": {}, "worker_imports": {}, "errors": [],
        "tests": {"requested": args.test, "status": "not_requested"},
    }
    errors = receipt["errors"]
    # Match the actual worker's one-thread BLAS/PyTorch execution convention.
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root))

    required_files = [name.replace(".", "/") + ".py" for name in WORKER_IMPORTS]
    required_files += [
        "cluster/requirements_cluster.txt", "s_hetmoo/test_s_hetmoo.py",
        "data/caiso_2024/caiso_2024_hourly_sp15.csv",
        "cluster/revision_20261124/manifests/SCOPE_SUMMARY.json",
    ]
    required_files += [f"cluster/revision_20261124/manifests/{wave}.json" for wave in WAVES]
    for relative in required_files:
        path = root / relative
        try:
            with path.open("rb") as stream:
                if not stream.read(1):
                    raise ValueError("empty file")
            receipt["files"][relative] = {"readable": True, "bytes": path.stat().st_size}
            if path.suffix == ".json":
                data = json.loads(path.read_text(encoding="utf-8"))
                if "items" in data:
                    receipt["files"][relative]["fresh_items"] = len(data["items"])
            elif path.suffix == ".csv":
                with path.open(encoding="utf-8", newline="") as stream:
                    fields = csv.DictReader(stream).fieldnames or []
                expected = {"day_index", "hour", "split", "demand_mw", "solar_mw", "lmp_sp15_usd_mwh", "carbon_tco2_mwh"}
                if not expected.issubset(fields):
                    raise ValueError("CAISO CSV lacks fields read by load_caiso_2024_splits")
            elif relative == "cluster/requirements_cluster.txt":
                receipt["declared_requirements"] = path.read_text(encoding="utf-8").splitlines()
        except Exception as exc:
            receipt["files"][relative] = {"readable": False, "error": f"{type(exc).__name__}: {exc}"}
            errors.append(f"Input {relative}: {type(exc).__name__}: {exc}")

    for module_name, distribution in {**DEPENDENCIES, "sklearn": "scikit-learn"}.items():
        required = module_name in DEPENDENCIES
        info = {"required": required}
        try:
            module = importlib.import_module(module_name)
            info.update(version=importlib.metadata.version(distribution), imported=True)
            if module_name == "torch":
                module.set_num_threads(1)
        except Exception as exc:
            info.update(imported=False, error=f"{type(exc).__name__}: {exc}")
            if required:
                errors.append(f"Dependency {module_name}: {type(exc).__name__}: {exc}")
        receipt["dependencies"][module_name] = info
    receipt["dependency_scope"] = (
        "Required modules follow requirements_cluster.txt and worker imports; versions are recorded. "
        "sklearn is optional metadata only; neither sklearn nor pymoo is required by these workers. "
        "matplotlib is an analysis-server dependency, not a compute-worker dependency."
    )

    for name, symbol in WORKER_IMPORTS.items():
        try:
            module = importlib.import_module(name)
            loaded_path = Path(module.__file__).resolve()
            expected_path = root / (name.replace(".", "/") + ".py")
            if loaded_path != expected_path.resolve():
                raise ValueError(f"import resolved to {loaded_path}, expected {expected_path}")
            if not callable(getattr(module, symbol)):
                raise TypeError(f"{symbol} is not callable")
            receipt["worker_imports"][name] = {"imported": True, "path": str(loaded_path), "symbol": symbol}
        except Exception as exc:
            receipt["worker_imports"][name] = {"imported": False, "error": f"{type(exc).__name__}: {exc}"}
            errors.append(f"Worker import {name}: {type(exc).__name__}: {exc}")

    if args.test:
        receipt["tests"].update(
            selected=TESTS,
            selection_reason=(
                "Two sequential Stage-3 count regressions plus the existing empirical-veto integration test. "
                "The full file also runs unrelated 150k/200k Monte Carlo checks, multiple 90-200-budget "
                "optimizations, engineering OOS simulations and a SAAS NUTS fit; those are not rerun here."
            ),
        )
        if host.lower().split(".", 1)[0] != "node001":
            receipt["tests"]["status"] = "wrong_node"
            errors.append("--test is restricted to node001; no tests were started")
        elif errors:
            receipt["tests"]["status"] = "blocked_by_environment"
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            log = out.with_suffix(".pytest.log")
            command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *TESTS]
            try:
                with log.open("w", encoding="utf-8") as stream:
                    result = subprocess.run(command, cwd=root, stdout=stream, stderr=subprocess.STDOUT, check=False)
                receipt["tests"].update(
                    status="passed" if result.returncode == 0 else "failed",
                    returncode=result.returncode, command=command, log=str(log),
                )
                if result.returncode:
                    errors.append(f"Focused pytest returned {result.returncode}; see {log}")
            except Exception as exc:
                receipt["tests"]["status"] = "launch_failed"
                errors.append(f"Focused pytest: {type(exc).__name__}: {exc}")

    receipt["ok"] = not errors
    receipt["finished_utc"] = datetime.now(timezone.utc).isoformat()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": receipt["ok"], "host": host, "receipt": str(out), "errors": errors}, ensure_ascii=False), flush=True)
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
