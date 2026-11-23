"""Collect original scheduler exit records in one gateway connection."""
import base64
import json
import shlex
import subprocess
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
STATE = Path("C:/Users/Liang/Documents/Codex/tools/scheduleurm/state/queue.json")
tasks = [t for t in json.loads(STATE.read_text(encoding="utf-8"))["tasks"]
         if t.get("status") == "running"
         and str(t.get("signature", "")).startswith("S-HetMOO-Revision-20261123/wave")]
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
snapshot_path = BASE / ("terminal_snapshot_" + stamp + ".json")
snapshot_path.write_text(json.dumps({"tasks": tasks}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
targets = [{k: t.get(k) for k in ("id", "node", "exit_status_path", "exit_status_token", "log_path")} for t in tasks]

NODE = r'''
import json
from pathlib import Path
out=[]
for task in TASKS:
    row={'id':task['id'],'node':task['node'],'exit_status_path':task['exit_status_path'],'expected_token':task['exit_status_token']}
    try:
        path=Path(task['exit_status_path'])
        row['exit_text']=path.read_text()[:1024] if path.exists() else None
        if row['exit_text'] is not None:
            log=Path(task['log_path'])
            row['log_size']=log.stat().st_size if log.exists() else 0
            with log.open('rb') as stream:
                stream.seek(max(0,row['log_size']-4096))
                row['tail']=stream.read(4096).decode('utf-8','replace')
    except Exception as exc:
        row['error']=type(exc).__name__+': '+str(exc)[:250]
    out.append(row)
print(json.dumps(out))
'''
GATEWAY = r'''
import base64,json,shlex,subprocess
tasks=TASKS
template=NODE_SOURCE
out=[]
for node in sorted({t['node'] for t in tasks}):
    selected=[t for t in tasks if t['node']==node]
    source=template.replace('TASKS',repr(selected),1)
    encoded=base64.b64encode(source.encode()).decode()
    command='/home/zhengliang01/shetmoo_venv/bin/python -c '+shlex.quote('import base64;exec(base64.b64decode('+repr(encoded)+'))')
    inner='su zhengliang01 -s /bin/bash -c '+shlex.quote(command)
    try:
        p=subprocess.run(['sudo','-n','/usr/bin/ssh',node,'-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=10',inner],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True,timeout=35)
        row={'node':node,'returncode':p.returncode,'stderr':p.stderr[-500:]}
        if p.returncode==0: row['tasks']=json.loads(p.stdout)
    except Exception as exc:
        row={'node':node,'error':type(exc).__name__+': '+str(exc)[:250]}
    out.append(row)
print(json.dumps(out))
'''
source = GATEWAY.replace("TASKS", repr(targets), 1).replace("NODE_SOURCE", repr(NODE), 1)
command = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-J", "scheduleurm-gpu1",
           "zhengliang01@202.197.46.16", "/home/zhengliang01/shetmoo_venv/bin/python -"]
p = subprocess.run(command, input=source, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=280)
record = {"observed_at": datetime.now().astimezone().isoformat(), "snapshot": snapshot_path.name,
          "outer_returncode": p.returncode, "outer_stderr": p.stderr[-800:]}
if p.returncode == 0:
    record["nodes"] = json.loads(p.stdout)
path = BASE / ("terminal_evidence_" + stamp + ".json")
path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"evidence": path.name, "outer_returncode": p.returncode,
                  "targets": len(targets), "nodes": [{"node": n["node"], "returncode": n.get("returncode"),
                  "exit_records": sum(t.get("exit_text") is not None for t in n.get("tasks", [])),
                  "error": n.get("error")} for n in record.get("nodes", [])]}))
