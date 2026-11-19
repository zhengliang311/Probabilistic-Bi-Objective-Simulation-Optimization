"""Byte-only preservation before public full-domain radial calibration."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
VALIDATION=ROOT/'audit/reliable_quantile_inversion_delivery_validation.json'
OUTPUT=ROOT/'audit/radial_quantile_preservation_precheck.json'
ARCHIVE=ROOT/'deliverables/OR_Research_Continuation_ReliableQuantileInversion_20260910.zip'
ARCHIVE_SHA='d5792684defd88bd54adb3602864a79ec71cd01026cbf887f9c3dccfd0a04384'
ORIGINAL=Path('C:/Users/Liang/Desktop/OR_ConsBiObjectives/OR_ConstrainedBiObjectives_研究重构与统一管线_v2.0_20260908.zip')
ORIGINAL_SHA='e9ab1c64d6ec527ed01520e3545633a936e7b822bfc8abdd4264b71487ca1475'
HEAD='0dc83b5cb7465c1d17f3813c62040c0d832203bc'


def digest(path):
    h=hashlib.sha256();size=0
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            h.update(block);size+=len(block)
    return h.hexdigest(),size


def main():
    if OUTPUT.exists():raise FileExistsError(OUTPUT)
    started=time.monotonic()
    manifest=json.loads(VALIDATION.read_text(encoding='utf-8'))
    assert manifest['status']=='passed' and manifest['current_plan']=='v3.19'
    previous=manifest['previous_artifacts_preserved'];current=manifest['file_sha256']
    assert len(previous)==5801 and len(current)==110
    known=dict(previous);overlap=0
    for name,expected in current.items():
        if name in known:
            overlap+=1;assert known[name]==expected,name
        known[name]=expected
    assert 'README.md' in known and 'Review_and_Decisions.md' in known
    hashes={};total_bytes=raw_files=raw_bytes=0
    for name,expected in known.items():
        path=(ROOT/name).resolve();assert path.is_relative_to(ROOT.resolve()),name
        actual,size=digest(path);assert actual==expected,name
        hashes[name]=actual;total_bytes+=size
        if 'raw' in [part.lower() for part in path.parts]:raw_files+=1;raw_bytes+=size
    archive_hash,archive_bytes=digest(ARCHIVE)
    assert archive_hash==ARCHIVE_SHA and archive_bytes==744984656
    assert ARCHIVE.with_suffix('.zip.sha256').read_text(encoding='utf-8').split()==[ARCHIVE_SHA,ARCHIVE.name]
    original_hash,original_bytes=digest(ORIGINAL)
    assert original_hash==ORIGINAL_SHA and original_bytes==111488
    repo=ROOT.parent/'Final_Submission'
    def git(*args):
        return subprocess.run(['git','-C',str(repo),*args],capture_output=True,text=True,encoding='utf-8',check=True).stdout.strip()
    head=git('rev-parse','HEAD');tracked=git('status','--short','--untracked-files=no')
    assert head==HEAD==manifest['original_repository']['head'] and not tracked
    assert not manifest['original_repository']['tracked_changes']
    result={
        'status':'passed','checked_at_utc':datetime.now(timezone.utc).isoformat(),
        'source_validation_path':VALIDATION.relative_to(ROOT).as_posix(),'source_validation_sha256':digest(VALIDATION)[0],
        'previous_artifacts_manifest_entries':len(previous),'current_manifest_entries':len(current),
        'overlapping_manifest_paths':overlap,'distinct_files_checked':len(hashes),'file_sha256':hashes,
        'uninterpreted_file_bytes_hashed':total_bytes,'raw_files_hashed_without_numeric_parsing':raw_files,
        'raw_file_bytes_hashed':raw_bytes,'raw_response_values_parsed':0,'performance_results_parsed':0,
        'new_scalar_responses':0,'new_statistical_fits':0,'new_recommendations':0,'rng_calls':0,
        'previous_archive_preserved':{'path':ARCHIVE.relative_to(ROOT).as_posix(),'sha256':archive_hash,'bytes':archive_bytes},
        'original_zip':{'path':str(ORIGINAL),'sha256':original_hash,'bytes':original_bytes},
        'original_repository':{'path':str(repo),'head':head,'tracked_changes':[]},
        'audit_source_sha256':digest(Path(__file__))[0],'elapsed_seconds':time.monotonic()-started}
    with OUTPUT.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps({key:value for key,value in result.items() if key!='file_sha256'},ensure_ascii=False))


if __name__=='__main__':main()
