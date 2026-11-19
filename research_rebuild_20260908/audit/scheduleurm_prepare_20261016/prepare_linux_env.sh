#!/usr/bin/env bash
set -euo pipefail
root="$1"
base_python="$2"
mkdir -p "$root/tmp" "$root/pip-cache" "$root/results/environment"
export TMPDIR="$root/tmp" PIP_CACHE_DIR="$root/pip-cache"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"$base_python" -m venv "$root/venv"
"$root/venv/bin/python" -m pip install --disable-pip-version-check -r "$root/requirements-linux.txt"
"$root/venv/bin/python" -m pip check
cd "$root/project"
"$root/venv/bin/python" - "$root/results/environment/environment_ready.json" <<'PY'
from datetime import datetime, timezone
import importlib
import json
from pathlib import Path
import platform
import sys
import numpy
import scipy
import psutil

modules = ["run_tan_v422_full_budget", "validate_tan_v422_full_budget",
           "analyze_tan_v422_full_budget", "analyze_tan_pareto_difference"]
for module in modules:
    importlib.import_module("research_v4." + module)
record = {"host": platform.node(), "python": platform.python_version(),
          "executable": sys.executable, "numpy": numpy.__version__,
          "scipy": scipy.__version__, "psutil": psutil.__version__,
          "project": str(Path.cwd()), "imported_modules": modules,
          "completed_at_utc": datetime.now(timezone.utc).isoformat(),
          "new_simulation_calls": 0, "status": "environment_ready",
          "scope": "dependency installation and module import only"}
Path(sys.argv[1]).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
print(json.dumps(record), flush=True)
PY
