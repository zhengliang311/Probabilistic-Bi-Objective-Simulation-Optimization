## FH-HetKG v7 build completed

Implemented all nine requested Python files, including the 12 registered variants, shared finite experiment, Path A stopping controller, Path B contingent portfolio, continuous tilt inference, deterministic-objective handling, and cluster tooling.

- [v7 implementation](./s_hetmoo_2026/s_hetmoo_v7/)
- [Cluster builders and analyzer](./s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/)
- [Verification suite](./s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py)

**40 tests passed, zero warnings. Both controllers met the local timing target. All 14 protected directories remain unchanged.**

### 1. Mathematical verification

| Verification | Result |
|---|---|
| Path A, 165 states versus 9,841 ordered nodes | Exact difference `0.0` |
| Forced-duration tower identities | `< 1e-13` |
| Path A LP supremum bound | PASS |
| Path B exhaustive enumeration | 1,320 branches, error `< 1e-12` |
| Path B fractional-job LP certificate | PASS |
| Zero-tilt marginal score and Fisher limit | PASS |
| Gaussian block scale information | PASS |
| Compressed likelihood at λ = 0, 0.35, 1 | PASS |
| Admission witness 1 | `0.50358088` |
| Admission witness 2 | `0.73346353` |
| Kernel boundaries and deterministic auto-reversion | PASS |
| Minimax anchors and basis lock | PASS |
| Singleton zero-baseline log preservation | PASS |
| Accounting across all 12 variants | PASS |
| Seed rejection and numerical rollback | PASS |

Both requested admission witnesses agree with independent quadrature within `1e-6`, with zero erroneous `.75` crossings.

### 2. Local B=800 timing

Seed `100`, single-threaded BLAS. Times are optimizer wall seconds.

| Problem | FH-HetKG | FH-HetKG-TwoSite |
|---|---:|---:|
| ED-Staff-24 | 66.6191 | 62.0705 |
| Microgrid-BESS-24 | 54.4136 | 43.7877 |
| Het-RZDT2 | 20.3580 | 17.4482 |
| **Pooled mean** | **47.1302** | **41.1022** |
| Target `< 100 s` | **PASS** | **PASS** |

All six runs delivered exactly 800 evaluations. Both support-failure and rebuild-interruption counts were zero throughout.

### 3. Commands and outputs

**Test suite**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_ADDOPTS='-p no:cacheprovider'
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
pytest s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py -v
```

```text
collecting ... collected 40 items
============================= 40 passed in 36.52s =============================
```

Exit code `0`. Zero warnings.

**Identification panel**

```powershell
python -B s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/build_v7_ident_pilot.py
```

```text
ident_panel_360.json: 360 runs, 9 cells, 24 Slurm shards
SOURCE_MANIFEST_SHA256.json: 55/55 frozen dependency hashes match, 55 tracked files, 9 v7 files pending tracking
V7_SOURCE_SHA256 = 304c77a459a266c7b5ad7b3c352a55681c2ecbe238444c82b81524412c6b2647
In-memory build only. No files written.
```

**Full development panel**

```powershell
python -B s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/build_v7_dev_pilot.py
```

```text
dev_panel_960.json: 960 runs, 17 cells, 60 Slurm shards
SOURCE_MANIFEST_SHA256.json: 55/55 frozen dependency hashes match, 55 tracked files, 9 v7 files pending tracking
V7_SOURCE_SHA256 = 304c77a459a266c7b5ad7b3c352a55681c2ecbe238444c82b81524412c6b2647
In-memory build only. No files written.
```

Both builders exited `0`. The full analyzer expects 960 new runs and 510 frozen comparator runs.

**Timing command**

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
@'
import sys, numpy as np
sys.path.insert(0,"s_hetmoo_2026")
from s_hetmoo_v7.runner_v7 import _build_problem,environment,FHHetKGOptimizer,FHHetKGConfig,FH_HETKG_V7_VARIANTS
print(environment(),flush=True)
for method in ["FH-HetKG","FH-HetKG-TwoSite"]:
    times=[]
    for name in ["ED-Staff-24","Microgrid-BESS-24","Het-RZDT2"]:
        cfg=FHHetKGConfig(total_budget=800,**FH_HETKG_V7_VARIANTS[method])
        r=FHHetKGOptimizer(_build_problem(name),cfg).run(100)
        e=r.extra
        paid=sum(j["delivered"] for j in e["per_decision"])+e["n_audits"]+r.n_init_evals
        assert r.total_evals==paid==800 and e["committed_block_hist"]==e["delivered_block_hist"]
        times.append(r.wall_time_sec)
        print(method,name,paid,r.wall_time_sec,r.n_admitted,e["support_failure_count"],e["rebuild_interrupt_count"],e["det_obj_active"],e["lambda_final"],e["wall_breakdown"],flush=True)
    print(method,"pooled",np.mean(times),flush=True)
'@ | python -B -
```

```text
FH-HetKG pooled 47.13022239999069
FH-HetKG-TwoSite pooled 41.102151799985826
```

Exit code `0`. Windows 11, Python 3.13.12, NumPy 2.4.3, SciPy 1.17.1, OpenBLAS Haswell, one thread per BLAS library.

**File isolation**

```powershell
git diff --name-only
```

Exit code `0`. The unrestricted diff reported the pre-existing `workflow/ROADMAP.md` change and 62 permission-denied entries in historical result archives. A separate HEAD comparison restricted to the 14 protected directories returned empty output. Their three pre-existing untracked source bundles remain unchanged.

### 4. Scope and remaining validation

The finite experiment uses 24 constraint atoms and up to nine objective atoms. Exact stopping and portfolio results apply to the retained finite menu. Admission integration also includes a conditional correction for narrow scale uncertainty, which resolved an additional threshold-crossing witness.

The nine-file whitelist requires in-memory panel builds. Export is available through `--output-dir` once the v7 sources are Git-tracked. No manifest artifacts, Git commits, remote submissions, or blind-seed simulations were created.

**The local implementation and numerical prerequisites pass.** Independent audit, Phase-1 identification, and empirical G1–G5 validation remain pending. The blind split remains sealed.

