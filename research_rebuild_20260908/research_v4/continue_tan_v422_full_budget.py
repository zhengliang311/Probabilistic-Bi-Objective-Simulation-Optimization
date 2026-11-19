"""Continue this fixed batch after its already-running first two search arms."""

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

import psutil

from . import run_tan_v422_full_budget as search


LOGS = search.OUTPUT_ROOT / "continuation"
ENV = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}


def record(phase, **values):
    print(json.dumps({"recorded_at_utc": datetime.now(timezone.utc).isoformat(),
                      "phase": phase, **values}), flush=True)


def command(module, *args):
    return [sys.executable, "-u", "-m", module, *map(str, args)]


def run_logged(name, module, *args):
    record("start", job=name)
    with (LOGS / f"{name}.log").open("x", encoding="utf-8") as log:
        subprocess.run(command(module, *args), cwd=search.ROOT, env=ENV,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    record("finished", job=name)


def main(wait_pids):
    LOGS.mkdir(exist_ok=True)
    processes = [psutil.Process(pid) for pid in wait_pids]
    record("waiting_for_existing_search", process_ids=wait_pids)
    while processes:
        _, processes = psutil.wait_procs(processes, timeout=30)

    first_problem, first_seed = search.BLOCKS[0]
    first = search.status(problem=first_problem, geometry_seed=first_seed)["blocks"][0]
    for arm in first["arms"]:
        if arm["arm"] in search.POLICIES:
            folder = search.block_dir(first_problem, first_seed) / arm["arm"]
            if (arm["logical_search_responses"] != search.LAST_CALL
                    or arm["failed_or_unresolved_calls"] != 0
                    or any(not (folder / f"recommendation_{n}.json").exists()
                           for n in search.CHECKPOINTS)):
                raise RuntimeError("first search pair did not finish; preserve histories and inspect logs")
    record("first_search_pair_completed")

    module = "research_v4.run_tan_v422_full_budget"
    for problem, seed in search.BLOCKS[1:]:
        block = f"{problem}_{seed}"
        common = ("--problem", problem, "--geometry-seed", seed)
        run_logged(f"{block}_initialize", module, "initialize", *common)
        with ExitStack() as handles:
            children = []
            for policy in search.POLICIES:
                name = f"{block}_{policy}"
                log = handles.enter_context((LOGS / f"{name}.log").open("x", encoding="utf-8"))
                record("start", job=name)
                child = subprocess.Popen(command(module, "run", *common, "--policy", policy,
                                                 "--stop", search.LAST_CALL),
                                         cwd=search.ROOT, env=ENV, stdout=log, stderr=subprocess.STDOUT)
                children.append((name, child))
            exits = [(name, child.wait()) for name, child in children]
        record("search_pair_finished", jobs=exits)
        if any(code != 0 for _, code in exits):
            raise RuntimeError(f"search failed in {block}; no retry or subsequent validation")

    validation = "research_v4.validate_tan_v422_full_budget"
    run_logged("validation_prepare", validation, "prepare")
    run_logged("validation_run", validation, "run")
    run_logged("final_analysis", "research_v4.analyze_tan_v422_full_budget")
    record("complete", analysis=str(search.OUTPUT_ROOT / "analysis.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait-pid", action="append", type=int, required=True)
    args = parser.parse_args()
    try:
        main(args.wait_pid)
    except Exception as error:
        record("stopped", error_type=type(error).__name__, error=str(error))
        raise
