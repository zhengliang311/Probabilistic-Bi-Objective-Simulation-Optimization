"""Verify the 64 source/dependency entries. Environment is metadata."""
from pathlib import Path
import sys,json,hashlib
p=Path(sys.argv[1])/'s_hetmoo_2026'
m=json.loads((p/'cluster/fh_hetkg_v7_1_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
m.pop('environment')
if m.pop('v71_source_sha256')!='3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134':
    raise ValueError('Unexpected manifest')
bad=[k for k,h in m.items() if not (p/k).is_file() or hashlib.sha256((p/k).read_bytes()).hexdigest()!=h]
if bad or len(m)!=64:raise ValueError(bad)
print('64/64 matched')
