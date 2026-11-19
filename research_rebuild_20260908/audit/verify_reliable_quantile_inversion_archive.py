"""Verify current entry points in the newly built, fully checked handoff archive."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT/'deliverables/OR_Research_Continuation_ReliableQuantileInversion_20260910.zip'
CRITICAL = (
    'README.md', 'Review_and_Decisions.md', 'Research_Plan_v3.19.md', 'Unified_Pipeline_v3.19.md',
    'Progress_20260910_ReliableQuantileInversion.md',
    'outputs/reliable_quantile_inversion_summary/REPORT.md',
    'reviews/reliable_quantile_inversion_budget_review.md',
    'audit/reliable_quantile_inversion_delivery_validation.json',
)


def sha_file(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    output=ARCHIVE.with_suffix('.verification.json')
    if output.exists():
        raise FileExistsError(output)
    digest=sha_file(ARCHIVE)
    assert ARCHIVE.with_suffix('.zip.sha256').read_text(encoding='utf-8').split()==[digest,ARCHIVE.name]
    prefix=ROOT.name+'/'
    with zipfile.ZipFile(ARCHIVE) as package:
        manifest=json.loads(package.read(prefix+'audit/delivery_manifest.json'))
        expected={row['path']:row for row in manifest['files']}
        assert len(expected)==manifest['file_count_excluding_manifest']
        assert len(package.namelist())==len(expected)+1
        checked={}
        for name in CRITICAL:
            data=package.read(prefix+name)
            archived=hashlib.sha256(data).hexdigest()
            assert archived==expected[name]['sha256']==sha_file(ROOT/name),name
            checked[name]=archived
    record=dict(status='passed',checked_at_utc=datetime.now(timezone.utc).isoformat(),
                archive=str(ARCHIVE),archive_bytes=ARCHIVE.stat().st_size,archive_sha256=digest,
                entries_including_manifest=len(expected)+1,current_critical_files_checked=checked,
                all_entry_digest_readback_scope='Performed by unchanged build_delivery.py before emitting successful completion; this additional check compares eight current files.',
                verification_script_sha256=sha_file(Path(__file__)),submission_ready=False)
    with output.open('x',encoding='utf-8') as stream:
        json.dump(record,stream,ensure_ascii=False,indent=2)
    print(json.dumps(record,ensure_ascii=False))


if __name__=='__main__':
    main()
