#!/usr/bin/env python3
import importlib.metadata
import json
import os
import platform

import numpy as np
import psutil


python_processes = []
for process in psutil.process_iter(["pid", "name", "cpu_times", "create_time"]):
    try:
        if "python" in (process.info.get("name") or "").lower():
            times = process.info.get("cpu_times")
            python_processes.append({
                "pid": process.info["pid"],
                "name": process.info.get("name"),
                "cpu_seconds": None if times is None else times.user + times.system,
                "create_time": process.info.get("create_time"),
            })
    except (psutil.AccessDenied, psutil.NoSuchProcess):
        continue

try:
    disk_free = psutil.disk_usage("D:/").free
except (OSError, SystemError):
    disk_free = None

payload = {
    "hostname": platform.node(),
    "python": platform.python_version(),
    "python_executable": os.path.realpath(os.sys.executable),
    "numpy": np.__version__,
    "threadpoolctl": importlib.metadata.version("threadpoolctl"),
    "logical_cpus": psutil.cpu_count(logical=True),
    "physical_cpus": psutil.cpu_count(logical=False),
    "cpu_percent_per_logical": psutil.cpu_percent(interval=1.0, percpu=True),
    "memory_available": psutil.virtual_memory().available,
    "memory_total": psutil.virtual_memory().total,
    "disk_d_free": disk_free,
    "python_processes": sorted(python_processes, key=lambda item: item["pid"]),
}
print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
