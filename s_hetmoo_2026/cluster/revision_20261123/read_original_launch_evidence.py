"""Read original launch evidence through one gateway connection; run no experiments."""
import base64
import argparse
import json
import shlex
import subprocess
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("task_file", type=Path)
parser.add_argument("output_file", type=Path)
args = parser.parse_args()
TASKS = json.loads(args.task_file.read_text(encoding="utf-8"))["tasks"]

NODE_CODE = r'''
import json, os
from pathlib import Path
tasks = TASK_DATA
matches = {t['id']: [] for t in tasks}
unreadable = []
uid = os.getuid()
for proc in Path('/proc').iterdir():
    if not proc.name.isdigit():
        continue
    try:
        if proc.stat().st_uid != uid:
            continue
        cmd = (proc/'cmdline').read_bytes().replace(b'\0', b' ').decode('utf-8', 'replace')
        raw = (proc/'environ').read_bytes().split(b'\0')
        env = {}
        for value in raw:
            if value.startswith((b'SCHEDULEURM_TASK_ID=', b'SCHEDULEURM_LAUNCH_TOKEN=')):
                key, val = value.split(b'=', 1)
                env[key.decode()] = val.decode('utf-8', 'replace')
        for task in tasks:
            tag = task['signature'].split('/')[-1]
            if (env.get('SCHEDULEURM_TASK_ID') == task['id']
                    or env.get('SCHEDULEURM_LAUNCH_TOKEN') == task['launch_token']
                    or ('cluster.shard_worker' in cmd and tag in cmd)):
                pid = int(proc.name)
                stat = (proc/'stat').read_text().rsplit(')', 1)[1].split()
                status = (proc/'status').read_text().splitlines()
                rss_kb = next((int(s.split()[1]) for s in status if s.startswith('VmRSS:')), 0)
                matches[task['id']].append({'pid': pid, 'task_id': env.get('SCHEDULEURM_TASK_ID'),
                    'launch_token': env.get('SCHEDULEURM_LAUNCH_TOKEN'), 'command': cmd[:1200],
                    'sid': os.getsid(pid), 'pgid': os.getpgid(pid), 'state': stat[0],
                    'start_ticks': int(stat[19]), 'rss_mb': rss_kb//1024, 'pcpu': 0.0})
    except (FileNotFoundError, ProcessLookupError):
        continue
    except PermissionError:
        unreadable.append(int(proc.name))
rows = []
for task in tasks:
    evidence = {}
    for label, value in [('exit', task['exit_status_path']), ('launch', task['exit_status_path']+'.launch'), ('log', task['log_path'])]:
        path = Path(value)
        evidence[label] = {'exists': path.exists(), 'bytes': path.stat().st_size if path.exists() else 0}
        if label in ('exit', 'launch') and path.exists():
            evidence[label]['text'] = path.read_text()[:2048]
    _, wave, tag = task['signature'].split('/')
    folder = Path('/home/zhengliang01/shetmoo_revision_20261123_results') / wave
    items = folder/(tag+'.items')
    evidence['state_dir_exists'] = items.exists()
    evidence['item_file_count'] = sum(1 for _ in items.iterdir()) if items.exists() else 0
    evidence['flat_files'] = [p.name for p in folder.glob(tag+'.*') if p.is_file()]
    rows.append({'id': task['id'], 'node': task['node'], 'launch_token': task['launch_token'],
        'matching_processes': matches[task['id']], 'files': evidence})
print(json.dumps({'hostname': os.uname().nodename, 'uid': uid, 'unreadable_owned_processes': unreadable, 'tasks': rows}))
'''

GATEWAY_CODE = r'''
import base64, json, shlex, subprocess
tasks = TASK_DATA
node_template = NODE_TEMPLATE
results = []
for node in sorted({t['node'] for t in tasks}):
    selected = [t for t in tasks if t['node'] == node]
    source = node_template.replace('TASK_DATA', repr(selected), 1)
    encoded = base64.b64encode(source.encode()).decode()
    command = "/home/zhengliang01/shetmoo_venv/bin/python -c " + shlex.quote("import base64;exec(base64.b64decode("+repr(encoded)+"))")
    inner = "su zhengliang01 -s /bin/bash -c " + shlex.quote(command)
    try:
        proc = subprocess.run(['sudo', '-n', '/usr/bin/ssh', node, '-o', 'BatchMode=yes',
            '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=10', inner],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True, timeout=35)
        row = {'node': node, 'returncode': proc.returncode, 'stderr': proc.stderr[-500:]}
        if proc.returncode == 0:
            row['evidence'] = json.loads(proc.stdout)
        else:
            row['stdout'] = proc.stdout[-500:]
    except Exception as exc:
        row = {'node': node, 'error': type(exc).__name__ + ': ' + str(exc)[:300]}
    results.append(row)
print(json.dumps(results))
'''

source = GATEWAY_CODE.replace("TASK_DATA", repr(TASKS), 1).replace("NODE_TEMPLATE", repr(NODE_CODE), 1)
payload = base64.b64encode(source.encode()).decode()
remote = "/home/zhengliang01/shetmoo_venv/bin/python -c " + shlex.quote("import base64;exec(base64.b64decode(" + repr(payload) + "))")
command = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-J", "scheduleurm-gpu1",
           "zhengliang01@202.197.46.16", remote]
process = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=280)
record = {"observed_at": datetime.now().astimezone().isoformat(), "outer_returncode": process.returncode,
          "outer_stderr": process.stderr[-800:]}
if process.returncode == 0:
    record["nodes"] = json.loads(process.stdout)
else:
    record["outer_stdout"] = process.stdout[-800:]
path = args.output_file
path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"outer_returncode": process.returncode, "nodes": [
    {"node": n["node"], "returncode": n.get("returncode"), "error": n.get("error"),
     "task_count": len(n.get("evidence", {}).get("tasks", [])),
     "matching_processes": sum(len(t["matching_processes"]) for t in n.get("evidence", {}).get("tasks", [])),
     "unreadable_owned_processes": n.get("evidence", {}).get("unreadable_owned_processes")}
    for n in record.get("nodes", [])]}, ensure_ascii=False))
