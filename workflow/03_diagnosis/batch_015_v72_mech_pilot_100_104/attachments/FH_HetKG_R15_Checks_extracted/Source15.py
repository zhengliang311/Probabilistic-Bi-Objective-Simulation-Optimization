"""Byte-level checks against the pinned release, including the three uploaded copies."""
import sys, pathlib, json, hashlib
root=pathlib.Path(sys.argv[1])
src=root/'s_hetmoo_2026'
batch=root/'workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104'
manifest=json.loads((src/'cluster/fh_hetkg_v7_2_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
entries={k:v for k,v in manifest.items() if '/' in k}
actual={k:sha(src/k) for k in entries}
assert entries==actual and len(entries)==65
active={k:v for k,v in actual.items() if k.startswith('s_hetmoo_v7_2/')}
assert len(active)==6
binding=hashlib.sha256(json.dumps(active,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert binding==manifest['v72_source_sha256']=='e4ee7ac312e4b6cd7b7c8e8160a0313938f973117e1b38b7af4593a8b51eb645'
print(len(entries),'hashes and six-file source binding verified',binding)
for k,v in [('05_plan_fidelity_and_integrity_audit.md','3a5c8a0361bea68681877dc830435e9ed784fe3cb6edb7850c3cd60d1fbc0ea5'),
            ('hpc_summary/V7_2_MECH_GATE_REPORT.md','e8052894fc5efa426394795300bc261d1d0ad570727e343facf3d30f9c980a00'),
            ('hpc_summary/v7_2_mech_factorial.csv','742d044b6346faa4eb2c083ff6fe50e373d07b3904957f1ceff3f2a94dd8a6a6')]:
    assert sha(batch/k)==v
    print(k,'matches uploaded digest')
