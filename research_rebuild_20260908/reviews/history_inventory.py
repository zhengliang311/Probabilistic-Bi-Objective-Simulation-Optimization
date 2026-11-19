"""Read-only scientific archive inventory; does not load checkpoints or run code."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib
import json
import os

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SKIP = {'.git', '.agents', '.codex', '__pycache__', '.pytest_cache', 'node_modules'}
counts, sizes, exts, errors = Counter(), Counter(), Counter(), []
groups = defaultdict(Counter)
for base, dirs, files in os.walk(ROOT, onerror=lambda e: errors.append({'path': e.filename, 'errno': e.errno})):
    dirs[:] = [d for d in dirs if d not in SKIP and not Path(base, d).is_symlink()]
    for name in files:
        path = Path(base, name)
        rel = path.relative_to(ROOT)
        if rel.parts[0] == 'research_rebuild_20260908':
            continue
        try:
            size = path.stat().st_size
        except OSError as exc:
            errors.append({'path': str(path), 'errno': exc.errno}); continue
        top = rel.parts[0] if len(rel.parts) > 1 else '[root files]'
        counts[top] += 1; sizes[top] += size; exts[path.suffix.lower() or '[none]'] += 1
        if top == 'Final_Submission' and len(rel.parts) > 2:
            groups['Final_Submission'][rel.parts[1]] += 1

code = ROOT / 'Final_Submission' / 'GPR_KG_Code'
summary = code / 'results/correctness_gate/protected_shared_formal_calibration_e43118d7_20260908/summary.json'
data = json.loads(summary.read_text(encoding='utf-8-sig'))
hash_checks = []
for rel, expected in data['implementation_sha256'].items():
    payload = (code / rel).read_bytes()
    actual = hashlib.sha256(payload).hexdigest()
    lf = hashlib.sha256(payload.replace(b'\r\n', b'\n')).hexdigest()
    hash_checks.append({'relative': rel, 'expected': expected, 'current_sha256': actual,
                        'raw_equal': actual == expected, 'lf_equal': lf == expected})

duplicate_checks = []
for path in sorted((ROOT / 'b4pb_primary_extract_20260824').rglob('*.json')):
    rel = path.relative_to(ROOT / 'b4pb_primary_extract_20260824')
    paired_rel = Path(str(rel).replace('post_c10_b4_phase_b_v0_primary_20260824',
                                      'post_c10_b4_phase_b_v0_reproduction_20260824'))
    peer = ROOT / 'b4pb_reproduction_extract_20260824' / paired_rel
    if not peer.is_file() or path.stat().st_size > 2000000:
        continue
    a, b = path.read_bytes(), peer.read_bytes()
    duplicate_checks.append({'relative': str(rel), 'same_bytes': a == b,
                             'sha256_primary': hashlib.sha256(a).hexdigest(),
                             'sha256_reproduction': hashlib.sha256(b).hexdigest()})

result = {'scope': 'accessible file metadata except hidden control/cache trees; no binary content audit',
          'file_count': sum(counts.values()), 'byte_count': sum(sizes.values()),
          'top_directories': [{'directory': k, 'files': counts[k], 'bytes': sizes[k]} for k in counts],
          'extensions': dict(exts.most_common()), 'final_submission_subtrees': dict(groups['Final_Submission']),
          'access_errors': errors, 'latest_implementation_hash_checks': hash_checks,
          'duplicate_json_checks': duplicate_checks,
          'duplicate_json_comparison_count': len(duplicate_checks),
          'duplicate_json_same_count': sum(x['same_bytes'] for x in duplicate_checks)}
(OUT / 'history_inventory.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({k: result[k] for k in ['file_count', 'byte_count', 'top_directories', 'extensions', 'duplicate_json_comparison_count', 'duplicate_json_same_count']}, ensure_ascii=False, indent=2))
