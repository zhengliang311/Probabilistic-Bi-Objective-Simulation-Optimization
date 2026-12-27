"""Correct only the never-started review task's local-only prerequisite metadata."""
import os
import sys

os.environ["SCHEDULEURM_STATE_DIR"] = r"C:\Users\Liang\Documents\Codex\tools\scheduleurm\state"
os.environ["SCHEDULEURM_NODES_FILE"] = r"C:\Users\Liang\Documents\Codex\tools\scheduleurm\state\nodes.json"
sys.path.insert(0, r"C:\Users\Liang\Documents\Codex\tools\scheduleurm\venv\Lib\site-packages\scheduleurm\skill")
import scheduler

with scheduler.state_lock(timeout_s=45):
    state = scheduler.load_state()
    task = next(t for t in state["tasks"] if t["id"] == "t43690")
    assert task["status"] == "queued" and task.get("started_at") is None and not task.get("remote_pids"), "Task has started; leave unchanged"
    assert task["signature"] == "S-HetMOO/review_b72d1f1/trace_cost_and_sensitivity"
    task["wait_for_files"] = []
    task["skip_launch_staging"] = True
    scheduler.save_state(state)
    print("t43690: cleared local-only wait_for_files after remote dependency verification; used manually staged isolated script; same identity")
