#!/usr/bin/env bash
set -euo pipefail

PARENT=/home/erzhu419/shetmoo_venv
CHILD=/home/erzhu419/shetmoo_revision_20261124/compute_venv
SOURCE=/home/erzhu419/shetmoo_revision_20261124/source
RECEIPT=/home/erzhu419/shetmoo_revision_20261124/gpu2_compute_aligned_environment.json

# Reuse existing heavy packages without changing the analysis environment.
"$PARENT/bin/python" -m venv --system-site-packages "$CHILD"
PARENT_SITE=$("$PARENT/bin/python" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
CHILD_SITE=$("$CHILD/bin/python" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
printf '%s\n' "$PARENT_SITE" > "$CHILD_SITE/shetmoo_parent_venv.pth"

# Install into the child even when an inherited distribution is already visible.
# --ignore-installed avoids uninstalling packages belonging to the parent.
"$CHILD/bin/python" -m pip install --disable-pip-version-check --no-deps --ignore-installed \
    numpy==2.0.2 scipy==1.14.1

"$CHILD/bin/python" - <<'PY'
import json
from pathlib import Path
import sys
import numpy
import scipy

prefix = Path(sys.prefix).resolve()
assert str(prefix) == "/home/erzhu419/shetmoo_revision_20261124/compute_venv", prefix
versions = {}
for module, expected in ((numpy, "2.0.2"), (scipy, "1.14.1")):
    assert module.__version__ == expected, (module.__name__, module.__version__, expected)
    location = Path(module.__file__).resolve()
    assert prefix in location.parents, (module.__name__, location)
    versions[module.__name__] = {"version": module.__version__, "path": str(location)}
print(json.dumps({"compute_prefix": str(prefix), "aligned_packages": versions}), flush=True)
PY

cd "$SOURCE"
"$CHILD/bin/python" -u cluster/revision_20261124/preflight.py --root "$SOURCE" --out "$RECEIPT"
