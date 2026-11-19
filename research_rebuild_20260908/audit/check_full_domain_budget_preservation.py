"""Read-only preservation check before the full-domain budget study."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
VALIDATION = ROOT/'audit/acceptance_gap_delivery_validation.json'
OUTPUT = ROOT/'audit/full_domain_budget_preservation_precheck.json'
ORIGINAL_ZIP = Path('C:/Users/Liang/Desktop/OR_ConsBiObjectives/OR_ConstrainedBiObjectives_研究重构与统一管线_v2.0_20260908.zip')
PREVIOUS_ARCHIVE = ROOT/'deliverables/OR_Research_Continuation_AcceptanceGap_20260910.zip'
PREVIOUS_ARCHIVE_SHA = 'fcf8e4436d4a7582ed6bf111d20c46fa0b1dcc52b780fb7bb7a3ea5baad6abf4'
EXPECTED_HEAD = '0dc83b5cb7465c1d17f3813c62040c0d832203bc'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    began = time.monotonic()
    old = json.loads(VALIDATION.read_text(encoding='utf-8'))
    assert old['status'] == 'passed' and old['current_plan'] == 'v3.14'
    known = dict(old['previous_artifacts_preserved'])
    for name, expected in old['file_sha256'].items():
        assert name not in known or known[name] == expected
        known[name] = expected
    assert 'README.md' in known and 'Review_and_Decisions.md' in known
    hashes = {}; byte_count = 0; raw_bytes = 0; raw_files = 0
    for name, expected in known.items():
        path = (ROOT/name).resolve()
        assert path.is_relative_to(ROOT.resolve())
        data = path.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        assert actual == expected, name
        hashes[name] = actual
        byte_count += len(data)
        if 'raw' in [p.lower() for p in path.parts]:
            raw_files += 1; raw_bytes += len(data)
    zip_sha = sha(ORIGINAL_ZIP)
    assert zip_sha == 'e9ab1c64d6ec527ed01520e3545633a936e7b822bfc8abdd4264b71487ca1475'
    archive_sha = sha(PREVIOUS_ARCHIVE)
    assert archive_sha == PREVIOUS_ARCHIVE_SHA
    sidecar = PREVIOUS_ARCHIVE.with_suffix('.zip.sha256').read_text(encoding='utf-8').split()
    assert sidecar == [PREVIOUS_ARCHIVE_SHA, PREVIOUS_ARCHIVE.name]
    repository = ROOT.parent/'Final_Submission'
    def git(*args):
        result = subprocess.run(['git', '-C', str(repository), *args], capture_output=True,
                                text=True, encoding='utf-8', check=True)
        return result.stdout.strip()
    head = git('rev-parse', 'HEAD')
    tracked = git('status', '--short', '--untracked-files=no')
    assert head == EXPECTED_HEAD == old['original_repository']['head']
    assert not tracked and not old['original_repository']['tracked_changes']
    result = {'status': 'passed', 'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_validation_path': VALIDATION.relative_to(ROOT).as_posix(),
        'source_validation_sha256': sha(VALIDATION),
        'previous_artifacts_manifest_entries': len(old['previous_artifacts_preserved']),
        'current_manifest_entries': len(old['file_sha256']), 'distinct_files_checked': len(hashes),
        'file_sha256': hashes, 'uninterpreted_file_bytes_hashed': byte_count,
        'raw_files_hashed_without_numeric_parsing': raw_files, 'raw_file_bytes_hashed': raw_bytes,
        'raw_response_values_parsed': 0, 'new_scalar_responses': 0, 'new_recommendations': 0,
        'original_zip': {'path': str(ORIGINAL_ZIP), 'sha256': zip_sha, 'bytes': ORIGINAL_ZIP.stat().st_size},
        'previous_archive_preserved': {'path': PREVIOUS_ARCHIVE.relative_to(ROOT).as_posix(),
            'sha256': archive_sha, 'bytes': PREVIOUS_ARCHIVE.stat().st_size},
        'initial_identity_selection_failure_record': 'audit/full_domain_budget_initial_preservation_failure.json',
        'original_repository': {'path': str(repository), 'head': head, 'tracked_changes': []},
        'audit_source_sha256': sha(Path(__file__)), 'elapsed_seconds': time.monotonic()-began}
    with OUTPUT.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in ('status', 'distinct_files_checked',
        'raw_files_hashed_without_numeric_parsing', 'raw_file_bytes_hashed', 'original_zip',
        'original_repository', 'elapsed_seconds')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
