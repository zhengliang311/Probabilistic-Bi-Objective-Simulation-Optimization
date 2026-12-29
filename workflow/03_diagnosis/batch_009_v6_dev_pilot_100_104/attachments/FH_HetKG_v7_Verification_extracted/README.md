# Round 9 FH-HetKG v7 verification materials

Use a clean Linux checkout at 5865618b7cfdc79cda472fe8cc6243f77a5500f4 of [the project](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization). Run the commands below from the extracted directory with assertions enabled and a local absolute path for ROOT. Keep original line endings for source hashes. No project files need editing. The main check tests the source digest, published summary statistics and exact finite examples. It does not access the private cluster shards.

```bash
ROOT=/path/to/repo
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B FH_HetKG_v7_Checks.py "$ROOT"
```

With the two companion scripts in this directory this includes numerical admission, projection, conditional information and continuous recourse witnesses. The main file also works by itself, with the two companion sections omitted. The missing engineering_cases/ed24_pilot_summary.json is reported as missing on GitHub. If available, it is checked against the original hash. The audit does not fabricate the missing file. Use the original source files from the repository. This archive contains only review materials.

## Local diagnostics

The first environment used Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. The second used Python 3.13.5, NumPy 2.4.3 and SciPy 1.17.1. Install threadpoolctl, pytest and the repository's simulation dependencies. The scripts do not depend on local workspace paths. In-memory instrumentation vanishes on process exit. Local trajectories are sensitive to the numerical environment. JSON and test logs in replay/ preserve the observed results, including failures. Do not overwrite them when reproducing.

```bash
python -B ed_prefix.py "$ROOT"
python -B FH_HetKG_v7_Skew_Replay.py "$ROOT" 103
python -B FH_HetKG_v7_Skew_Replay.py "$ROOT" 104
python -B fixture_check.py "$ROOT"
(cd "$ROOT/s_hetmoo_2026" && python -B -m pytest -p no:cacheprovider -q s_hetmoo_v6/test_fh_hetkg_v6.py)
```

The ED prefix and pytest were run on both stacks. Skewed diagnostics used the first. The fixture log includes the default first stack and four OPENBLAS_CORETYPE selections for the second stack on compatible hardware, SkylakeX, Haswell, Sandybridge and Nehalem. The historical certified cluster used a different Python patch version.

## Passive first-draw probes

```bash
probe() { python -B FH_HetKG_v7_Probe_Replay.py "$ROOT" "$@"; }
# Second stack
probe RZ 102 farthest 800 --deep --path --eight
probe RZ 102 opt_var 800 --deep --path --eight
probe RZ 100 farthest 800 --deep --path
probe RZ 104 farthest 800 --deep
probe ED 102 farthest 800 --deep
for seed in 100 101 103
do
    probe MG "$seed" farthest 800 --deep --path --eight
done
probe MG 102 opt_var 800 --deep --path --eight

# First stack
probe RZ 100 farthest 300
probe RZ 100 opt_var 300
probe ED 102 farthest 800
probe MG 101 farthest 800
probe MG 103 farthest 800
probe MG 102 opt_var 800
```

Each probe runs one v6 development history. No alternatives are fed back. Deep diagnostics compare terminal integration and inspect an ex-ante upper bound for ordinary decisions. Path diagnostics use synthetic truth only after the optimizer finishes. Eight-draw fields distinguish opening and incumbent allocation. A sum of changed durations on fixed histories is not the consumption of an alternate policy. There are no new operational OOS experiments or blind runs. These are tests of v6 and mathematical examples of the two proposed v7 recursions. This package does not implement or certify a v7 optimizer.
