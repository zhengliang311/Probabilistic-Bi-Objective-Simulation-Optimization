"""Record the actual complete regression test run and its source identities."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    destination = ROOT / 'audit/reliable_quantile_inversion_pytest_result.json'
    if destination.exists():
        raise FileExistsError('The formal complete regression test result already exists')
    sources = sorted({p for folder in ('research_v3', 'tests')
                      for p in (ROOT / folder).rglob('*.py') if '__pycache__' not in p.parts})
    before = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    command = [sys.executable, '-X', 'utf8', '-m', 'pytest', 'tests', 'research_v3/tests',
               '-q', '-p', 'no:cacheprovider']
    started = time.perf_counter()
    result = subprocess.run(command, cwd=ROOT, text=True, encoding='utf-8',
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed = time.perf_counter() - started
    changed = [name for name, digest in before.items()
               if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    matches = re.findall(r'(\d+) passed', result.stdout)
    passed = int(matches[-1]) if matches else 0
    success = result.returncode == 0 and not changed and passed >= 1054
    record = {
        'status': 'passed' if success else 'failed_preserved',
        'completed_at_utc': datetime.now(timezone.utc).isoformat(),
        'command': command, 'exit_code': result.returncode,
        'passed': passed, 'wall_seconds': elapsed,
        'source_hashes': before, 'sources_changed_during_tests': changed,
        'full_output': result.stdout,
        'formal_two_geometry_integrals_executed_by_this_command': 0,
    }
    if not success:
        destination = ROOT / ('audit/reliable_quantile_inversion_pytest_failed_' + str(time.time_ns()) + '.json')
    with destination.open('x', encoding='utf-8') as handle:
        json.dump(record, handle, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({k: record[k] for k in ('status', 'passed', 'wall_seconds', 'exit_code')}))
    if not success:
        print(result.stdout)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
