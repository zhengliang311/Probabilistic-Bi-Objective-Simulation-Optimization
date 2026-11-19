"""Verify the transferred histories, then continue the fixed batch on CPU2."""

from contextlib import ExitStack
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"
from research_v4 import continue_tan_v422_full_budget as continuation


def main():
    logs = continuation.LOGS
    with (logs / "cpu2_verification.log").open("xb", buffering=0) as log:
        subprocess.run([sys.executable, "-u", str(Path(__file__).with_name("verify_saved_prefix.py"))],
                       cwd=ROOT, env=os.environ.copy(), stdout=log, stderr=log, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    receipt = {"host": platform.node(), "python": sys.executable,
               "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
               "physical_calls_before_server_search": 2538,
               "controller_pid": os.getpid(), "searches": {}}
    with ExitStack() as files:
        handles = {policy: files.enter_context((logs / f"cpu2_first_{policy}.log").open("xb", buffering=0))
                   for policy in ("G0", "G1")}
        for policy in ("G0", "G1"):
            command = [sys.executable, "-u", "-m", "research_v4.run_tan_v422_full_budget", "run",
                       "--problem", "RZDT1", "--geometry-seed", "2026100423", "--policy", policy,
                       "--stop", "4096"]
            child = subprocess.Popen(command, cwd=ROOT, env=os.environ.copy(), stdin=subprocess.DEVNULL,
                                     stdout=handles[policy], stderr=handles[policy], close_fds=True,
                                     creationflags=subprocess.CREATE_NO_WINDOW)
            receipt["searches"][policy] = {"pid": child.pid, "command": command}
        with (logs / "cpu2_search_launch.json").open("x", encoding="utf-8") as handle:
            json.dump(receipt, handle, indent=2)
        print(json.dumps(receipt), flush=True)
        continuation.main([value["pid"] for value in receipt["searches"].values()])


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"phase": "stopped", "error_type": type(error).__name__,
                          "error": str(error)}), flush=True)
        raise
