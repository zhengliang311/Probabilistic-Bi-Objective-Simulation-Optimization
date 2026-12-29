# SCAP-HetKG Round 25 evidence

Read SCAP_Round25_Review.md and SCAP_R25_Proof_Obligations.md first. There is no qualified release build in this bundle. The Python files reproduce research diagnostics in memory. They do not edit the solver. The experiments use development seeds 100 through 104 only. The reports refer to the supplied frozen gates.

## What is included

- SCAP_R25_Linux.csv and rows25/ contain the 155 newly scored trajectories. The CSV flattens selected fields. The JSON rows are authoritative. OOS banks are used for post-run evaluation. Wall time includes local host contention.
- stats25_ledger.json is the recomputation from 530 committed rows. local25.json and compare25.json summarize the independent Linux trajectories. A missing panel has no positive evidentiary value. The computed all_gates field checks performance only. Physical lines and intervention invariance must be checked separately in allchecks25.json.
- primitives25.json, forkCheck25.json and allchecks25.json record numerical checks, the expanded 12-history replay, hashes, per-arm line counts, intervention checks and runtime environment. A minimal subset of the prior evidence in r24/ supplies the historical fork signatures and prefix script used by the pinned harness.
- rztrace_*.json, traceStats25.json, shadow_*.json and SCAP_R25_RZDT2.png document the three identified histories. Values assigned after a run are counterfactual evaluations. The diagnostic IDs in the observers never enter the action policy. A shadow check makes an exact same-platform replay assertion and can fail on a different numerical platform.
- Replay25.py invokes the repository generators and alternatives25.py constructs eight experimental policies in memory. The controlled variants are falsification tests. None has a release claim. The numbering in task arguments is 0 Microgrid, 1 RZDT2, 2 Nonlin, 3 Spectral, 4 Null, 5 ED. Each digit selects a cell. The optional fourth field selects offsets from 100.
- SHA256SUMS covers every other file, including this README.

## Recheck the supplied outputs

Run from this extracted folder on Linux with CPython 3.12, NumPy 2.3.5, SciPy 1.17.0, threadpoolctl and the repository's simulation dependencies. Matplotlib is needed only to render the figure. Set SCAP_ROOT to an unmodified checkout of zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization at fd00c45eb2d2fe981772808fa677ccf02fa0206d, including workflow. The original code and the original four result JSONs are read from that checkout. Use normal Python assertions.

```bash
sha256sum -c SHA256SUMS
export SCAP_ROOT=/absolute/path/to/fd00c45
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -B -W error SCAP_R25_Ledger.py "$SCAP_ROOT" > new-ledger.json
python -B -W error SCAP_R25_Primitives.py "$SCAP_ROOT"
python -B -W error SCAP_R25_Checks.py
python -B -W error SCAP_R25_ForkCheck.py
python -B -W error SCAP_R25_Summarize.py > new-local.json
python -B -W error SCAP_R25_Compare.py > new-compare.json
python -B -W error SCAP_R25_TraceTable.py > new-trace-stats.json
```

The fork script replays prefixes and may take time. The summarizer and comparison use the supplied rows. The CPU-specific configuration is recorded in allchecks25.json. Solver RNGs and simulator histories are coupled by the corresponding pinned harness. Repeated post-run diagnostics do not add independent development units.

## Regenerate trajectories

Use a fresh folder containing only the top-level Python scripts and the r24/ folder. Keep the environment variables above. Replay25.py skips existing rows, so do not point it at an old results folder when testing numerical portability. These are independent local development runs. No cluster submission is necessary.

```bash
python -B -W error Replay25.py 5 c64,c32:125304:Full j64:1:Full c64:23:NoSplit c64:230:NoCross
python -B -W error Replay25.py 5 alt,streams,funded,bridge,h32,label32,label64,upside64:1:Full h32:2:Full label32,upside64:52:Full
python -B -W error SCAP_R25_Summarize.py > local25.json
python -B -W error SCAP_R25_Compare.py > compare25.json
python -B -W error SCAP_R25_RZtrace.py 104 100 102
python -B -W error SCAP_R25_TraceTable.py > traceStats25.json
python -B -W error SCAP_R25_Shadow.py
python -B -W error SCAP_R25_Figure.py
```

The first number after Replay25.py sets the worker count. Choose a count appropriate to the local CPU allocation. Changing it can affect wall time. A platform that changes trajectories may change the site ordering used in the frozen diagnostic scripts. Re-establish first divergence before interpreting any changed history. Do not treat historical site identifiers as portable, or use the diagnostic scripts to choose a live action.
