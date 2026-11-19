"""Finish the predeclared second-seed Tan panel after matching first arms finish."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from time import sleep

from .analyze_tan_prospective_panel import analyze


ROOT = Path(__file__).resolve().parents[1]


def _source(value):
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def _completed(source):
    summary = source / "summary.json"
    if not summary.exists():
        return False
    row = json.loads(summary.read_text(encoding="utf-8"))
    if (row["status"] != "paused_learning" or row["completed"] != 257
            or row["attempted"] != 257 or row["validation_calls"] != 0):
        raise RuntimeError(f"unexpected completed arm: {source}")
    return True


def run(manifest, analysis_output, status_path):
    rows = json.loads(Path(manifest).read_text(encoding="utf-8"))["pairs"]
    first = {(row["problem"], rule): _source(row[rule]) for row in rows
             if row["seed"] == 2026092701 for rule in ("baseline", "candidate")}
    second = [(row["problem"], rule, _source(row[rule])) for row in rows
              if row["seed"] == 2026092702 for rule in ("baseline", "candidate")]
    sources = [_source(row[rule]) for row in rows for rule in ("baseline", "candidate")]
    logs = ROOT / "outputs" / "tan_prospective_batch_logs_20260927"
    logs.mkdir(exist_ok=True)
    started = {}
    while True:
        for problem, rule, source in second:
            if source.exists() or not _completed(first[problem, rule]):
                continue
            args = [sys.executable, "-X", "utf8", "-m", "research_v4.run_tan_kg_pilot",
                    str(source), "--problem", problem, "--seed", "2026092702",
                    "--new-learning-calls", "129", "--kg-numeric-rule", "explicit_active",
                    "--all-zero-paired-fallback"]
            if rule == "candidate":
                args.extend(("--candidate-rule", "coordinate", "--shortlist-rule", "terminal_support"))
            name = f"{problem}_2026092702_{rule}"
            stdout = (logs / f"{name}.out").open("w", encoding="utf-8")
            stderr = (logs / f"{name}.err").open("w", encoding="utf-8")
            env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
            process = subprocess.Popen(args, cwd=ROOT, env=env, stdout=stdout, stderr=stderr,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            started[name] = (process, stdout, stderr)
            print(f"started {name}, pid={process.pid}", flush=True)
        for name, (process, stdout, stderr) in list(started.items()):
            if process.poll() is not None:
                stdout.close()
                stderr.close()
                if process.returncode != 0:
                    raise RuntimeError(f"{name} failed with exit {process.returncode}; inspect {logs}")
                del started[name]
                print(f"completed {name}", flush=True)
        for source in sources:
            if (source / "failure.json").exists():
                raise RuntimeError(f"physical or numerical failure: {source}")
        finished = sum(_completed(source) for source in sources)
        status_path.write_text(json.dumps({"completed_arms": finished, "total_arms": 12,
                                           "running_second_seed": sorted(started),
                                           "analysis_complete": False}, indent=2), encoding="utf-8")
        if finished == 12:
            break
        sleep(30)
    result = analyze(manifest, analysis_output)
    status_path.write_text(json.dumps({"completed_arms": 12, "total_arms": 12,
                                       "analysis_complete": True,
                                       "paired_summary": result["paired_summary"]}, indent=2),
                           encoding="utf-8")
    print(f"analysis complete: {analysis_output}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("analysis_output", type=Path)
    parser.add_argument("status_path", type=Path)
    args = parser.parse_args()
    run(args.manifest, args.analysis_output, args.status_path)
