"""Extract the uploaded batch and detach its verified CPU2 continuation."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile


root = Path(r"D:\OR_Research_Rebuild_20260930")
workspace = root / "research_rebuild_20260908"
result = {"success": False, "new_physical_calls_in_preparation": 0}
try:
    archive = root / "v422_cpu2_migration.zip"
    if archive.stat().st_size != 21074457:
        raise ValueError("archive upload is incomplete")
    workspace.mkdir()
    with zipfile.ZipFile(archive) as bundle:
        if len(bundle.infolist()) != 7558:
            raise ValueError("uploaded archive file count differs")
        bundle.extractall(workspace)
    destination = workspace / "audit/v422_cpu2_migration_20260930/run_verified_batch.py"
    shutil.copyfile(root / "run_verified_batch.py", destination)
    environment = os.environ.copy()
    environment.update({name: "1" for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")})
    logpath = workspace / "outputs/tan_v422_full_budget_20260930/continuation/cpu2_dispatcher.log"
    with logpath.open("xb", buffering=0) as log:
        child = subprocess.Popen([str(root / "venv/Scripts/python.exe"), "-u", str(destination)],
                                 cwd=workspace, env=environment, stdin=subprocess.DEVNULL,
                                 stdout=log, stderr=log, close_fds=True,
                                 creationflags=0x00000008 | 0x00000200 | 0x01000000 | 0x08000000)
    result.update(success=True, controller_pid=child.pid, workspace=str(workspace), log=str(logpath),
                  recorded_at_utc=datetime.now(timezone.utc).isoformat())
except Exception as error:
    result.update(error_type=type(error).__name__, error=str(error))
    raise
finally:
    with (root / "preparation_result.json").open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result), flush=True)
